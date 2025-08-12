import os
from werkzeug.utils import secure_filename
from flask import current_app
from flask import Blueprint, request, jsonify
from datetime import datetime
from back_end.extensions import bcrypt, mysql
import json

from flask import session
from back_end.services.Auth.admin_auth_service import admin_required


resource_auth = Blueprint('resource_auth', __name__, url_prefix='/api/resource')


@resource_auth.route('/publish', methods=['POST'])
def publish_resource():
        data = request.json or {}

        def _opt(v):
            # 空字符串/空列表 -> None
            if v in ("", [], {}): return None
            return v

        title = data.get('title')
        author = _opt(data.get('author'))
        description = _opt(data.get('description'))
        full_description = _opt(data.get('full_description'))
        file_url = _opt(data.get('file_url'))
        cover_url = _opt(data.get('cover_url'))
        publisher = _opt(data.get('publisher'))

        # 新增的可选字段
        subject = _opt(data.get('subject'))  # 学科（字符串）
        grade = _opt(data.get('grade'))  # 年级（字符串）
        difficulty = _opt(data.get('difficulty'))  # 难度（1~5）
        goal = _opt(data.get('goal'))  # 目标（字符串，可选）
        # 兼容已有 tags：优先取前端传来的 tags，否则把 goal 放进去
        tags = data.get('tags')
        if isinstance(tags, list):
            tags_json = json.dumps(tags, ensure_ascii=False)
        else:
            tags_json = json.dumps([goal], ensure_ascii=False) if goal else None

        cur = mysql.connection.cursor()
        cur.execute(
            """
            INSERT INTO sh_resource
            (title, author, description, full_description, file_url, cover_url, publisher,
             subject, grade, tags, difficulty)
            VALUES (%s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s)
            """,
            (
                title, author, description, full_description, file_url, cover_url, publisher,
                subject, grade, tags_json, difficulty
            )
        )
        mysql.connection.commit()
        return jsonify({'msg': '发布成功'})



@resource_auth.route('/list', methods=['GET'])
def list_resources():
    account = request.args.get('account')
    cur = mysql.connection.cursor()
    if account:
        cur.execute("""
            SELECT r.*,
                   (lf.account_number IS NOT NULL) AS favorited,
                   (lk.account_number IS NOT NULL) AS liked
            FROM sh_resource r
            LEFT JOIN sh_favorite lf ON lf.account_number=%s AND lf.resource_id=r.id
            LEFT JOIN sh_like     lk ON lk.account_number=%s AND lk.resource_id=r.id
            ORDER BY r.created_at DESC
        """, (account, account))
    else:
        cur.execute("SELECT * FROM sh_resource ORDER BY created_at DESC")
    rows = cur.fetchall()
    return jsonify({'resources': rows})



# 点击
@resource_auth.route('/click/<int:resource_id>', methods=['POST', 'OPTIONS'])
def click_resource(resource_id):
    if request.method == 'OPTIONS':
        return ('', 204)  # 预检请求直接放过

    cursor = mysql.connection.cursor()
    cursor.execute(
        "UPDATE sh_resource SET click_count = click_count + 1 WHERE id = %s",
        (resource_id,)
    )
    mysql.connection.commit()
    return jsonify({'msg': '点击记录成功'})





# 设置上传路径和允许的扩展名
#UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../static/uploads')
# ✅ 获取根目录
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../'))
UPLOAD_FOLDER = os.path.join(PROJECT_ROOT, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@resource_auth.route('/upload', methods=['POST'])
def upload_cover():
    if 'file' not in request.files:
        print('❌ 没有 file 字段')
        return jsonify({'error': '未找到文件'}), 400

    file = request.files['file']
    if file.filename == '':
        print('❌ 空文件名')
        return jsonify({'error': '文件名为空'}), 400

    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        save_path = os.path.join(UPLOAD_FOLDER, filename)
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        file.save(save_path)

        file_url = f'/static/uploads/{filename}'
        print('✅ 上传成功:', file_url)
        return jsonify({'url': file_url})

    print('❌ 不支持的文件类型:', file.filename)
    return jsonify({'error': '不支持的文件类型'}), 400

# 获取当前用户发布的资源列表
@resource_auth.route('/my_list', methods=['GET'])
def get_my_resources():
    account = request.args.get('account')
    if not account:
        return jsonify({'error': '缺少用户账号'}), 400

    cursor = mysql.connection.cursor()
    cursor.execute(
        "SELECT * FROM sh_resource WHERE publisher = %s ORDER BY created_at DESC",
        (account,)
    )
    rows = cursor.fetchall()

    return jsonify({'resources': rows})

# 删除自己发布的资源（只能删除自己发布的）
@resource_auth.route('/delete/<int:resource_id>', methods=['DELETE'])
def delete_my_resource(resource_id):
    account = request.args.get('account')
    if not account:
        return jsonify({'error': '缺少用户账号'}), 400

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT publisher FROM sh_resource WHERE id = %s", (resource_id,))
    row = cursor.fetchone()
    publisher = row['publisher'] if row else None

    if not publisher:
        return jsonify({'error': '资源不存在'}), 404
    if publisher != account:
        return jsonify({'error': '你无权删除此资源'}), 403

    cursor.execute("DELETE FROM sh_resource WHERE id = %s", (resource_id,))
    mysql.connection.commit()

    return jsonify({'msg': '删除成功'})



#收藏点击率相关
def _row_to_dict(cursor, row):
    if row is None: return None
    cols = [d[0] for d in cursor.description]
    return dict(zip(cols, row))

# 1) 收藏/取消收藏
# 收藏/取消收藏（原子写法）
@resource_auth.route('/favorite/<int:rid>', methods=['POST'])
def toggle_favorite(rid):
    data = request.get_json() or {}
    account = data.get('account')
    if not account:
        return jsonify({'error': '缺少用户账号'}), 400

    cur = mysql.connection.cursor()

    # 先尝试取消（如果本来已收藏，会删掉1行；如果本来未收藏，受影响=0）
    cur.execute("DELETE FROM sh_favorite WHERE account_number=%s AND resource_id=%s", (account, rid))
    deleted = cur.rowcount

    if deleted == 1:
        # 真取消
        cur.execute("UPDATE sh_resource SET favorite_count = GREATEST(favorite_count-1,0) WHERE id=%s", (rid,))
        cur.execute(
            "INSERT INTO sh_event_log (account_number, resource_id, event_type, event_value) VALUES (%s,%s,'unfavorite',-1)",
            (account, rid)
        )
        mysql.connection.commit()
        return jsonify({'msg': '已取消收藏', 'favorited': False})

    # 取消没删掉 -> 说明本来没收藏，尝试新增（忽略重复）
    cur.execute("INSERT IGNORE INTO sh_favorite (account_number, resource_id) VALUES (%s,%s)", (account, rid))
    inserted = cur.rowcount  # 1=真的新增；0=本来已有（并发或重复点击）

    if inserted == 1:
        cur.execute("UPDATE sh_resource SET favorite_count = favorite_count+1 WHERE id=%s", (rid,))
        cur.execute(
            "INSERT INTO sh_event_log (account_number, resource_id, event_type, event_value) VALUES (%s,%s,'favorite',1)",
            (account, rid)
        )
        mysql.connection.commit()
        return jsonify({'msg': '已收藏', 'favorited': True})
    else:
        # 已经是收藏状态（并发导致），不再改计数，直接返回
        mysql.connection.commit()
        return jsonify({'msg': '已收藏', 'favorited': True})



# 2) 获取我的收藏（分页）
@resource_auth.route('/favorite/list', methods=['GET'])
def my_favorites():
    account = request.args.get('account')
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 12))
    if not account:
        return jsonify({'error': '缺少用户账号'}), 400

    offset = (page - 1) * size
    cur = mysql.connection.cursor()

    # 列表数据
    cur.execute("""
        SELECT r.*
        FROM sh_favorite f
        JOIN sh_resource r ON r.id = f.resource_id
        WHERE f.account_number = %s
        ORDER BY f.created_at DESC
        LIMIT %s OFFSET %s
    """, (account, size, offset))
    rows = cur.fetchall()          # ✅ DictCursor -> 已经是 list[dict]

    # 总数
    cur.execute("SELECT COUNT(*) AS total FROM sh_favorite WHERE account_number = %s", (account,))
    total_row = cur.fetchone()     # ✅ {'total': N}
    total = total_row['total'] if total_row else 0

    return jsonify({'list': rows, 'total': total, 'page': page, 'size': size})



# 3) 点赞/取消点赞
@resource_auth.route('/like/<int:rid>', methods=['POST'])
def toggle_like(rid):
    data = request.get_json() or {}
    account = data.get('account')
    if not account:
        return jsonify({'error': '缺少用户账号'}), 400

    cur = mysql.connection.cursor()

    cur.execute("DELETE FROM sh_like WHERE account_number=%s AND resource_id=%s", (account, rid))
    deleted = cur.rowcount
    if deleted == 1:
        cur.execute("UPDATE sh_resource SET like_count = GREATEST(like_count-1,0) WHERE id=%s", (rid,))
        cur.execute(
            "INSERT INTO sh_event_log (account_number, resource_id, event_type, event_value) VALUES (%s,%s,'unlike',-1)",
            (account, rid)
        )
        mysql.connection.commit()
        return jsonify({'msg': '已取消点赞', 'liked': False})

    cur.execute("INSERT IGNORE INTO sh_like (account_number, resource_id) VALUES (%s,%s)", (account, rid))
    inserted = cur.rowcount
    if inserted == 1:
        cur.execute("UPDATE sh_resource SET like_count = like_count+1 WHERE id=%s", (rid,))
        cur.execute(
            "INSERT INTO sh_event_log (account_number, resource_id, event_type, event_value) VALUES (%s,%s,'like',1)",
            (account, rid)
        )
        mysql.connection.commit()
        return jsonify({'msg': '已点赞', 'liked': True})
    else:
        mysql.connection.commit()
        return jsonify({'msg': '已点赞', 'liked': True})


# 4) 点击埋点
@resource_auth.route('/track/click', methods=['POST'])
def track_click():
    data = request.get_json() or {}
    account = data.get('account')
    rid = data.get('resource_id')
    if not (account and rid):
        return jsonify({'error': '缺少参数'}), 400

    cur = mysql.connection.cursor()
    cur.execute("UPDATE sh_resource SET click_count = click_count + 1 WHERE id=%s", (rid,))
    cur.execute(
        "INSERT INTO sh_event_log (account_number, resource_id, event_type, event_value) VALUES (%s,%s,'click',1)",
        (account, rid)
    )
    mysql.connection.commit()
    return jsonify({'msg': 'ok'})

# 追加：管理员分页列出所有资源（含基础计数）
@resource_auth.route('/admin/resources', methods=['GET'])
@admin_required
def admin_list_resources():
    page = int(request.args.get('page', 1))
    size = int(request.args.get('size', 20))
    kw = (request.args.get('kw') or '').strip()
    offset = (page - 1) * size

    cur = mysql.connection.cursor()
    if kw:
        cur.execute("""
            SELECT SQL_CALC_FOUND_ROWS id, title, author, publisher, subject, grade,
                   click_count, like_count, favorite_count, created_at
            FROM sh_resource
            WHERE title LIKE %s OR author LIKE %s OR publisher LIKE %s
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """, (f'%{kw}%', f'%{kw}%', f'%{kw}%', size, offset))
    else:
        cur.execute("""
            SELECT SQL_CALC_FOUND_ROWS id, title, author, publisher, subject, grade,
                   click_count, like_count, favorite_count, created_at
            FROM sh_resource
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """, (size, offset))
    rows = cur.fetchall()
    cur.execute("SELECT FOUND_ROWS() AS total")
    total = cur.fetchone()['total']
    return jsonify({'list': rows, 'total': total, 'page': page, 'size': size})

# 追加：管理员删除任意资源
@resource_auth.route('/admin/resource/<int:rid>', methods=['DELETE'])
@admin_required
def admin_delete_resource(rid):
    cur = mysql.connection.cursor()
    # 清理关系/事件
    cur.execute("DELETE FROM sh_favorite WHERE resource_id=%s", (rid,))
    cur.execute("DELETE FROM sh_like WHERE resource_id=%s", (rid,))
    cur.execute("DELETE FROM sh_event_log WHERE resource_id=%s", (rid,))
    # 删除资源
    cur.execute("DELETE FROM sh_resource WHERE id=%s", (rid,))
    mysql.connection.commit()
    return jsonify({'msg': '资源已删除'})