from back_end.app import app
from back_end.extensions import bcrypt, mysql
from datetime import datetime

with app.app_context():
    cur = mysql.connection.cursor()
    account = 'admin001'
    plain   = 'Admin@123'
    name    = '系统管理员'
    hashed = bcrypt.generate_password_hash(plain).decode('utf-8')
    cur.execute("""
        INSERT INTO sh_admin (account_number, password, name, created_at)
        VALUES (%s, %s, %s, %s)
    """, (account, hashed, name, datetime.now()))
    mysql.connection.commit()
    print('OK: 管理员 admin001 已创建，初始密码 Admin@123')
