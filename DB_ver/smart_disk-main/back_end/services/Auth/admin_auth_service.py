# back_end/services/Auth/admin_auth_service.py
from flask import Blueprint, request, jsonify, session
from back_end.extensions import bcrypt, mysql
from functools import wraps

admin_auth = Blueprint('admin_auth', __name__, url_prefix='/api')

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get('is_admin'):
            return jsonify({'msg': '管理员未登录或无权限'}), 403
        return fn(*args, **kwargs)
    return wrapper

@admin_auth.route('/login_admin', methods=['POST'])
def login_admin():
    data = request.json or {}
    account = (data.get('account_number') or '').strip()
    password = data.get('password') or ''

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM sh_admin WHERE account_number=%s", (account,))
    admin = cur.fetchone()

    if not admin or not bcrypt.check_password_hash(admin['password'], password):
        return jsonify({'msg': '管理员账号或密码错误'}), 401

    # 标记管理员会话
    session['is_admin'] = True
    session['admin_account'] = admin['account_number']
    session['admin_name'] = admin['name']

    return jsonify({'msg': '管理员登录成功', 'name': admin['name'], 'account_number': admin['account_number']})

@admin_auth.route('/admin/me', methods=['GET'])
@admin_required
def admin_me():
    return jsonify({
        'is_admin': True,
        'account_number': session.get('admin_account'),
        'name': session.get('admin_name')
    })

@admin_auth.route('/logout_admin', methods=['POST'])
@admin_required
def logout_admin():
    session.pop('is_admin', None)
    session.pop('admin_account', None)
    session.pop('admin_name', None)
    return jsonify({'msg': '已退出管理员登录'})
