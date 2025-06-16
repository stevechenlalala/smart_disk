# app.py
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import requests
from processor import (
    #search_and_summarize,
    download_image,
    get_directory_files,
    integrated_file_process,
    grading_papers,
    send_query,
    grading_single_paper,
    send_query_for_grading,
    send_report_email,
    CONFIG,
    #all_student_questions,
    last_average_accuracy,
    last_question_stats,
    generate_download_url,
    generate_analysis_report
)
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
current_dir = os.path.dirname(os.path.abspath(__file__))
frontend_path = os.path.join(current_dir, '../front_end')
app = Flask(__name__, template_folder=frontend_path)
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

@app.route('/')
def index():
    if 'access_token' not in session:
        return redirect(url_for('login'))
    return render_template('chat.html')

@app.route('/login')
def login():
    return render_template('login.html')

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

# 添加链接识别辅助函数
def ensure_urls_are_links(text):
    # 这个正则表达式会匹配所有未包含在<a>标签内的HTTP/HTTPS链接
    pattern = r'(?<!["\'>])(https?://[^\s<>"]+)(?!["\']\s*>)'
    return re.sub(pattern, r'<a href="\1" target="_blank">\1</a>', text)

@app.route('/process_command', methods=['POST'])
def process_command():
    command = request.json.get('command')
    result = "你好，我是智能网盘，你可以输入“帮助”来了解我"
    try:
        if command in  ["help", "帮助"]:
            result = (
                "Hi，我是您的智能网盘助手，以下我的工作流指令及含义：\n"
                "1. 总结 [学科] 大纲：总结百度网盘中对应学科教学大纲文档的内容，并提供备课建议以及PPT大纲。\n"
                "2. 需要下载学生试卷：从百度网盘下载学生试卷图片到本地。\n"
                "3. 需要下载 [学生姓名] 的试卷：通过浏览器下载指定学生的试卷图片。\n"
                "4. 获取网盘文件全部信息：获取百度网盘指定目录下的所有文件信息。\n"
                "5. 批改学生试卷：批量评阅所有学生的试卷，计算平均分、各题正确率和错误率，生成教学分析报告并发送给教研组长。\n"
                "6. 批改 [学生姓名] 的试卷：批改指定学生的试卷，并发送成绩通知邮件。\n"
                "7. 撰写考试分析报告：通过分析每个学生考试情况进行分析题目的正确率，然后撰写报告发送给教研室。\n"
                "8. 需要下载[学科]大纲：直接输入例如'需要下载生物大纲'下载指定文件。\n"
                "9. 下载全部文档：下载所有 DOCX 文档及学生试卷。\n")

        elif command == "总结生物大纲":
            REMOTE_FILE_PATH = '/生物大纲.docx'
            result = integrated_file_process(BAIDU_TOKEN, REMOTE_FILE_PATH, API_URL, API_HEADERS, MODEL)
        elif command == "总结数学大纲":
            REMOTE_FILE_PATH = '/数学大纲.docx'
            result = integrated_file_process(BAIDU_TOKEN, REMOTE_FILE_PATH, API_URL, API_HEADERS, MODEL)
        elif command == "总结化学大纲":
            REMOTE_FILE_PATH = '/化学大纲.docx'
            result = integrated_file_process(BAIDU_TOKEN, REMOTE_FILE_PATH, API_URL, API_HEADERS, MODEL)
        elif command == "需要下载学生试卷":
            ACCESS_TOKEN = CONFIG['baidu_token']
            REMOTE_FILE_DIR = '/学生试卷'
            total_students = len(CONFIG['mail'])
            for i in range(1, total_students + 1):
                remote_file_path = f"{REMOTE_FILE_DIR}/{i}.jpg"
                download_url = generate_download_url(ACCESS_TOKEN, remote_file_path)
                print(f"正在通过浏览器下载第 {i} 个试卷，请稍后... 链接：{download_url}")
                webbrowser.open(download_url)
            result = "试卷下载完成"
        elif command.startswith("需要下载") and "的试卷" in command and command != "需要下载学生试卷":
            # 例如 "需要下载王小明的试卷"
            student_name = command[len("需要下载"):command.index("的试卷")].strip()
            found_index = None
            for idx, mail_config in enumerate(CONFIG['mail'], start=1):
                if mail_config.get('student_name') == student_name:
                    found_index = idx
                    break
            if found_index is None:
                print(f"未找到学生 {student_name} 的试卷信息。")
            else:
                remote_file_path = f"/学生试卷/{found_index}.jpg"
                ACCESS_TOKEN = CONFIG['baidu_token']
                download_url = generate_download_url(ACCESS_TOKEN, remote_file_path)
                print(f"{student_name} 的试卷下载链接：{download_url}")
                webbrowser.open(download_url)
            result = f"{student_name}的试卷已下载到本地"
        elif command == "获取网盘文件全部信息":
            result = get_directory_files(BAIDU_TOKEN)
        elif command == "批改学生试卷":
            report = grading_papers(
                access_token=CONFIG['baidu_token'],
                remote_file_dir='/学生试卷',
                local_save_dir='.',
                appid=CONFIG['ocr']['appid'],
                api_key=CONFIG['ocr']['api_key'],
                secret=CONFIG['ocr']['secret'],
                mail_configs=CONFIG['mail']
            )
            result = report
        elif "批改" in command and "的试卷" in command:
            student_name = command.split("批改")[1].split("的试卷")[0]
            student_index = next((i for i, config in enumerate(CONFIG['mail']) if config['student_name'] == student_name), None)
            if student_index is not None:
                questions = grading_single_paper(
                    access_token=CONFIG['baidu_token'],
                    remote_file_dir='/学生试卷',
                    local_save_dir='.',
                    appid=CONFIG['ocr']['appid'],
                    api_key=CONFIG['ocr']['api_key'],
                    secret=CONFIG['ocr']['secret'],
                    mail_config=CONFIG['mail'][student_index],
                    paper_num=student_index + 1
                )
                if questions:
                    formatted_result = [f"{student_name} 试卷 {student_index + 1} 题目验证结果："]
                    correct_count = sum(q['correct'] for q in questions)
                    total = len(questions)
                    for q in questions:
                        status = "[正确]" if q['correct'] else "[错误]"
                        formatted_result.append(f"{status} {q['content']}")
                    accuracy = (correct_count / total) * 100
                    formatted_result.append(f"\n{student_name} 试卷 {student_index + 1} 统计：{correct_count}/{total} 正确，正确率 {accuracy:.2f}%")
                    result = '\n'.join(formatted_result)
                else:
                    result = "未识别到有效题目"
            else:
                result = f"未找到名为 {student_name} 的学生的配置信息。"
        elif command == "撰写考试分析报告":
            result = generate_analysis_report()
        elif command.startswith("需要下载") and command.endswith("大纲"):
            doc_name = command[len("需要下载"):-len("大纲")].strip()
            download_url = generate_download_url(BAIDU_TOKEN, f'/{doc_name}大纲.docx')
            #print(download_url)
            html_response = (
                f'下载链接已生成，请访问：'
                f'<a href="{download_url}" target="_blank">{download_url}</a>'
            )
            return jsonify({'response': html_response, 'is_html': True})

        elif command == "下载全部文档":
            doc_paths = ["/数学大纲.docx", "/化学大纲.docx", "/生物大纲.docx"]
            download_links = [generate_download_url(BAIDU_TOKEN, path) for path in doc_paths]
            result = "全部文档下载链接：\n" + "\n".join(download_links)
        else:
            result = send_query(command)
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
