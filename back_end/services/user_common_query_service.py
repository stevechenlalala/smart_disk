import os
import tempfile
import uuid
import requests
from back_end.utils.Way_of_summary import summarize_with_blue_70b, summarize_with_multimodal
from back_end.utils.General_Functions import memory_docx_to_text, extract_text_from_pdf
from back_end.utils.auth_util import gen_sign_headers
from back_end.utils.config import CONFIG,CSV_HEADERS
# 配置信息
APP_ID = CONFIG['blue_lm']['APP_ID']  # 蓝心大模型appid
APP_KEY =  CONFIG['blue_lm']['APP_KEY'] # 蓝心大模型appkey
BLUE_70B_URL = CONFIG['blue_lm']['BLUE_70B_URL']
MULTIMODAL_URL = CONFIG['blue_lm']['MULTIMODAL_URL']
CSV_HEADERS = CSV_HEADERS
MAX_RETRY = CONFIG['blue_lm']['MAX_RETRY'] # 模型调用重试次数
CONCURRENCY_LEVEL = 4 # 并发级别，用于为所有文件生成索引
DELAY_BETWEEN_REQUESTS = CONFIG['blue_lm']['DELAY_BETWEEN_REQUESTS']  # 请求之间的延迟（秒）

def process_query(query):
    """使用蓝心70B模型处理纯文本查询"""
    # 生成唯一的requestId
    request_id = str(uuid.uuid4())
    params = {'requestId': request_id}

    data = {
        'prompt': query,
        'model': 'vivo-BlueLM-TB-Pro',
        'sessionId': str(uuid.uuid4()),
        'extra': {'temperature': 0.7, 'max_new_tokens': 1024}
    }

    # 生成签名头
    headers = gen_sign_headers(APP_ID, APP_KEY, 'POST', '/vivogpt/completions', params)
    headers['Content-Type'] = 'application/json'

    try:
        response = requests.post(
            BLUE_70B_URL,
            headers=headers,
            params=params,
            json=data,
            timeout=60
        )
        response.raise_for_status()
        result = response.json()

        if result.get('code') == 0:
            return result['data']['content'].strip()
        else:
            return f"对话失败: {result.get('msg', '未知错误')} (code: {result.get('code')})"
    except Exception as e:
        return f"对话请求失败: {str(e)}"


def process_file_and_query(file_path, file_extension, query=""):
    """根据文件类型处理带附件的查询"""
    # 读取文件内容
    with open(file_path, 'rb') as f:
        file_content = f.read()

    # 根据文件类型选择模型
    if file_extension in ['.txt', '.docx', '.doc', '.pdf']:
        print(f"  → 使用蓝心70B模型处理{file_extension}文件")

        # 提取文本内容
        text_content = ""
        try:
            if file_extension == '.docx':
                text_content = memory_docx_to_text(file_content)
            elif file_extension == '.pdf':
                text_content = extract_text_from_pdf(file_content)
            else:  # txt 或 doc
                try:
                    text_content = file_content.decode('utf-8', errors='ignore')
                except UnicodeDecodeError:
                    text_content = file_content.decode('gbk', errors='ignore')

            # 验证文本有效性
            if not text_content.strip():
                return "无法提取有效文本内容"

            # 结合用户查询
            if query:
                content = text_content[:6000]
                return summarize_with_blue_70b(content, query)
            else:
                content = text_content[:6000]
                return summarize_with_blue_70b(content)


        except Exception as e:
            return f"文件处理失败: {str(e)}"
    else:
        print(f"  → 使用多模态模型处理{file_extension}文件")
        return summarize_with_multimodal(file_content, file_extension, query)