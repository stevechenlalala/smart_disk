# app.py
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import requests
from datetime import timedelta
from flask_cors import CORS
import os
import webbrowser
import time
import base64
from io import BytesIO
import qrcode
import markdown
from markdown.extensions.nl2br import Nl2BrExtension
import re
from flask import send_from_directory
from sympy import false

from back_end.utils.config import CONFIG
from back_end.services.Summary_teaching_program_service import summary_teaching_program
from back_end.services.Netdisk_file_summary_service import summary_all_files
from back_end.services.Smart_file_search_service import smart_search
from back_end.services.Smart_organize_suggestion_service import smart_organize_suggestion
from back_end.services.user_common_query_service import *
current_dir = os.path.dirname(os.path.abspath(__file__))
frontend_path = os.path.join(current_dir, '../front_end/front_end/dist')
app = Flask(__name__, static_folder=frontend_path, template_folder=frontend_path)
app.secret_key = 'your_secret_key_here'
CORS(app)

# 公共配置
BAIDU_TOKEN = CONFIG['baidu_token']
API_URL = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
API_HEADERS = {"Content-Type": "application/json", "Authorization": "Bearer sk-5ecd7365532044a398a88d897e280b9e"}
MODEL = "qwen-turbo"
# 百度OAuth配置
BAIDU_CLIENT_ID = 'WqM4WMYOV8A1WwhIHM0tDyY0Hz22tsZv'
BAIDU_CLIENT_SECRET = 'fPNA3KDpqHVUeEfOxLjOqbgz2mHeg1Rm'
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

        elif command == "总结生物大纲":
            REMOTE_FILE_PATH = '/生物大纲.docx'
            result = summary_teaching_program(BAIDU_TOKEN, REMOTE_FILE_PATH)
        elif command == "总结数学大纲":
            REMOTE_FILE_PATH = '/数学大纲.docx'
            result = summary_teaching_program(BAIDU_TOKEN, REMOTE_FILE_PATH)
        elif command == "总结化学大纲":
            REMOTE_FILE_PATH = '/化学大纲.docx'
            result = summary_teaching_program(BAIDU_TOKEN, REMOTE_FILE_PATH)
        elif command == "批改学生试卷":
            pass #在此处整合相应功能函数
        elif command == "生成/刷新网盘文件摘要":
            result = summary_all_files(BAIDU_TOKEN)
        elif command.startswith("帮我找到"):
            query = command
            csv_path = 'file_summary/Netdisk_file_summary.csv'
            result = smart_search(csv_path,query)
        elif command == "为我提供文件归档建议":
            csv_path = 'file_summary/Netdisk_file_summary.csv'
            result = smart_organize_suggestion(csv_path)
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
            if command:
                result = process_file_and_query(file_path, file_extension, command)
            else:
                result = process_file_and_query(file_path, file_extension, "总结以下文件的主要内容")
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

if __name__ == '__main__':
    app.run(debug=True)