from flask import Blueprint, request, jsonify
from back_end.extensions import bcrypt, mysql

admin_auth = Blueprint('admin_auth', __name__)

@admin_auth.route('/api/login_admin', methods=['POST'])
def login_admin():
    data = request.json
    account = data.get('account_number')
    password = data.get('password')

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT * FROM sh_admin WHERE account_number = %s", (account,))
    admin = cursor.fetchone()

    if admin and bcrypt.check_password_hash(admin['password'], password):
        return jsonify({'msg': '管理员登录成功', 'name': admin['name']})
    return jsonify({'msg': '管理员账号或密码错误'}), 401
