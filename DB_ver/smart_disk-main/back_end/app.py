# app.py
import tempfile
import requests
from flask import Flask, jsonify, session, redirect, url_for
from datetime import timedelta
from flask_cors import CORS
import sys
import os
import zipfile
from flask import send_file
import io
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

import time
import base64
from io import BytesIO
import qrcode
import markdown
from markdown.extensions.nl2br import Nl2BrExtension
import re
from flask import send_from_directory
import json
import csv
from back_end.utils.config import *
from back_end.services.Chat.Summary_teaching_program_service import summary_teaching_program
from back_end.services.Chat.Netdisk_file_summary_service import summary_all_files
from back_end.services.Chat.Smart_file_search_service import smart_search
from back_end.services.Chat.Smart_organize_suggestion_service import smart_organize_suggestion
from back_end.services.Chat.user_common_query_service import *
from back_end.services.Feedback.feedback_process_service import send_feedback_email, secure_filename

#数据库
from back_end.extensions import bcrypt, mysql
from flask import Flask, send_from_directory


import os


current_dir = os.path.dirname(os.path.abspath(__file__))
frontend_path = os.path.join(current_dir, '../front_end/dist')
#app = Flask(__name__, static_folder=frontend_path, template_folder=frontend_path)
app = Flask(__name__, static_url_path='/static', static_folder='static', template_folder=frontend_path)
app.secret_key = 'your_secret_key_here'
CORS(app)

#数据库

# 初始化扩展
bcrypt.init_app(app)
mysql.init_app(app)
#jwt.init_app(app)

# ✅ MySQL 配置
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = '123456'
app.config['MYSQL_DB'] = 'db_smartdisk'
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'
#app.config['JWT_SECRET_KEY'] = 'your_jwt_secret_here'

def register_blueprints(app):
    from back_end.services.Auth.user_auth_service import user_auth
    from back_end.services.Auth.admin_auth_service import admin_auth
    from back_end.services.Auth.resource_service import resource_auth
    from back_end.services.reco.reco_service import reco_bp


    app.register_blueprint(user_auth)
    app.register_blueprint(admin_auth)
    app.register_blueprint(resource_auth)
    app.register_blueprint(reco_bp)


register_blueprints(app)

#数据库（end）

# 公共配置
BAIDU_TOKEN = CONFIG['baidu_token']
# 百度OAuth配置
BAIDU_CLIENT_ID = CONFIG['client_id']
BAIDU_CLIENT_SECRET = CONFIG['client_secret']
CSV_PATH = CSV_PATH
# 主路由处理
# 更新主路由处理函数
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_vue_app(path):
    # 只保护需要登录的路径
    protected_paths = ['chat']
    if path in protected_paths and 'access_token' not in session:
        # 使用request.path避免无限重定向
        return redirect(url_for('login', redirect_url=request.path))

        # 静态文件处理逻辑保持不变...
    file_path = path if path != "" else 'index.html'
    if os.path.exists(os.path.join(app.template_folder, file_path)):
        return send_from_directory(app.template_folder, file_path)

    return send_from_directory(app.template_folder, 'index.html')
# 添加会话安全配置
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SECURE=False,  # 开发环境设为False
    SESSION_COOKIE_SAMESITE='Lax',
    PERMANENT_SESSION_LIFETIME=timedelta(hours=1)
)
# 添加会话检查接口
@app.route('/check_session')
def check_session():
    return jsonify({
        'logged_in': 'access_token' in session,
        'user_token': session.get('access_token', '')
    })

# 修改登录路由，添加redirect参数支持
@app.route('/login')
def login():
    # 获取来源页面路径参数
    redirect_path = request.args.get('redirect_url', '/')

    # 已登录用户直接跳转目标页
    if 'access_token' in session:
        return redirect(redirect_path)

    # 未登录用户跳转Vue登录页
    vue_path = url_for('serve_vue_app') + '#/login'
    return redirect(f"{vue_path}?redirect_url={redirect_path}")

@app.route('/get_device_code')
def get_device_code():
    try:
        response = requests.get(
            "https://openapi.baidu.com/oauth/2.0/device/code",
            params={
                'response_type': 'device_code',
                'client_id': BAIDU_CLIENT_ID,
                'scope': 'basic,netdisk'
            },
            headers={'User-Agent': 'pan.baidu.com'}
        )

        if response.status_code == 200:
            data = response.json()
            # 存储设备码和间隔时间到session
            session['device_code'] = data['device_code']
            session['interval'] = data.get('interval', 5)
            session['expires_at'] = time.time() + data['expires_in']
            # 解决二维码显示问题：本地生成二维码而不是使用百度URL
            # 创建二维码对象
            qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )

            # 添加数据 - 使用验证URL和用户码
            qr_content = f"{data['verification_url']}?code={data['user_code']}"
            qr.add_data(qr_content)
            qr.make(fit=True)

            # 创建二维码图像
            img = qr.make_image(fill_color="black", back_color="white")

            # 转换为Base64字符串
            buffered = BytesIO()
            img.save(buffered, format="PNG")
            img_str = base64.b64encode(buffered.getvalue()).decode()
            qr_base64 = f"data:image/png;base64,{img_str}"

            # 返回给前端的数据
            return jsonify({
                'device_code': data['device_code'],
                'user_code': data['user_code'],
                'verification_url': data['verification_url'],
                'qrcode_base64': qr_base64,  # 使用本地生成的Base64二维码
                'expires_in': data['expires_in'],
                'interval': data.get('interval', 5)
            })

        return jsonify({'error': '获取设备码失败', 'details': response.text}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

app.config['PERMANENT_SESSION_LIFETIME'] = 600  # 10分钟

@app.route('/check_auth')
def check_auth():
    try:
        # 检查会话中是否有设备码
        if 'device_code' not in session:
            return jsonify({
                'status': 'error',
                'message': '设备码已失效，请重新获取二维码'
            })

        # 检查设备码是否过期
        if time.time() > session.get('expires_at', 0):
            return jsonify({
                'status': 'error',
                'message': '设备码已过期，请重新获取二维码'
            })

        # 请求获取access token
        token_response = requests.post(
            "https://openapi.baidu.com/oauth/2.0/token",
            data={
                'grant_type': 'device_token',
                'code': session['device_code'],
                'client_id': BAIDU_CLIENT_ID,
                'client_secret': BAIDU_CLIENT_SECRET
            },
            headers={'User-Agent': 'pan.baidu.com'}
        )

        if token_response.status_code == 200:
            token_data = token_response.json()
            # 保存access token到session
            session['access_token'] = token_data['access_token']
            session['refresh_token'] = token_data.get('refresh_token', '')
            # 清除设备码相关数据
            session.pop('device_code', None)
            session.pop('interval', None)
            session.pop('expires_at', None)

            return jsonify({
                'status': 'success',
                'access_token': token_data['access_token'],
                'redirect_url': request.args.get('redirect_url', '/'),
                'expires_in': token_data.get('expires_in', 2592000)
            })

        # 处理错误响应
        error_data = token_response.json()
        error_type = error_data.get('error', 'unknown_error')

        if error_type == 'authorization_pending':
            return jsonify({
                'status': 'authorization_pending',
                'message': '等待用户完成授权'
            })

        if error_type == 'slow_down':
            # 增加轮询间隔
            new_interval = session.get('interval', 5) + 5
            session['interval'] = new_interval
            return jsonify({
                'status': 'slow_down',
                'interval': new_interval
            })

        return jsonify({
            'status': 'error',
            'message': error_data.get('error_description', '授权失败')
        })

    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        })
# 添加登出功能
@app.route('/logout')
def logout():
    session.clear()
    return jsonify({'status': 'success', 'message': '已退出登录'})
# 添加链接识别辅助函数
def ensure_urls_are_links(text):
    # 这个正则表达式会匹配所有未包含在<a>标签内的HTTP/HTTPS链接
    pattern = r'(?<!["\'>])(https?://[^\s<>"]+)(?!["\']\s*>)'
    return re.sub(pattern, r'<a href="\1" target="_blank">\1</a>', text)

@app.route('/process_command', methods=['POST'])
def process_command():
    command = request.json.get('command')
    attachment = request.json.get('attachment')
    result = "你好，我是智能网盘，你可以输入“帮助”来了解我"
    try:
        if command in  ["help", "帮助"]:
            result = (
                "Hi，我是您的智能网盘助手，以下我的工作流指令及含义：\n"
                "1. 总结 [学科] 大纲：总结百度网盘中对应学科教学大纲文档的内容，并提供备课建议以及PPT大纲。\n"
                "2. 批改学生试卷：批量评阅所有学生的试卷，计算平均分、各题正确率和错误率，生成教学分析报告并发送给教研组长。\n"
                "3. 生成/刷新网盘文件摘要：对网盘中的所有文件进行扫描，生成摘要及索引，方便进行后续的智能搜索及提供文件归档建议。\n"
                "4. 帮我找到[文件特征]的文件：让蓝心大模型快速找出您所想查找的文件，您可以输入文件名，文件包含的内容及文件修改时间进行查找。\n"
                "5. 为我提供文件归档建议：调用蓝心大模型为您提供文件归档、重命名及删除冗余文件的建议，以让您更好地管理网盘文件。\n"
                "6. 您还可以输入其他自然语言以直接与蓝心大模型进行对话问答。\n"
            )


        elif command.startswith("总结") and command.endswith("大纲"):
            # 提取学科名称
            subject = command[2:-2].strip()
            # 检查CSV文件是否存在
            if not os.path.exists(CSV_PATH):
                result = "请先生成/刷新网盘文件摘要以生成文件索引摘要"
            else:
                # 读取CSV文件，查找匹配的文件路径
                found = False
                with open(CSV_PATH, 'r', encoding='utf-8') as file:
                    reader = csv.DictReader(file)
                    for row in reader:
                        # 检查文件名是否包含学科名称和"大纲"关键词
                        if subject in row['文件名'] and '大纲' in row['文件名']:
                            remote_file_path = row['文件路径']
                            result = summary_teaching_program(BAIDU_TOKEN, remote_file_path)
                            found = True
                            break
                if not found:
                    result = f"未找到与'{subject}'相关的大纲文件，请确保文件已存在且包含'大纲'关键词"

        elif command == "批改学生试卷":
            result = "请点击侧边栏[我的工作台]→试卷智能批改访问该功能" #在此处整合相应功能函数
        elif command == "生成/刷新网盘文件摘要":
            result = summary_all_files(BAIDU_TOKEN)
        elif command.startswith("帮我找到"):
            query = command
            #csv_path = 'file_summary/Netdisk_file_summary.csv'
            result = smart_search(CSV_PATH,query)
        elif command == "为我提供文件归档建议":
            #csv_path = 'file_summary/Netdisk_file_summary.csv'
            result = smart_organize_suggestion(CSV_PATH)
            # 处理带附件的命令
        elif attachment:
            # 创建临时上传目录
            upload_dir = os.path.join(tempfile.gettempdir(), 'userupload')
            os.makedirs(upload_dir, exist_ok=True)

            # 解码Base64内容
            file_data = base64.b64decode(attachment['content'])
            filename = attachment['filename']
            file_extension = os.path.splitext(filename)[1].lower()
            file_path = os.path.join(upload_dir, filename)

            # 保存文件
            with open(file_path, 'wb') as f:
                f.write(file_data)

            # 处理文件查询

            result = process_file_and_query(file_path, file_extension, command)

            #result = process_file_and_query(file_path, file_extension, "总结以下文件的主要内容")
            # 删除临时文件
            try:
                os.remove(file_path)
            except:
                pass

        # 处理纯文本对话
        elif command:
            result = process_query(command)
        else:
            result = "请输入有效指令或上传文件"
        response_text = result if not isinstance(result, str) else result
        if isinstance(response_text, str):
            # 确保URL被转换为链接
            response_text = ensure_urls_are_links(response_text)
            # 转换Markdown为HTML
            html_content = markdown.markdown(
                response_text,
                extensions=[Nl2BrExtension(), 'fenced_code']
            )
            return jsonify({'response': html_content, 'is_html': True})
        return jsonify({'response': str(result)})
    except Exception as e:
        return jsonify({'response': f"操作失败: {str(e)}"})


@app.route('/process_feedback', methods=['POST'])
def process_feedback():
    """处理问题反馈请求"""
    try:
        # 获取表单数据
        category = request.form.get('category', '')
        description = request.form.get('description', '')
        email = request.form.get('email', '')

        # 确保问题描述不为空
        if not description.strip():
            return jsonify({
                'success': False,
                'message': '问题描述不能为空'
            }), 400

        # 处理上传的截图
        attachment_paths = []
        if 'screenshots' in request.files:
            files = request.files.getlist('screenshots')
            saved_files = []

            for file in files:
                if file.filename == '':
                    continue

                # 验证文件类型
                if file and allowed_file(file.filename):
                    # 创建临时目录
                    temp_dir = tempfile.mkdtemp()
                    filename = secure_filename(file.filename)
                    file_path = os.path.join(temp_dir, filename)
                    file.save(file_path)
                    attachment_paths.append(file_path)
                    saved_files.append(file_path)

        # 发送邮件
        success, message = send_feedback_email(
            category, description, email, attachment_paths
        )

        # 清理临时文件
        for file_path in attachment_paths:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    # 删除临时目录
                    dir_path = os.path.dirname(file_path)
                    if os.path.exists(dir_path) and os.path.isdir(dir_path):
                        os.rmdir(dir_path)
            except Exception as e:
                app.logger.error(f"删除临时文件失败: {str(e)}")

        return jsonify({
            'success': success,
            'message': message
        })

    except Exception as e:
        app.logger.error(f"处理反馈时出错: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'服务器错误: {str(e)}'
        }), 500


# 辅助函数：检查允许的文件类型
def allowed_file(filename):
    return '.' in filename and \
        filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg', 'gif'}

@app.route('/api/list_exam_folders', methods=['GET'])
def list_exam_folders():
    base_dir = 'resources'
    try:
        folders = [
            name for name in os.listdir(base_dir)
            if os.path.isdir(os.path.join(base_dir, name))
        ]
        return jsonify(folders)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

@app.route('/static/resources/<path:filename>')
def serve_static_resources(filename):
    resources_dir = os.path.join(BASE_DIR, 'resources')
    return send_from_directory(resources_dir, filename)

@app.route('/api/list_teacher_images', methods=['POST'])
def list_teacher_images():
    data = request.get_json()
    folder_name = data.get('folder')
    teacher_dir = os.path.join('resources', folder_name, 'teacher_images')

    if not os.path.exists(teacher_dir):
        return jsonify({'error': 'teacher_images 文件夹不存在'}), 404

    image_files = sorted([
        f for f in os.listdir(teacher_dir)
        if f.lower().endswith(('.jpg', '.jpeg', '.png'))
    ])
    return jsonify(image_files)

@app.route('/api/teacher_images', methods=['GET'])
def get_teacher_images():
    folder = request.args.get('folder')
    if not folder:
        return jsonify({'error': '缺少 folder 参数'}), 400

    teacher_path = os.path.join('resources', folder, 'teacher_images')
    if not os.path.exists(teacher_path):
        return jsonify({'error': '文件夹不存在'}), 404

    image_files = [f for f in os.listdir(teacher_path) if f.lower().endswith(('.jpg', '.png'))]
    image_files.sort()
    return jsonify(image_files)

@app.route('/api/save_template', methods=['POST'])
def save_template():
    try:
        req_data = request.get_json()
        folder = req_data.get("folder")
        data = req_data.get("data")

        if not folder or not data:
            return jsonify({'error': '缺少 folder 或 data 参数'}), 400

        # 创建模板目录
        template_dir = os.path.join("resources", folder, "template")
        os.makedirs(template_dir, exist_ok=True)

        # 生成保存路径
        save_path = os.path.join(template_dir, "exam_template.json")

        # 写入 JSON 文件
        with open(save_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return jsonify({'message': '模板保存成功'}), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/template_exists')
def check_template_exists():
    folder = request.args.get('folder')
    if not folder:
        return jsonify({'error': '缺少 folder 参数'}), 400

    template_path = os.path.join('resources', folder, 'template', 'exam_template.json')
    exists = os.path.exists(template_path)
    return jsonify({'exists': exists})

@app.route('/api/generate_student_reports', methods=['POST'])
def generate_student_reports():
    data = request.get_json()
    folder = data.get('folder')
    if not folder:
        return jsonify({'error': '缺少试卷文件夹名'}), 400

    try:
        from back_end.exam_runner import process_all_students
        count, logs = process_all_students(folder_name=folder, log_callback=lambda msg: print(f"[日志] {msg}"))
        return jsonify({'status': 'success', 'count': count, 'logs': logs})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


from back_end.exam_runner import process_all_students_streaming

@app.route('/api/analyze_stream', methods=['GET'])
def analyze_stream():
    folder = request.args.get('folder')
    if not folder:
        return jsonify({'error': '缺少 folder 参数'}), 400

    def generate():
        for line in process_all_students_streaming(folder):
            yield f"data: {line}\n\n"

    return Response(generate(), mimetype='text/event-stream')

from flask import Response, request, stream_with_context
from back_end.report_runner import generate_all_student_reports_sse, generate_class_report_sse

@app.route('/api/generate_student_reports_sse', methods=['GET'])
def stream_student_reports():
    folder = request.args.get('folder')
    if not folder:
        return jsonify({'error': '缺少 folder 参数'}), 400

    return Response(stream_with_context(generate_all_student_reports_sse(folder)), mimetype='text/event-stream')


@app.route('/api/generate_class_report_sse', methods=['GET'])
def stream_class_report():
    folder = request.args.get('folder')
    if not folder:
        return jsonify({'error': '缺少 folder 参数'}), 400

    return Response(stream_with_context(generate_class_report_sse(folder)), mimetype='text/event-stream')

@app.route('/api/download_student_reports')
def download_student_reports():
    folder = request.args.get('folder')
    if not folder:
        return "缺少 folder 参数", 400

    report_dir = os.path.join('resources', folder, 'reports', 'students_report')
    if not os.path.exists(report_dir):
        return "学生报告目录不存在", 404

    # 内存中打包 zip
    memory_file = io.BytesIO()
    with zipfile.ZipFile(memory_file, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for root, _, files in os.walk(report_dir):
            for file in files:
                filepath = os.path.join(root, file)
                arcname = os.path.relpath(filepath, report_dir)
                zipf.write(filepath, arcname)
    memory_file.seek(0)

    return send_file(memory_file, download_name=f"{folder}_students_report.zip", as_attachment=True)


@app.route('/api/download_class_report')
def download_class_report():
    folder = request.args.get('folder')
    if not folder:
        return "缺少 folder 参数", 400

    base_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))  # 返回到项目根目录
    report_path = os.path.join(base_path, 'resources', folder, 'reports', 'class_report.txt')

    if not os.path.exists(report_path):
        return "报告文件不存在", 404

    return send_file(report_path, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)
