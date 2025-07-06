import os
from io import BytesIO
from PyPDF2 import PdfReader
import uuid
import base64
import requests
import time
import concurrent.futures
from back_end.utils.SmartGrader.auth_util import gen_sign_headers
from back_end.utils.config import CONFIG
from back_end.utils.General_Functions import download_file_to_memory, memory_docx_to_text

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

    # 处理PDF文档
    elif file_extension == '.pdf':
        print(f"处理PDF文档: {remote_path}")
        try:
            # 尝试提取文本内容
            text_content = extract_pdf_text(file_content)

            # 判断PDF类型：文字型或图片型
            if len(text_content) < 300:  # 图片型PDF
                print("  → 检测为图片型PDF，创建多模态任务")
                # 提取第一页作为图片处理
                img_data = convert_pdf_to_image(file_content)
                if img_data:
                    # 创建多模态任务
                    tasks.extend([
                        {
                            "name": "知识点总结",
                            "prompt": generate_knowledge_summary_prompt(""),
                            "executor": execute_multimodal_task,
                            "file_content": img_data,
                            "file_extension": file_extension,
                            "is_multimodal": True
                        },
                        {
                            "name": "备课建议",
                            "prompt": generate_teaching_suggestion_prompt(""),
                            "executor": execute_multimodal_task,
                            "file_content": img_data,
                            "file_extension": file_extension,
                            "is_multimodal": True
                        },
                        {
                            "name": "PPT大纲",
                            "prompt": generate_ppt_outline_prompt(""),
                            "executor": execute_multimodal_task,
                            "file_content": img_data,
                            "file_extension": file_extension,
                            "is_multimodal": True
                        }
                    ])
                else:
                    return []
            else:
                print(f"  PDF文本提取成功，共提取{len(text_content)}字符")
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
            print(f"PDF处理异常: {str(e)}")
            return []

    # 处理图片文件
    elif file_extension in ['.jpg', '.jpeg', '.png']:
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
    """执行多模态模型任务"""
    # 根据任务类型定制提示词
    task_prompt = ""
    if "知识点总结" in prompt:
        task_prompt = "请根据图片内容生成详细的知识点总结"
    elif "备课建议" in prompt:
        task_prompt = "请根据图片内容生成专业的备课建议"
    elif "PPT大纲" in prompt:
        task_prompt = "请根据图片内容生成PPT大纲设计方案"

    # 添加通用指令
    full_prompt = (
        "这是一张课程大纲的图片，可能是教学大纲、课程计划或教学内容。\n"
        "请作为教师助手完成以下任务：\n"
        f"1. {task_prompt}\n"
        "2. 输出格式要求：\n"
        "   - 内容描述\n"
        "   - 任务结果\n"
        "请使用中文输出，结构清晰"
    )

    return process_with_multimodal(file_content, file_extension, custom_prompt=full_prompt)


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


def process_with_multimodal(file_content, file_extension, custom_prompt=None, is_teacher_assistant=True):
    """
    使用多模态模型处理内容（支持自定义提示词）
    """
    messages = []

    if file_extension in ['.jpg', '.jpeg', '.png', '.pdf']:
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

        # 生成图片请求
        encoded_image = base64.b64encode(file_content).decode('utf-8')
        messages.append({
            "role": "user",
            "content": "data:image/jpeg;base64," + encoded_image,
            "contentType": "image"
        })

        # 使用自定义提示词或默认提示词
        if custom_prompt:
            prompt_text = custom_prompt
        else:
            prompt_text = (
                "这是一张课程大纲的图片，可能是教学大纲、课程计划或教学内容。"
                "请作为教师助手完成以下任务：\n\n"
                "1. 详细描述图片中的内容（包括标题、章节结构、主要知识点等）\n"
                "2. 基于识别的内容，生成知识点总结、备课建议和PPT大纲\n"
                "3. 输出格式：\n"
                "   ### 内容描述 ###\n"
                "   [详细描述图片内容]\n"
                "   ### 知识点总结 ###\n"
                "   [分点列出核心知识点]\n"
                "   ### 备课建议 ###\n"
                "   [提供实用的教学建议]\n"
                "   ### PPT大纲 ###\n"
                "   [设计PPT结构]"
            )

        messages.append({
            "role": "user",
            "content": prompt_text,
            "contentType": "text"
        })

    # 生成请求ID（必需参数）
    request_id = str(uuid.uuid4())
    params = {'requestId': request_id}

    data = {
        'messages': messages,
        'model': 'BlueLM-Vision-prd',  # 使用支持图片理解的模型
        'sessionId': str(uuid.uuid4()),
        'extra': {'temperature': 0.5, 'max_tokens': 1500}  # 增加输出长度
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
                timeout=180  # 增加超时时间
            )
            response.raise_for_status()
            result = response.json()

            if result.get('code') == 0:
                content = result['data']['content'].strip()
                return content
            else:
                error_msg = f"多模态模型错误: {result.get('msg', '未知错误')} (code: {result.get('code')})"
                print(error_msg)
                return error_msg
        except Exception as e:
            print(f"多模态模型调用失败(尝试 {attempt + 1}/{MAX_RETRY}): {str(e)}")
            time.sleep(3)

    return "处理失败: 超过最大重试次数"


def call_blue_70b(prompt, max_new_tokens=5000, temperature=0.7):
    """通用蓝心70B模型调用函数"""
    # 生成唯一的requestId（必需参数）
    request_id = str(uuid.uuid4())
    params = {'requestId': request_id}

    data = {
        'prompt': prompt,
        'model': 'vivo-BlueLM-TB-Pro',
        'sessionId': str(uuid.uuid4()),
        'extra': {
            'temperature': temperature,
            'max_new_tokens': max_new_tokens,
            'top_p': 0.85  # 增加多样性
        }
    }

    # 生成签名头（包含URL参数）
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
                return f"模型错误: {result.get('msg', '未知错误')}"
        except Exception as e:
            print(f"模型调用失败(尝试 {attempt + 1}/{MAX_RETRY}): {str(e)}")
            time.sleep(2)

    return "处理失败: 超过最大重试次数"
