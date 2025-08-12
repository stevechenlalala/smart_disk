from flask import Blueprint, request, jsonify
from datetime import datetime
from back_end.extensions import bcrypt, mysql
from back_end.services.Auth.admin_auth_service import admin_required
import requests
import json


user_auth = Blueprint('user_auth', __name__, url_prefix='/api')

def _norm_json_list(v):
    if v is None: return None
    if isinstance(v, str):
        # 允许前端传 ["语文","数学"] 或 "语文,数学"
        v = v.strip()
        if v.startswith('['):
            try: import json; return json.loads(v)
            except: return [x.strip() for x in v.strip('[]').split(',') if x.strip()]
        else:
            return [x.strip() for x in v.split(',') if x.strip()]
    if isinstance(v, list): return v
    return None

@user_auth.route('/register_user', methods=['POST'])
def register_user():
    data = request.json or {}
    account  = data.get('account_number')
    password = data.get('password')
    nickname = data.get('nickname', '')
    role     = data.get('role', 'teacher')

    subjects = _norm_json_list(data.get('subjects'))
    grade    = data.get('grade')
    goal     = data.get('goal')

    if not account or not password:
        return jsonify({'msg':'缺少账号或密码'}), 400

    hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
    sign_in_time = datetime.now()

    cur = mysql.connection.cursor()
    try:
        cur.execute("""
            INSERT INTO sh_user (account_number,password,nickname,sign_in_time,role,subjects,grade,goal)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (account, hashed_pw, nickname, sign_in_time, role,
              json.dumps(subjects, ensure_ascii=False) if subjects else None,
              grade, goal))
        mysql.connection.commit()
        return jsonify({'msg':'注册成功'})
    except Exception as e:
        return jsonify({'msg':'该账号已存在','error':str(e)}), 400

@user_auth.route('/login_user', methods=['POST'])
def login_user():
    data = request.json
    account = data.get('account_number')
    password = data.get('password')

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM sh_user WHERE account_number = %s", (account,))
    user = cursor.fetchone()

    if user and bcrypt.check_password_hash(user['password'], password):
        # ✅ 安全判断 baidu_id
        baidu_id = user.get('baidu_id', '')
        if baidu_id == 'undefined':
            baidu_id = ''


        return jsonify({
            'msg': '登录成功',
            'account_number': user['account_number'],
            'role': user['role'],
            'nickname': user['nickname'],
            'baidu_id': baidu_id


        })

    return jsonify({'msg': '账号或密码错误'}), 401

# ✅ 1. 获取用户信息
@user_auth.route('/user_info', methods=['GET'])
def user_info():
    account = request.args.get('account_number')
    if not account:
        return jsonify({'msg': '缺少账号信息'}), 400

    cursor = mysql.connection.cursor()
    cursor.execute(
        'SELECT account_number, nickname FROM sh_user WHERE account_number = %s',
        (account,)
    )
    user = cursor.fetchone()

    if user:
        # ✅ 这里构造标准 dict，避免返回对象
        return jsonify({
            'account_number': user['account_number'],
            'nickname': user['nickname']
        })

    return jsonify({'msg': '用户不存在'}), 404



# ✅ 2. 修改昵称
@user_auth.route('/update_nickname', methods=['POST'])
def update_nickname():
    data = request.json
    account = data.get('account_number')
    new_nickname = data.get('nickname')

    if not new_nickname:
        return jsonify({'msg': '昵称不能为空'}), 400

    cursor = mysql.connection.cursor()
    cursor.execute("UPDATE sh_user SET nickname = %s WHERE account_number = %s", (new_nickname, account))
    mysql.connection.commit()
    return jsonify({'msg': '昵称更新成功'})

# ✅ 3. 修改密码
@user_auth.route('/update_password', methods=['POST'])
def update_password():
    data = request.json
    account = data.get('account_number')
    old_pwd = data.get('old_password')
    new_pwd = data.get('new_password')

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT password FROM sh_user WHERE account_number = %s", (account,))
    user = cursor.fetchone()

    if not user or not bcrypt.check_password_hash(user['password'], old_pwd):
        return jsonify({'msg': '旧密码错误'}), 400

    hashed_new = bcrypt.generate_password_hash(new_pwd).decode('utf-8')
    cursor.execute("UPDATE sh_user SET password = %s WHERE account_number = %s", (hashed_new, account))
    mysql.connection.commit()
    return jsonify({'msg': '密码修改成功'})

#扫码登录（首次登录时自动注册 or 自动登录）
@user_auth.route('/login_baidu', methods=['POST'])
def login_baidu():
    data = request.json
    baidu_id = data.get('baidu_id')
    nickname = data.get('nickname', '')  # 可选：来自百度昵称等信息

    if not baidu_id:
        return jsonify({'msg': '缺少百度 openid'}), 400

    cursor = mysql.connection.cursor()

    # 查找是否已有用户绑定该 baidu_id
    cursor.execute("SELECT * FROM sh_user WHERE baidu_id = %s", (baidu_id,))
    user = cursor.fetchone()

    if user:
        # 已注册，直接登录
        return jsonify({
            'msg': '登录成功（已绑定百度账号）',
            'account_number': user['account_number'],
            'role': user['role'],
            'nickname': user['nickname']
        })
    else:
        # 未注册，注册一个匿名用户
        anonymous_account = f'baidu_{datetime.now().strftime("%Y%m%d%H%M%S%f")}'
        sign_in_time = datetime.now()

        cursor.execute(
            "INSERT INTO sh_user (account_number, password, nickname, sign_in_time, role, user_status, baidu_id) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (anonymous_account, '', nickname, sign_in_time, 'teacher', 0, baidu_id)
        )
        mysql.connection.commit()

        return jsonify({
            'msg': '扫码登录成功，已创建临时账号',
            'account_number': anonymous_account,
            'role': 'teacher',
            'nickname': nickname,
            'baidu_id': user.get('baidu_id', '')  # ✅ 返回绑定情况
        })

    #绑定百度账号到现有账户
@user_auth.route('/bind_baidu', methods=['POST'])
def bind_baidu():
        data = request.json
        baidu_id = data.get('baidu_id')
        account = data.get('account_number')
        password = data.get('password')  # optional: from游客绑定

        if not baidu_id or not account:
            return jsonify({'msg': '缺少参数'}), 400

        cursor = mysql.connection.cursor()
        cursor.execute("SELECT * FROM sh_user WHERE account_number = %s", (account,))
        user = cursor.fetchone()

        if not user:
            return jsonify({'msg': '账号不存在'}), 404

        # 如果提供密码就验证
        if password and not bcrypt.check_password_hash(user['password'], password):
            return jsonify({'msg': '密码错误'}), 401

        # 绑定
        cursor.execute("UPDATE sh_user SET baidu_id = %s WHERE account_number = %s", (baidu_id, account))
        mysql.connection.commit()
        return jsonify({'msg': '绑定成功'})

    #判断当前用户是否绑定百度账号（用于前端提示/隐藏功能）
@user_auth.route('/check_binding_status', methods=['GET'])
def check_binding_status():
        account = request.args.get('account_number')

        if not account:
            return jsonify({'msg': '缺少账号'}), 400

        cursor = mysql.connection.cursor()
        cursor.execute("SELECT baidu_id FROM sh_user WHERE account_number = %s", (account,))
        user = cursor.fetchone()

        if not user:
            return jsonify({'msg': '账号不存在'}), 404

        is_bound = bool(user['baidu_id'])
        return jsonify({'bound': is_bound})

@user_auth.route('/get_baidu_id', methods=['GET'])
def get_baidu_id():
    access_token = request.args.get('access_token')

    if not access_token:
        return jsonify({'msg': '缺少 access_token'}), 400

    try:
        user_info_resp = requests.get(
            "https://openapi.baidu.com/rest/2.0/passport/users/getInfo",
            params={'access_token': access_token}
        )
        user_info = user_info_resp.json()

        # 🚨🚨 这里必须用 openid 字段，而不是 userid！
        if 'openid' not in user_info:
            return jsonify({'msg': '获取百度用户信息失败', 'raw': user_info}), 400

        return jsonify({
            'baidu_id': user_info['openid'],
            'nickname': user_info.get('username', '')
        })
    except Exception as e:
        return jsonify({'msg': '请求失败', 'error': str(e)}), 500

@user_auth.route('/delete_user', methods=['POST'])
def delete_user():
    data = request.json
    account = data.get('account_number')
    password = data.get('password')

    if not account or not password:
        return jsonify({'msg': '缺少账号或密码'}), 400

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM sh_user WHERE account_number = %s", (account,))
    user = cursor.fetchone()

    if not user or not bcrypt.check_password_hash(user['password'], password):
        return jsonify({'msg': '密码错误'}), 401

    cursor.execute("DELETE FROM sh_user WHERE account_number = %s", (account,))
    mysql.connection.commit()
    return jsonify({'msg': '账号已注销'})

@user_auth.route('/user_profile', methods=['GET'])
def get_user_profile():
    account = request.args.get('account_number')
    if not account:
        return jsonify({'msg':'缺少账号'}), 400
    cur = mysql.connection.cursor()
    cur.execute("""SELECT account_number,nickname,subjects,grade,goal FROM sh_user WHERE account_number=%s""", (account,))
    u = cur.fetchone()
    if not u: return jsonify({'msg':'用户不存在'}), 404
    # DictCursor -> 已是 dict；subjects 是 JSON 字符串，转成数组返回
    subjects = u.get('subjects')
    if isinstance(subjects, (str, bytes)):
        try: subjects = json.loads(subjects)
        except: subjects = None
    return jsonify({
        'account_number': u['account_number'],
        'nickname': u['nickname'],
        'subjects': subjects,
        'grade': u.get('grade'),
        'goal':  u.get('goal'),
    })

@user_auth.route('/user_profile', methods=['PATCH'])
def update_user_profile():
    data = request.json or {}
    account  = data.get('account_number')
    if not account: return jsonify({'msg':'缺少账号'}), 400
    subjects = _norm_json_list(data.get('subjects'))
    grade    = data.get('grade')
    goal     = data.get('goal')

    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE sh_user
           SET subjects=%s, grade=%s, goal=%s
         WHERE account_number=%s
    """, (json.dumps(subjects, ensure_ascii=False) if subjects is not None else None,
          grade, goal, account))
    mysql.connection.commit()
    return jsonify({'msg':'已更新'})

@user_auth.route('/subjects_meta', methods=['GET'])
def subjects_meta():
    # 学段 → 年级、学科
    stages = [
        {
            "label": "小学", "value": "primary",
            "grades": ["一年级","二年级","三年级","四年级","五年级","六年级"],
            "subjects": ["语文","数学","英语","科学","信息技术","道德与法治","音乐","美术","体育与健康","劳动"]
        },
        {
            "label": "初中", "value": "junior",
            "grades": ["初一","初二","初三"],
            "subjects": ["语文","数学","英语","物理","化学","生物","历史","地理","道德与法治","信息技术","音乐","美术","体育与健康","劳动"]
        },
        {
            "label": "高中", "value": "senior",
            "grades": ["高一","高二","高三"],
            "subjects": ["语文","数学","英语","物理","化学","生物","历史","地理","思想政治","信息技术","通用技术","音乐","美术","体育与健康","劳动"]
        }
    ]

    # 扁平化（有些下拉需要）
    grades_all = [g for s in stages for g in s["grades"]]
    subjects_all = sorted({sub for s in stages for sub in s["subjects"]})

    # 目标 / 难度 / 资源类型 / 常见标签（可按需增减）
    goals = ["中考","高考","学科竞赛","备课","课堂素材","作业/试卷","命题/评价","教研分享","家校共育"]
    difficulties = [
        {"label":"入门","value":1},
        {"label":"基础","value":2},
        {"label":"提高","value":3},
        {"label":"拔高","value":4},
        {"label":"竞赛/拓展","value":5}
    ]
    resource_types = ["课件PPT","教案","试卷","练习","微课/视频","题库","素材/图片","工具/软件","课标/指南","研究报告"]
    common_tags = ["单元教学","核心素养","课堂提问","探究实验","信息化","项目式学习","错题本","思维导图","刷题","期末复习"]

    return jsonify({
        "stages": stages,                # 学段树（含年级/学科）
        "grades": grades_all,            # 扁平年级
        "subjects": subjects_all,        # 扁科学科
        "goals": goals,
        "difficulties": difficulties,
        "resource_types": resource_types,
        "common_tags": common_tags
    })

@user_auth.route('/admin/users', methods=['GET'])
@admin_required
def admin_list_users():
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 20))
    kw = (request.args.get('kw') or '').strip()
    offset = (page - 1) * size

    cur = mysql.connection.cursor()
    if kw:
        cur.execute("""
            SELECT SQL_CALC_FOUND_ROWS id, account_number, nickname, role, user_status, sign_in_time
            FROM sh_user
            WHERE account_number LIKE %s OR nickname LIKE %s
            ORDER BY sign_in_time DESC
            LIMIT %s OFFSET %s
        """, (f'%{kw}%', f'%{kw}%', size, offset))
    else:
        cur.execute("""
            SELECT SQL_CALC_FOUND_ROWS id, account_number, nickname, role, user_status, sign_in_time
            FROM sh_user
            ORDER BY sign_in_time DESC
            LIMIT %s OFFSET %s
        """, (size, offset))
    rows = cur.fetchall()
    cur.execute("SELECT FOUND_ROWS() AS total")
    total = cur.fetchone()['total']
    return jsonify({'list': rows, 'total': total, 'page': page, 'size': size})

@user_auth.route('/admin/user/<account>', methods=['DELETE'])
@admin_required
def admin_delete_user(account):
    cur = mysql.connection.cursor()

    # 清理关系表与事件
    cur.execute("DELETE FROM sh_favorite WHERE account_number=%s", (account,))
    cur.execute("DELETE FROM sh_like WHERE account_number=%s", (account,))
    cur.execute("DELETE FROM sh_event_log WHERE account_number=%s", (account,))

    # 可选：删除其发布的资源（谨慎）——如需启用，取消注释下一行
    # cur.execute("DELETE FROM sh_resource WHERE publisher=%s", (account,))

    # 删除用户
    cur.execute("DELETE FROM sh_user WHERE account_number=%s", (account,))
    mysql.connection.commit()
    return jsonify({'msg': '已删除用户及其关联记录'})
