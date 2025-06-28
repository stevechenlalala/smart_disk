import urllib
import requests
from io import BytesIO
import io
from PyPDF2 import PdfReader
from docx import Document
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