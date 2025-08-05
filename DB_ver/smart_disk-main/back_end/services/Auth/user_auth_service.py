from flask import Blueprint, request, jsonify
from datetime import datetime
from back_end.extensions import bcrypt, mysql
import requests


user_auth = Blueprint('user_auth', __name__, url_prefix='/api')

@user_auth.route('/register_user', methods=['POST'])
def register_user():
    data = request.json
    account = data.get('account_number')
    password = data.get('password')
    nickname = data.get('nickname', '')
    role = data.get('role', 'teacher')

    hashed_pw = bcrypt.generate_password_hash(password).decode('utf-8')
    sign_in_time = datetime.now()

    cursor = mysql.connection.cursor()
    try:
        cursor.execute(
            "INSERT INTO sh_user (account_number, password, nickname, sign_in_time, role) VALUES (%s, %s, %s, %s, %s)",
            (account, hashed_pw, nickname, sign_in_time, role)
        )
        mysql.connection.commit()
        return jsonify({'msg': '注册成功'})
    except:
        return jsonify({'msg': '该账号已存在'}), 400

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




