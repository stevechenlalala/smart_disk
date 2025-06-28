import csv
import os
import time
import requests
import base64
import uuid
from datetime import datetime
from back_end.utils.auth_util import gen_sign_headers
from docx import Document
from io import BytesIO
from PyPDF2 import PdfReader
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

def summarize_with_blue_70b(content, user_query=""):
    """使用蓝心70B大模型生成摘要"""
    prompt = f"请用一段话简要总结以下文档的主要内容:\n\n{content[:6000]}"

    # 生成唯一的requestId（必需参数）
    request_id = str(uuid.uuid4())
    params = {'requestId': request_id}

    if user_query:
        data = {
            'prompt': f"用户指令: {user_query}\n\n文件内容:\n{content[:6000]}",
            'model': 'vivo-BlueLM-TB-Pro',
            'sessionId': str(uuid.uuid4()),
            'extra': {'temperature': 0.7, 'max_new_tokens': 3000}
        }
    else:
        data = {
            'prompt': prompt,
            'model': 'vivo-BlueLM-TB-Pro',
            'sessionId': str(uuid.uuid4()),
            'extra': {'temperature': 0.7, 'max_new_tokens': 300}
        }

    # 生成签名头（包含URL参数）
    headers = gen_sign_headers(APP_ID, APP_KEY, 'POST', '/vivogpt/completions', params)
    headers['Content-Type'] = 'application/json'

    for attempt in range(MAX_RETRY):
        try:
            # 添加params参数（包含requestId）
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
                print(f"蓝心70B模型错误: {result.get('msg', '未知错误')} (code: {result.get('code')})")
                return f"摘要生成失败: {result.get('msg', '未知错误')}"
        except Exception as e:
            print(f"蓝心70B模型调用失败(尝试 {attempt + 1}/{MAX_RETRY}): {str(e)}")
            time.sleep(2)

    return "摘要生成失败: 超过最大重试次数"


def summarize_with_multimodal(file_content, file_extension, user_prompt=""):
    """使用多模态模型生成摘要（支持图片理解）"""
    messages = []
    from io import BytesIO  # 确保在所有分支中都可用

    if file_extension in ['.jpg', '.jpeg', '.png']:
        # 压缩大尺寸图片（避免超过API限制）
        max_size = 4 * 1024 * 1024  # 4MB
        if len(file_content) > max_size:
            print(f"  警告：图片太大({len(file_content) // 1024}KB)，进行压缩处理")
            from PIL import Image
            try:
                img = Image.open(BytesIO(file_content))
                # 保持宽高比缩小图片
                img.thumbnail((1024, 1024))
                buffer = BytesIO()
                img.save(buffer, format='JPEG', quality=75)
                file_content = buffer.getvalue()
            except Exception as e:
                print(f"  图片压缩失败: {str(e)}")

        # 生成图片摘要请求
        encoded_image = base64.b64encode(file_content).decode('utf-8')
        messages.append({
            "role": "user",
            "content": "data:image/jpeg;base64," + encoded_image,
            "contentType": "image"
        })
        if user_prompt:
            messages.append({
                "role": "user",
                "content": user_prompt,
                "contentType": "text"
            })
        else:
            messages.append({
                "role": "user",
                "content": "请详细描述这张图片的内容并生成一段简洁的摘要",
                "contentType": "text"
            })
    elif file_extension == '.pdf':
        # PDF处理 - 先尝试提取文本
        try:
            reader = PdfReader(BytesIO(file_content))
            text_content = ""
            total_pages = len(reader.pages)

            # 增强文本提取功能
            extracted_characters = 0
            for i, page in enumerate(reader.pages[:min(5, total_pages)]):  # 限制最多处理5页
                try:
                    page_text = page.extract_text()
                    if page_text:
                        # 清理文本：移除多余空格和换行符
                        page_text = ' '.join(page_text.split())
                        text_content += f"第{i + 1}页: {page_text}\n"
                        extracted_characters += len(page_text)
                except Exception as e:
                    print(f"  第{i + 1}页提取出错: {str(e)}")
                    continue

            # 判断PDF类型：文字型或图片型
            print(f"  PDF文本提取: 共{total_pages}页，提取到{len(text_content)}字符的有效文本")

            if len(text_content) > 300:  # 文字型PDF
                print("  → 检测为文字型PDF，使用70B大模型生成摘要")
                # 添加更明确的提示指令
                summary_prompt = (
                    "请用一段话简要总结以下PDF文档的主要内容，突出文档的核心主题和关键信息。"
                    "保持摘要简洁明了，不超过300字：\n\n"
                    f"{text_content[:6000]}"  # 限制输入长度
                )
                return summarize_with_blue_70b(summary_prompt)
            else:  # 图片型PDF
                print("  → 检测为图片型PDF，使用多模态模型生成摘要")
                # 提取第一页作为图片处理
                try:
                    from pdf2image import convert_from_bytes
                    images = convert_from_bytes(file_content, first_page=1, last_page=1)
                    if images:
                        img_byte_arr = BytesIO()
                        images[0].save(img_byte_arr, format='JPEG', quality=85)
                        img_data = img_byte_arr.getvalue()
                        # 递归调用处理图片
                        return summarize_with_multimodal(img_data, '.jpg')
                    else:
                        messages.append({
                            "role": "user",
                            "content": "未能从此PDF文件中提取任何图像页面",
                            "contentType": "text"
                        })
                except ImportError:
                    messages.append({
                        "role": "user",
                        "content": "处理图片型PDF需要安装pdf2image库",
                        "contentType": "text"
                    })
                except Exception as e:
                    messages.append({
                        "role": "user",
                        "content": f"PDF转图片失败: {str(e)}",
                        "contentType": "text"
                    })

        except Exception as e:
            print(f"  PDF处理异常: {str(e)}")
            messages.append({
                "role": "user",
                "content": f"PDF文件处理失败: {str(e)}",
                "contentType": "text"
            })
    else:
        # 其他文件类型处理
        try:
            text_content = file_content.decode('utf-8', errors='ignore')[:6000]
            messages.append({
                "role": "user",
                "content": f"请总结以下文档内容：{text_content}",
                "contentType": "text"
            })
        except:
            messages.append({
                "role": "user",
                "content": "无法解析此文件类型的内容",
                "contentType": "text"
            })

    # 生成请求ID（必需参数）
    request_id = str(uuid.uuid4())
    params = {'requestId': request_id}

    data = {
        'messages': messages,
        'model': 'BlueLM-Vision-prd',  # 使用支持图片理解的模型
        'sessionId': str(uuid.uuid4()),
        'extra': {'temperature': 0.7, 'max_tokens': 300}  # 适当限制输出长度
    }

    # 生成签名头
    headers = gen_sign_headers(APP_ID, APP_KEY, 'POST', '/vivogpt/completions', params)
    headers['Content-Type'] = 'application/json'

    for attempt in range(MAX_RETRY):
        try:
            response = requests.post(
                MULTIMODAL_URL,
                headers=headers,
                params=params,
                json=data,
                timeout=120
            )
            response.raise_for_status()
            result = response.json()

            if result.get('code') == 0:
                return result['data']['content'].strip()
            else:
                print(f"多模态模型错误: {result.get('msg', '未知错误')} (code: {result.get('code')})")
                return f"摘要生成失败: {result.get('msg', '未知错误')}"
        except Exception as e:
            print(f"多模态模型调用失败(尝试 {attempt + 1}/{MAX_RETRY}): {str(e)}")
            time.sleep(3)

    return "摘要生成失败: 超过最大重试次数"