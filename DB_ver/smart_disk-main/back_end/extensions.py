# back_end/extensions.py

from flask_bcrypt import Bcrypt
from flask_mysqldb import MySQL
#from flask_jwt_extended import JWTManager


# 创建扩展实例（不绑定 app）
bcrypt = Bcrypt()
mysql = MySQL()
#jwt = JWTManager()
