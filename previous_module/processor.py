# processor.py
import requests
import json
from bs4 import BeautifulSoup
from docx import Document
import os
import datetime
import hashlib
import base64
import hmac
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from io import BytesIO
from tenacity import retry, stop_after_attempt, wait_fixed, retry_if_exception_type
import requests.exceptions
from time import sleep
import re
import webbrowser
import urllib.parse

###########################
# 全局变量（保存上次批改结果，用于生成报告）
###########################
last_average_accuracy = None
last_question_stats = None

###########################
# 网络请求相关封装（重试）
###########################
@retry(stop=stop_after_attempt(3), wait=wait_fixed(2), retry=retry_if_exception_type(requests.exceptions.RequestException))
def stable_post(*args, **kwargs):
    return requests.post(*args, **kwargs)

###########################
# 文本生成接口
###########################
def build_payload(prompt):
    api_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer sk-5ecd7365532044a398a88d897e280b9e"
    }
    return {
        "model": "qwen-plus",
        "input": {
            "messages": [
                {"role": "user", "content": prompt}
            ]
        },
        "parameters": {
            "temperature": 0.7,
            "top_p": 0.9
        }
    }

def send_query(query):
    api_url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation"
    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer sk-5ecd7365532044a398a88d897e280b9e"
    }
    try:
        response = stable_post(api_url, headers=headers, json=build_payload(query), timeout=(5, 60))
        response.raise_for_status()
        data = response.json()
        if 'output' in data and 'text' in data['output']:
            return data['output']['text']
        else:
            print("收到异常响应:", data)
            return "异常响应结构"
    except requests.exceptions.RequestException as e:
        return fallback_to_turbo(query)

###########################
# 用户交互输入
###########################
def collect_user_input():
    while True:
        user_input = input("请输入您的指令（输入'退出'以结束）：")
        if user_input.strip().lower() == '退出':
            print("对话结束。")
            exit()
        elif not user_input.strip():
            print("输入不能为空，请重新输入。")
        else:
            return user_input

###########################
# 从百度网盘下载 DOCX 文件到内存
###########################
def download_file_to_memory(access_token, remote_path):
    url = f"https://pan.baidu.com/rest/2.0/xpan/file?method=download&apps/&access_token={access_token}"
    params = {'path': remote_path}
    try:
        response = requests.get(url, params=params, timeout=60)
        if response.status_code == 200:
            return BytesIO(response.content)
        print("下载失败，状态码：", response.status_code)
        try:
            error_data = response.json()
            print("响应内容：", error_data.get('error_msg', response.text))
        except ValueError:
            print("响应内容：", response.text)
    except requests.exceptions.RequestException as e:
        print(f"请求发生错误: {str(e)}")
    return None

###########################
# 读取 DOCX 内容
###########################
def memory_docx_to_text(file_in_memory):
    document = Document(file_in_memory)
    return '\n'.join(p.text for p in document.paragraphs)

###########################
# 下载 DOCX 并生成摘要
###########################
def integrated_file_process(access_token, remote_path, api_url, api_headers, model):
    file_in_memory = download_file_to_memory(access_token, remote_path)
    if file_in_memory is None:
        return
    text_content = memory_docx_to_text(file_in_memory)
    prompt_content = f"为以下课程大纲生成详细知识点总结，并提供较为详细的备课建议以及生成PPT大纲：\n{text_content}"
    payload = {
        "model": model,
        "input": {
            "messages": [
                {"role": "user", "content": prompt_content}
            ]
        }
    }
    response = stable_post(api_url, headers=api_headers, json=payload)
    if response.status_code == 200:
        response_data = response.json()
        if 'output' in response_data:
            summary = response_data['output']['text']
            print("总结结果:")
            print(summary)
            return summary
        else:
            print("未找到总结内容")
    else:
        print(f"请求失败，状态码：{response.status_code}")
        print(response.text)

###########################
# 下载图片（例如学生试卷）
###########################
def download_image(access_token, remote_path, local_save_path):
    url = f"https://pan.baidu.com/rest/2.0/xpan/file?method=download&apps/&access_token={access_token}"
    params = {'path': remote_path}
    try:
        response = requests.get(url, params=params, stream=True, timeout=60)
        response.raise_for_status()
        if 'text/html' in response.headers.get('Content-Type', ''):
            soup = BeautifulSoup(response.text, 'lxml')
            print(soup)
        else:
            with open(local_save_path, 'wb') as file:
                for chunk in response.iter_content(chunk_size=1024):
                    if chunk:
                        file.write(chunk)
            print(f"文件已保存到 {local_save_path}")
    except requests.exceptions.HTTPError as http_err:
        print(f"下载失败，HTTP 错误: {http_err}")
        try:
            error_data = response.json()
            print("响应内容：", error_data.get('error_msg', response.text))
        except (ValueError, UnboundLocalError):
            print("响应内容：", response.text if 'response' in locals() else "无有效响应")
    except Exception as err:
        print(f"发生其他错误: {err}")

###########################
# 生成下载链接，通过浏览器下载文件
###########################
def generate_download_url(access_token, remote_path):
    base_url = "https://pan.baidu.com/rest/2.0/xpan/file"
    params = {
        'method': 'download',
        'apps/': '',
        'access_token': access_token,
        'path': remote_path
    }
    query = urllib.parse.urlencode(params)
    return f"{base_url}?{query}"

###########################
# 获取网盘目录下的所有文件信息
###########################
def get_directory_files(access_token, directory='/'):
    output = []
    url = f"https://pan.baidu.com/rest/2.0/xpan/file?method=list&access_token={access_token}"
    params = {'dir': directory}

    try:
        response = requests.get(url, params=params)
        if response.status_code == 200:
            data = response.json()
            if 'list' in data and data['list']:
                output.append("以下是该目录下的文件：")
                for item in data['list']:
                    line = f"名称: {item['server_filename']}, 类型: {'文件夹' if item['isdir'] == 1 else '文件'}, 大小: {item['size']}"
                    output.append(line)
            else:
                output.append(f"没有找到任何文件或遇到了错误：{json.dumps(data, ensure_ascii=False)}")
        else:
            error_info = f"请求失败，状态码：{response.status_code}\n响应内容：{response.text}"
            output.append(error_info)

    except Exception as e:
        output.append(f"发生异常错误：{str(e)}")

    return '\n'.join(output)


###########################
# 缓存 API 调用
###########################
@lru_cache(maxsize=256)
def cached_send_query(prompt):
    return send_query(prompt)

###########################
# 批量题目验证（单位换算）——多线程调用
###########################
def batch_validate(questions):
    prompts = [f"判断以下单位换算是否正确：{q['content']}，正确回复'正确'，错误回复'错误'" for q in questions]
    with ThreadPoolExecutor(max_workers=10) as executor:
        results = executor.map(cached_send_query, prompts)
    for q, result in zip(questions, results):
        q['correct'] = "正确" in result
    return questions

###########################
# 评分请求负载构建（用于部分场景）
###########################
def build_payload_for_grading(prompts):
    return {
        "model": "qwen-plus",
        "input": {
            "messages": [
                {"role": "user", "content": prompts}
            ]
        },
        "parameters": {
            "temperature": 0.7,
            "top_p": 0.9
        }
    }

def send_query_for_grading(query):
    try:
        response = stable_post(
            "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer sk-5ecd7365532044a398a88d897e280b9e"
            },
            json=build_payload_for_grading(query),
            timeout=(5, 60)
        )
        response.raise_for_status()
        data = response.json()
        if 'output' in data and 'text' in data['output']:
            return data['output']['text']
        else:
            print("收到异常响应:", data)
            return "异常响应结构"
    except requests.exceptions.RequestException as e:
        return fallback_to_turbo(query)

###########################
# OCR 接口调用封装（HMAC-SHA256 签名认证）
###########################
class GetResult(object):
    def __init__(self, host, appid, api_key, secret):
        self.APPID = appid
        self.APIKey = api_key
        self.Secret = secret
        self.Host = host
        self.RequestUri = "/v2/itr"
        self.url = f"https://{host}{self.RequestUri}"
        self.HttpMethod = "POST"
        self.Algorithm = "hmac-sha256"
        self.HttpProto = "HTTP/1.1"
        self.Date = self.httpdate(datetime.datetime.utcnow())
        self.BusinessArgs = {"ent": "math-arith", "aue": "raw"}

    @staticmethod
    def httpdate(dt):
        weekday = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][dt.weekday()]
        month = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep",
                 "Oct", "Nov", "Dec"][dt.month - 1]
        return f"%s, %02d %s %04d %02d:%02d:%02d GMT" % (weekday, dt.day, month,
                                                         dt.year, dt.hour, dt.minute, dt.second)

    def img_read(self, path):
        with open(path, 'rb') as fo:
            return fo.read()

    def hashlib_256(self, res):
        m = hashlib.sha256(res.encode()).digest()
        return "SHA-256=" + base64.b64encode(m).decode()

    def generate_signature(self, digest):
        signature_str = f"host: {self.Host}\n"
        signature_str += f"date: {self.Date}\n"
        signature_str += f"{self.HttpMethod} {self.RequestUri} {self.HttpProto}\n"
        signature_str += f"digest: {digest}"
        signature = hmac.new(self.Secret.encode(), signature_str.encode(), hashlib.sha256).digest()
        return base64.b64encode(signature).decode()

    def init_header(self, body):
        digest = self.hashlib_256(body)
        auth_header = f'api_key="{self.APIKey}", algorithm="{self.Algorithm}", headers="host date request-line digest", signature="{self.generate_signature(digest)}"'
        return {
            "Content-Type": "application/json",
            "Date": self.Date,
            "Digest": digest,
            "Authorization": auth_header
        }

    def get_body(self, image_path):
        image_data = self.img_read(image_path)
        content = base64.b64encode(image_data).decode()
        return json.dumps({
            "common": {"app_id": self.APPID},
            "business": self.BusinessArgs,
            "data": {"image": content}
        })

    def call_url(self, image_path):
        if not all([self.APPID, self.APIKey, self.Secret]):
            print("Appid/APIKey/Secret为空，请检查配置")
            return None
        try:
            body = self.get_body(image_path)
            headers = self.init_header(body)
            response = stable_post(self.url, data=body, headers=headers, timeout=(5, 15))
            response.raise_for_status()
            return response.json()
        except requests.exceptions.Timeout:
            print(f"{image_path} 请求超时，请检查网络或稍后重试")
        except Exception as e:
            print(f"请求失败: {str(e)}")
        return None

###########################
# 单位换算及题目解析
###########################
UNIT_CONVERSION = {
    '公顷': 10000,
    '平方米': 1,
    '平方分米': 0.01,
    '平方厘米': 0.0001,
    '平方千米': 1000000,
    '米': 1,
    '分米': 0.1,
    '厘米': 0.01,
    '毫米': 0.001,
    '千米': 1000,
    '吨': 1000,
    '千克': 1
}

UNIT_TYPE = {
    '公顷': 'area',
    '平方米': 'area',
    '平方分米': 'area',
    '平方厘米': 'area',
    '平方千米': 'area',
    '米': 'length',
    '分米': 'length',
    '厘米': 'length',
    '毫米': 'length',
    '千米': 'length',
    '吨': 'mass',
    '千克': 'mass'
}

def parse_question(content):
    try:
        content = content.replace(' ', '').replace('（', '(').replace('）', ')')
        if '=' not in content or '(' not in content:
            return None
        left_part, right_part = content.split('=')
        left = left_part.strip()
        right = right_part.split('(')[1].split(')')[0].strip()
        num_left = ''.join([c for c in left if c.isdigit() or c == '.'])
        unit_left = left.replace(num_left, '').strip()
        num_right = ''.join([c for c in right if c.isdigit() or c == '.'])
        unit_right = right.replace(num_right, '').strip()
        if unit_right and unit_right[0].isdigit():
            num_right += unit_right[0]
            unit_right = unit_right[1:].strip()
        return (float(num_left), unit_left, float(num_right), unit_right)
    except Exception as e:
        print(f"解析错误: {content} | {str(e)}")
        return None

def validate_answer(parsed):
    try:
        n1, u1, n2, u2 = parsed
        if u1 not in UNIT_CONVERSION or u2 not in UNIT_CONVERSION:
            return False
        if UNIT_TYPE[u1] != UNIT_TYPE[u2]:
            return False
        base1 = n1 * UNIT_CONVERSION[u1]
        base2 = n2 * UNIT_CONVERSION[u2]
        return abs(base1 - base2) < 1e-6
    except Exception as e:
        print(f"验证错误: {parsed} | {str(e)}")
        return False

###########################
# 题目归一化辅助函数
###########################
def normalize_question_text(text):
    text = ''.join(text.split())
    text = re.sub(r"[^\w\u4e00-\u9fa5]", "", text)
    return text.lower()

###########################
# 邮件发送相关：自动推断 SMTP 服务器
###########################
def infer_smtp_server(sender_email):
    domain = sender_email.split('@')[-1].lower()
    if domain == 'qq.com':
        return 'smtp.qq.com', 465
    elif domain == 'gmail.com':
        return 'smtp.gmail.com', 465
    elif domain in ['outlook.com', 'hotmail.com', 'live.com']:
        return 'smtp-mail.outlook.com', 587
    else:
        return f"smtp.{domain}", 465

def send_with_retry(email_config, message, max_retries=3):
    sender_email = email_config.get('sender_email')
    smtp_server = email_config.get('smtp_server')
    smtp_port = email_config.get('smtp_port')
    if not smtp_server or not smtp_port:
        smtp_server, smtp_port = infer_smtp_server(sender_email)
    for attempt in range(max_retries):
        try:
            with smtplib.SMTP_SSL(smtp_server, smtp_port, timeout=10) as server:
                server.login(sender_email, email_config['sender_password'])
                server.sendmail(sender_email, email_config['receiver_email'], message.as_string())
            print("邮件发送成功")
            return True
        except smtplib.SMTPException as e:
            print(f"第 {attempt+1} 次邮件发送失败: {e}")
            sleep(3)
    print("邮件最终发送失败")
    return False

def send_grade_email(student_info, mail_config):
    sender_email = mail_config['sender_email']
    receiver_email = mail_config['receiver_email']
    student_name = mail_config.get('student_name', '同学')
    mail_content = f"""【{student_name}同学本次考试成绩】
====================================
总题数：{student_info['total']}题
正确数：{student_info['correct']}题
正确率：{student_info['accuracy']:.2f}%

【老师评语】
{student_info['comment']}

【温馨提示】
本邮件为系统自动发送，如有疑问请联系教务处。
"""
    message = MIMEMultipart()
    message['Subject'] = f"【成绩通知】{student_name}的考试成绩及评语"
    message['From'] = sender_email
    message['To'] = receiver_email
    message.attach(MIMEText(mail_content, 'plain', 'utf-8'))
    send_with_retry(mail_config, message)

def async_send_mail(mail_configs, student_results):
    with ThreadPoolExecutor(max_workers=5) as executor:
        executor.map(send_grade_email, student_results, mail_configs)

###########################
# OCR 及试卷批改：单个学生
###########################
@retry(stop=stop_after_attempt(3), wait=wait_fixed(2), retry=retry_if_exception_type(Exception))
def safe_call_ocr(recognizer, image_path):
    return recognizer.call_url(image_path)

def log_failure(student_name, step, reason):
    print(f"{datetime.datetime.now()} | {student_name} | {step} | {reason}")

def grading_single_paper(access_token, remote_file_dir, local_save_dir, appid, api_key, secret, mail_config, paper_num, host="rest-api.xfyun.cn"):
    student_name = mail_config.get('student_name', f'学生{paper_num}')
    remote_file_path = f"{remote_file_dir}/{paper_num}.jpg"
    local_save_path = f"{local_save_dir}/{paper_num}.jpg"
    download_image(access_token, remote_file_path, local_save_path)
    recognizer = GetResult(host, appid, api_key, secret)
    result = safe_call_ocr(recognizer, local_save_path)
    if not result or result.get('code') != 0:
        log_failure(student_name, "OCR识别", "无结果或错误码")
        print(f"{student_name} 试卷 {paper_num} 识别失败或无有效结果")
        return
    questions = []
    for item in result.get('data', {}).get('ITRResult', {}).get('recog_result', []):
        for word in item.get('line_word_result', []):
            content = word.get('word_content', [''])[0]
            parsed = parse_question(content)
            if parsed:
                questions.append({
                    'content': content,
                    'parsed': parsed
                })
    if not questions:
        log_failure(student_name, "题目解析", "未识别到有效题目")
        print(f"{student_name} 试卷 {paper_num} 未识别到有效题目")
        return
    questions = batch_validate(questions)
    correct = sum(q['correct'] for q in questions)
    accuracy = (correct / len(questions)) * 100
    print(f"\n{student_name} 试卷 {paper_num} 题目验证结果：")
    for q in questions:
        status = "正确" if q['correct'] else "错误"
        print(f"[{status}] {q['content']}")
    print(f"\n{student_name} 试卷 {paper_num} 统计：{correct}/{len(questions)} 正确，正确率 {accuracy:.2f}%")
    comment_prompt = f"{student_name} 这次考试的正确率是 {accuracy:.2f}%，请以老师的口吻，针对这个学生的试卷写一段评语与学习建议。"
    comment = cached_send_query(comment_prompt)
    print("\n生成的评语：")
    print(comment)
    result_info = {
        'total': len(questions),
        'correct': correct,
        'accuracy': accuracy,
        'comment': comment
    }
    async_send_mail([mail_config], [result_info])
    return questions

###########################
# OCR 及试卷批改：全部学生
###########################
def grading_papers(access_token, remote_file_dir, local_save_dir, appid, api_key, secret, mail_configs, host="rest-api.xfyun.cn"):
    all_questions = {}  # 使用归一化后的题目作为键
    total_accuracy = 0
    num_papers = len(mail_configs)
    all_student_questions = []
    for i in range(num_papers):
        mail_config = mail_configs[i]
        student_name = mail_config.get('student_name', f'学生{i + 1}')
        remote_file_path = f"{remote_file_dir}/{i + 1}.jpg"
        local_save_path = f"{local_save_dir}/{i + 1}.jpg"
        download_image(access_token, remote_file_path, local_save_path)
        recognizer = GetResult(host, appid, api_key, secret)
        result = safe_call_ocr(recognizer, local_save_path)
        if not result or result.get('code') != 0:
            log_failure(student_name, "OCR识别", "无结果或错误码")
            print(f"{student_name} 试卷 {i + 1} 识别失败或无有效结果")
            continue
        questions = []
        for item in result.get('data', {}).get('ITRResult', {}).get('recog_result', []):
            for word in item.get('line_word_result', []):
                content = word.get('word_content', [''])[0]
                parsed = parse_question(content)
                if parsed:
                    questions.append({
                        'content': content,
                        'parsed': parsed
                    })
                    norm = normalize_question_text(content)
                    if norm not in all_questions:
                        all_questions[norm] = {'correct': 0, 'total': 0, 'display': content}
                    all_questions[norm]['total'] += 1
        if not questions:
            log_failure(student_name, "题目解析", "未识别到有效题目")
            print(f"{student_name} 试卷 {i + 1} 未识别到有效题目")
            continue
        questions = batch_validate(questions)
        all_student_questions.extend(questions)
        correct = sum(q['correct'] for q in questions)
        accuracy = (correct / len(questions)) * 100
        total_accuracy += accuracy
        for q in questions:
            if q['correct']:
                norm = normalize_question_text(q['content'])
                all_questions[norm]['correct'] += 1
        print(f"\n{student_name} 试卷 {i + 1} 题目验证结果：")
        for q in questions:
            status = "正确" if q['correct'] else "错误"
            print(f"[{status}] {q['content']}")
        print(f"\n{student_name} 试卷 {i + 1} 统计：{correct}/{len(questions)} 正确，正确率 {accuracy:.2f}%")
        comment_prompt = f"{student_name} 这次考试的正确率是 {accuracy:.2f}%，请以老师的口吻，针对这个学生的试卷写一段评语与学习建议。"
        comment = cached_send_query(comment_prompt)
        print("\n生成的评语：")
        print(comment)
        result_info = {
            'total': len(questions),
            'correct': correct,
            'accuracy': accuracy,
            'comment': comment
        }
        async_send_mail([mail_config], [result_info])
    if num_papers > 0:
        average_accuracy = total_accuracy / num_papers
        print(f"\n所有试卷的平均分：{average_accuracy:.2f}%")
    else:
        average_accuracy = 0.0
    print("\n各题目正确率及错误率：")
    question_stats = []
    for norm, stats in all_questions.items():
        correct_rate = (stats['correct'] / stats['total']) * 100
        error_rate = 100 - correct_rate
        print(f"题目: {stats['display']}，正确率: {correct_rate:.2f}%，错误率: {error_rate:.2f}%")
        question_stats.append({
            'question': stats['display'],
            'correct_rate': correct_rate,
            'error_rate': error_rate
        })
    global last_average_accuracy, last_question_stats
    last_average_accuracy = average_accuracy
    last_question_stats = question_stats

    report_prompt = f"以下是本次考试的统计信息：所有试卷的平均分是 {average_accuracy:.2f}%，各题目的正确率和错误率如下：{question_stats}。请生成一份详细的教学分析报告，包括整体情况总结、学生薄弱环节分析、教学改进建议等内容，报告对象为学科教研组。"
    report = cached_send_query(report_prompt)
    print("\n教学分析报告：")
    print(report)
    send_report_email(report)
    return report

def send_report_email(report):
    sender_email = "1985785172@qq.com"
    sender_password = "nplmjhhnpxovcagi"
    receiver_email = "939338102@qq.com"
    message = MIMEMultipart()
    message['Subject'] = "【教学分析报告】本次考试情况分析"
    message['From'] = sender_email
    message['To'] = receiver_email
    message.attach(MIMEText(report, 'plain', 'utf-8'))
    email_config = {
        'sender_email': sender_email,
        'sender_password': sender_password,
        'receiver_email': receiver_email
    }
    send_with_retry(email_config, message)

def fallback_to_turbo(prompt):
    try:
        return send_query(prompt)
    except:
        print("切换到 qwen-turbo 模型")
        return send_query_for_grading(prompt)

###########################
# 配置中心：邮件、OCR 接口、百度网盘 Token 等
###########################
CONFIG = {
    'mail': [
        {
            'sender_email': '939338102@qq.com',
            'sender_password': 'wikgjqrslqlzbfac',
            'receiver_email': '13183781854@163.com',
            'student_name': '王小明'
        },
        {
            'sender_email': '939338102@qq.com',
            'sender_password': 'wikgjqrslqlzbfac',
            'receiver_email': '13981190446@163.com',
            'student_name': '张三'
        },
        {
            'sender_email': '939338102@qq.com',
            'sender_password': 'wikgjqrslqlzbfac',
            'receiver_email': 'wuyuheng065@gmail.com',
            'student_name': '李四'
        },
        {
            'sender_email': '939338102@qq.com',
            'sender_password': 'wikgjqrslqlzbfac',
            'receiver_email': 'wuyuheng@zhiqihigh.cn',
            'student_name': '王五'
        },
        {
            'sender_email': '939338102@qq.com',
            'sender_password': 'wikgjqrslqlzbfac',
            'receiver_email': 'guoguohongshaorou@zhiqihigh.cn',
            'student_name': '赵小红'
        }
    ],
    'ocr': {
        'appid': 'd924a888',
        'api_key': '2200eae9f34b647bfb8d3fe16cc88701',
        'secret': 'NDE3ODkyYTRkYTRmZjk1MTdlOWM4MzJk'
    },
    'baidu_token': '123.1ca07da3d03682a965658e105180bc4f.Y5FsgMW1svHbaMdBscrCnFExpChVPbYsy_kptTT.18exmQ'
}

def generate_analysis_report():
    if last_average_accuracy is None or last_question_stats is None:
        print("请先批改学生试卷，再生成分析报告。")

    report_prompt = (
        f"以下是本次考试的统计信息：所有试卷的平均分是 {last_average_accuracy:.2f}%，"
        f"各题目的正确率和错误率如下：{last_question_stats}。"
        "请生成一份详细的教学分析报告，内容包括："
        "1. 整体情况总结；"
        "2. 学生薄弱环节分析；"
        "3. 针对问题提出的教学改进建议；"
        "报告对象为学科教研组。"
    )
    report = cached_send_query(report_prompt)
    print("\n生成的教学分析报告：")
    print(report)
    return report
    send_report_email(report)