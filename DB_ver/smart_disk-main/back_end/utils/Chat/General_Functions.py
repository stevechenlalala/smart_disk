import urllib
import io
from docx import Document
import requests
import base64
import uuid
import time
from io import BytesIO
from PyPDF2 import PdfReader
from back_end.utils.config import CONFIG
from back_end.utils.auth_util import gen_sign_headers

# 配置信息
APP_ID = CONFIG['blue_lm']['APP_ID']
APP_KEY = CONFIG['blue_lm']['APP_KEY']
BLUE_70B_URL = CONFIG['blue_lm']['BLUE_70B_URL']
MULTIMODAL_URL = CONFIG['blue_lm']['MULTIMODAL_URL']
MAX_RETRY = CONFIG['blue_lm']['MAX_RETRY']

def call_blue_70b(prompt, max_new_tokens=3000, temperature=0.7):
    """
    通用的蓝心70B模型调用函数
    :param prompt: 提示词
    :param max_new_tokens: 最大输出长度
    :param temperature: 温度参数
    :return: 模型返回的内容
    """
    # 生成唯一的requestId
    request_id = str(uuid.uuid4())
    params = {'requestId': request_id}

    data = {
        'prompt': prompt,
        'model': 'vivo-BlueLM-TB-Pro',
        'sessionId': str(uuid.uuid4()),
        'extra': {
            'temperature': temperature,
            'max_new_tokens': max_new_tokens,
            'top_p': 0.85
        }
    }

    # 生成签名头
    headers = gen_sign_headers(APP_ID, APP_KEY, 'POST', '/vivogpt/completions', params)
    headers['Content-Type'] = 'application/json'

    for attempt in range(MAX_RETRY):
        try:
            response = requests.post(
                BLUE_70B_URL,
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
                print(f"蓝心70B模型错误: {result.get('msg', '未知错误')}")
                return f"调用失败: {result.get('msg', '未知错误')}"
        except Exception as e:
            print(f"蓝心70B模型调用失败(尝试 {attempt + 1}/{MAX_RETRY}): {str(e)}")
            time.sleep(2)

    return "调用失败: 超过最大重试次数"


def call_multimodal(file_content, file_extension, prompt="", max_tokens=1500, temperature=0.7):
    """
    通用的多模态模型调用函数
    :param file_content: 文件内容（二进制）
    :param file_extension: 文件扩展名
    :param prompt: 自定义提示词
    :param max_tokens: 最大输出长度
    :param temperature: 温度参数
    :return: 模型返回的内容
    """
    messages = []

    # 处理图片类型的文件
    if file_extension in ['.jpg', '.jpeg', '.png']:
        # 压缩大尺寸图片
        max_size = 4 * 1024 * 1024  # 4MB
        if len(file_content) > max_size:
            print(f"警告：图片太大({len(file_content) // 1024}KB)，进行压缩处理")
            from PIL import Image
            try:
                img = Image.open(BytesIO(file_content))
                img.thumbnail((1024, 1024))
                buffer = BytesIO()
                img.save(buffer, format='JPEG', quality=75)
                file_content = buffer.getvalue()
            except Exception as e:
                print(f"图片压缩失败: {str(e)}")

        # 添加图片消息
        encoded_image = base64.b64encode(file_content).decode('utf-8')
        messages.append({
            "role": "user",
            "content": "data:image/jpeg;base64," + encoded_image,
            "contentType": "image"
        })

        # 添加文本提示词
        if prompt:
            messages.append({
                "role": "user",
                "content": prompt,
                "contentType": "text"
            })
        else:
            messages.append({
                "role": "user",
                "content": "请详细描述这张图片的内容并生成一段简洁的摘要",
                "contentType": "text"
            })

    # 处理PDF类型的文件
    elif file_extension == '.pdf':
        # 提取PDF文本内容
        try:
            reader = PdfReader(BytesIO(file_content))
            text_content = ""
            for i, page in enumerate(reader.pages[:5]):  # 最多处理5页
                try:
                    page_text = page.extract_text()
                    if page_text:
                        text_content += f"第{i + 1}页: {page_text}\n"
                except Exception as e:
                    print(f"第{i + 1}页提取出错: {str(e)}")

            # 判断PDF类型：文字型或图片型
            if len(text_content) >= 300:  # 文字型PDF
                if prompt:
                    prompt_text = prompt
                else:
                    prompt_text = "请用一段话简要总结以下文档的主要内容"

                # 使用call_blue_70b处理文本内容
                return call_blue_70b(f"{prompt_text}\n\n{text_content[:6000]}",
                                     max_new_tokens=max_tokens,
                                     temperature=temperature)

            else:  # 图片型PDF
                # 提取第一页作为图片处理
                try:
                    from pdf2image import convert_from_bytes
                    images = convert_from_bytes(file_content, first_page=1, last_page=1, dpi=200)
                    if images:
                        img_byte_arr = BytesIO()
                        images[0].save(img_byte_arr, format='JPEG', quality=90)
                        file_content = img_byte_arr.getvalue()

                        # 重新调用多模态处理图片
                        return call_multimodal(file_content, '.jpg', prompt, max_tokens, temperature)
                except ImportError:
                    print("处理图片型PDF需要安装pdf2image库")
                    return "处理失败: 缺少pdf2image库"
                except Exception as e:
                    print(f"PDF转图片失败: {str(e)}")
                    return f"处理失败: {str(e)}"

        except Exception as e:
            print(f"PDF处理异常: {str(e)}")
            return f"PDF处理失败: {str(e)}"

    # 其他文件类型
    else:
        try:
            text_content = file_content.decode('utf-8', errors='ignore')[:6000]
            if prompt:
                prompt_text = prompt
            else:
                prompt_text = "请总结以下文档内容"
            return call_blue_70b(f"{prompt_text}\n\n{text_content}",
                                 max_new_tokens=max_tokens,
                                 temperature=temperature)
        except:
            return "无法解析此文件类型的内容"

    # 生成请求ID
    request_id = str(uuid.uuid4())
    params = {'requestId': request_id}

    data = {
        'messages': messages,
        'model': 'BlueLM-Vision-prd',
        'sessionId': str(uuid.uuid4()),
        'extra': {
            'temperature': temperature,
            'max_tokens': max_tokens
        }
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
                print(f"多模态模型错误: {result.get('msg', '未知错误')}")
                return f"调用失败: {result.get('msg', '未知错误')}"
        except Exception as e:
            print(f"多模态模型调用失败(尝试 {attempt + 1}/{MAX_RETRY}): {str(e)}")
            time.sleep(3)

    return "调用失败: 超过最大重试次数"

# 生成百度网盘文件的下载链接
def generate_download_url(access_token, remote_path):
    base_url = "https://pan.baidu.com/rest/2.0/xpan/file"
    params = {
        'method': 'download',
        'apps/': '',
        'access_token': access_token,
        'path': remote_path
    }
    query = urllib.parse.urlencode(params)
    # print(query)
    return f"{base_url}?{query}"

def download_file_to_memory(access_token, file_path):
    """下载文件到内存"""
    download_url = generate_download_url(access_token, file_path)
    try:
        response = requests.get(download_url, stream=True, timeout=30)
        response.raise_for_status()
        return response.content
    except Exception as e:
        print(f"文件下载失败: {file_path} - {str(e)}")
        return None

def memory_docx_to_text(file_content):
    """将内存中的docx文件内容转换为文本"""
    try:
        # 验证文件大小
        if len(file_content) < 100:  # 最小文件大小检查
            return "文档内容过小或无效"

        # 使用BytesIO创建文件流
        doc_stream = BytesIO(file_content)
        document = Document(doc_stream)
        return '\n'.join(p.text for p in document.paragraphs if p.text.strip())
    except Exception as e:
        print(f"  ! DOCX文本提取失败: {str(e)}")
        return "无法提取文档内容"

def extract_text_from_pdf(pdf_content):
    """从PDF内容中提取文本"""
    try:
        reader = PdfReader(io.BytesIO(pdf_content))
        text = ""
        for page in reader.pages:
            text += page.extract_text() or ""
        return text
    except Exception as e:
        print(f"PDF文本提取失败: {str(e)}")
        return "PDF文本提取失败"