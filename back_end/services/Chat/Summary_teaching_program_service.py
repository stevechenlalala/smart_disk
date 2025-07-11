import os
from io import BytesIO
from PyPDF2 import PdfReader
import concurrent.futures
from back_end.utils.config import CONFIG
from back_end.utils.Chat.General_Functions import download_file_to_memory, memory_docx_to_text, call_blue_70b, call_multimodal

APP_ID = CONFIG['blue_lm']['APP_ID']  # 蓝心大模型appid
APP_KEY = CONFIG['blue_lm']['APP_KEY']  # 蓝心大模型appkey
BLUE_70B_URL = CONFIG['blue_lm']['BLUE_70B_URL']
MAX_RETRY = CONFIG['blue_lm']['MAX_RETRY']
MULTIMODAL_URL = CONFIG['blue_lm']['MULTIMODAL_URL']

def summary_teaching_program(access_token, remote_path, model='vivo-BlueLM-TB-Pro'):
    """
    教师助手功能 - 并发处理教学大纲生成知识点总结、备课建议和PPT大纲
    支持所有文件类型：docx/doc/pdf（文字型和图片型）和图片文件
    """
    # 下载文件到内存
    file_content = download_file_to_memory(access_token, remote_path)
    if not file_content:
        print(f"文件下载失败: {remote_path}")
        return None

    # 获取文件扩展名
    file_name = remote_path.split('/')[-1]
    file_extension = os.path.splitext(file_name)[1].lower()

    # 准备并发任务
    tasks = prepare_concurrent_tasks(file_content, file_extension, remote_path)

    if not tasks:
        return "无法处理此文件类型，仅支持docx/doc/pdf格式的教学大纲或图片文件"

    # 并发执行所有任务
    results = {}
    print(f"开始并发生成教学辅助内容 ({len(tasks)}个任务)...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(3, len(tasks))) as executor:
        # 提交所有任务
        future_to_task = {
            executor.submit(
                task["executor"],
                task["prompt"],
                task.get("file_content", None),
                task.get("file_extension", None),
                task.get("is_multimodal", False)
            ): task["name"]
            for task in tasks
        }

        # 收集结果
        for future in concurrent.futures.as_completed(future_to_task):
            task_name = future_to_task[future]
            try:
                result = future.result()
                results[task_name] = result
                print(f"任务完成: {task_name}")
            except Exception as e:
                results[task_name] = f"生成失败: {str(e)}"
                print(f"任务出错: {task_name}, 错误: {str(e)}")

    # 整合结果
    formatted_output = format_concurrent_results(results)
    return formatted_output


def prepare_concurrent_tasks(file_content, file_extension, remote_path):
    """
    准备并发任务 - 根据文件类型创建相应的处理任务
    返回任务列表，每个任务包含名称、提示词和执行函数
    """
    tasks = []

    # 处理Word文档
    if file_extension in ['.docx', '.doc']:
        print(f"处理Word文档: {remote_path}")
        try:
            if file_extension == '.docx':
                text_content = memory_docx_to_text(file_content)
            else:  # .doc
                try:
                    text_content = file_content.decode('utf-8', errors='ignore')
                except UnicodeDecodeError:
                    text_content = file_content.decode('gbk', errors='ignore')

            # 验证文本有效性
            if not text_content.strip() or "无法提取" in text_content:
                raise ValueError("文本内容提取失败")

            # 创建文本处理任务
            tasks.extend([
                {
                    "name": "知识点总结",
                    "prompt": generate_knowledge_summary_prompt(text_content),
                    "executor": execute_text_task
                },
                {
                    "name": "备课建议",
                    "prompt": generate_teaching_suggestion_prompt(text_content),
                    "executor": execute_text_task
                },
                {
                    "name": "PPT大纲",
                    "prompt": generate_ppt_outline_prompt(text_content),
                    "executor": execute_text_task
                }
            ])
        except Exception as e:
            print(f"Word文档处理失败: {str(e)}")
            return []

    # 处理PDF及图片文件
    elif file_extension in ['.pdf', '.jpg', '.jpeg', '.png']:
        print(f"处理图片文件: {remote_path}")
        # 创建多模态任务
        tasks.extend([
            {
                "name": "知识点总结",
                "prompt": generate_knowledge_summary_prompt(""),
                "executor": execute_multimodal_task,
                "file_content": file_content,
                "file_extension": file_extension,
                "is_multimodal": True
            },
            {
                "name": "备课建议",
                "prompt": generate_teaching_suggestion_prompt(""),
                "executor": execute_multimodal_task,
                "file_content": file_content,
                "file_extension": file_extension,
                "is_multimodal": True
            },
            {
                "name": "PPT大纲",
                "prompt": generate_ppt_outline_prompt(""),
                "executor": execute_multimodal_task,
                "file_content": file_content,
                "file_extension": file_extension,
                "is_multimodal": True
            }
        ])

    return tasks


def extract_pdf_text(file_content):
    """提取PDF文本内容"""
    reader = PdfReader(BytesIO(file_content))
    text_content = ""
    total_pages = len(reader.pages)

    # 增强文本提取功能
    for i, page in enumerate(reader.pages[:min(20, total_pages)]):  # 最多处理20页
        try:
            page_text = page.extract_text()
            if page_text:
                # 清理文本
                page_text = ' '.join(page_text.split())
                text_content += f"第{i + 1}页: {page_text}\n"
        except Exception as e:
            print(f"  第{i + 1}页提取出错: {str(e)}")

    return text_content


def convert_pdf_to_image(file_content):
    """将PDF第一页转换为图片"""
    try:
        from pdf2image import convert_from_bytes
        images = convert_from_bytes(file_content, first_page=1, last_page=1, dpi=200)
        if images:
            img_byte_arr = BytesIO()
            images[0].save(img_byte_arr, format='JPEG', quality=90)
            return img_byte_arr.getvalue()
    except ImportError:
        print("处理图片型PDF需要安装pdf2image库")
    except Exception as e:
        print(f"PDF转图片失败: {str(e)}")

    return None


def execute_text_task(prompt, *args):
    """执行文本模型任务"""
    return call_blue_70b(prompt, max_new_tokens=2000, temperature=0.5)


def execute_multimodal_task(prompt, file_content, file_extension, is_multimodal=True):

    return call_multimodal(file_content, file_extension, prompt=prompt, max_tokens=1500)

def generate_knowledge_summary_prompt(text_content):
    """生成知识点总结的提示词"""
    return (
        "你是一位经验丰富的教师助手，需要根据提供的课程大纲内容，生成详细的知识点总结：\n"
        "### 任务要求 ###\n"
        "1. 分章节列出所有核心知识点\n"
        "2. 每个知识点包含关键概念和简要解释\n"
        "3. 标注重点和难点内容\n"
        "4. 使用中文输出，结构清晰\n\n"
        "5. 简明扼要，字数300字以内\n"
        "课程大纲内容如下：\n"
        f"{text_content[:4000]}"  # 限制输入长度
    )


def generate_teaching_suggestion_prompt(text_content):
    """生成备课建议的提示词"""
    return (
        "你是一位经验丰富的教师助手，需要根据提供的课程大纲内容，生成专业备课建议：\n"
        "### 任务要求 ###\n"
        "1. 提供教学时间分配建议（课时安排）\n"
        "2. 针对重点难点设计教学活动\n"
        "3. 推荐教学资源和辅助材料\n"
        "4. 设计课堂互动环节\n"
        "5. 使用中文输出，结构清晰\n\n"
        "6. 简明扼要，字数300字以内\n"
        "课程大纲内容如下：\n"
        f"{text_content[:4000]}"  # 限制输入长度
    )


def generate_ppt_outline_prompt(text_content):
    """生成PPT大纲的提示词"""
    return (
        "你是一位经验丰富的教师助手，需要根据提供的课程大纲内容，生成PPT大纲设计方案：\n"
        "### 任务要求 ###\n"
        "1. 按课时设计PPT结构（至少5课时）\n"
        "2. 每课时包含5-8张幻灯片\n"
        "3. 每张幻灯片注明标题和主要内容要点\n"
        "4. 使用中文输出，结构清晰\n\n"
        "5. 简明扼要，字数300字以内\n"
        "课程大纲内容如下：\n"
        f"{text_content[:4000]}"  # 限制输入长度
    )


def format_concurrent_results(results):
    """格式化并发生成的结果"""
    output = "📚 教学大纲分析--知识点总结、备课建议及PPT大纲 📚\n\n"
    output += "=" * 60 + "\n"

    # 有序输出三个部分
    for section in ["知识点总结", "备课建议", "PPT大纲"]:
        content = results.get(section, "该部分内容生成失败")
        output += f"\n🌟 {section} 🌟\n"
        output += "-" * 50 + "\n"
        output += content + "\n"

    output += "\n" + "=" * 60 + "\n"
    output += "💡 提示：您可以根据这些建议进行课程设计和备课准备！"
    return output

