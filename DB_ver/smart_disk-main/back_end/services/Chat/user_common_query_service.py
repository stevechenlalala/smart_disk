from back_end.utils.Chat.General_Functions import memory_docx_to_text, call_blue_70b, call_multimodal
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
    """使用蓝心70B模型处理纯文本查询（兼容通用函数）"""
    return call_blue_70b(query, max_new_tokens=1024)


def process_file_and_query(file_path, file_extension, query=""):
    """根据文件类型处理带附件的查询"""
    # 读取文件内容
    with open(file_path, 'rb') as f:
        file_content = f.read()

    # 根据文件类型选择模型
    if file_extension in ['.txt', '.docx', '.doc']:
        print(f"  → 使用蓝心70B模型处理{file_extension}文件")

        # 提取文本内容
        text_content = ""
        try:
            if file_extension == '.docx':
                text_content = memory_docx_to_text(file_content)
            else:  # txt 或 doc
                try:
                    text_content = file_content.decode('utf-8', errors='ignore')
                except UnicodeDecodeError:
                    text_content = file_content.decode('gbk', errors='ignore')

            # 验证文本有效性
            if not text_content.strip():
                return "无法提取有效文本内容"

            if query:
                return call_blue_70b(
                    f"用户指令: {query}\n\n文件内容:\n{text_content[:6000]}",
                    max_new_tokens=3000
                )
            else:
                return call_blue_70b(
                    f"请用一段话简要总结以下文档的主要内容:\n\n{text_content[:6000]}",
                    max_new_tokens=300
                )

        except Exception as e:
            return f"文件处理失败: {str(e)}"

    else:
        print(f"  → 使用多模态模型处理{file_extension}文件")
        return call_multimodal(
            file_content,
            file_extension,
            prompt=query if query else "请详细描述这个文件的内容并生成一段简洁的摘要"
        )
