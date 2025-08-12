import csv
import uuid
import requests
from back_end.utils.SmartGrader.auth_util import gen_sign_headers
from back_end.utils.config import CONFIG

APP_ID = CONFIG['blue_lm']['APP_ID']  # 蓝心大模型appid
APP_KEY =  CONFIG['blue_lm']['APP_KEY'] # 蓝心大模型appkey
BLUE_70B_URL = CONFIG['blue_lm']['BLUE_70B_URL']

def smart_organize_suggestion(csv_path):
    """
    智能文件归档建议功能
    分析CSV文件中的文件信息，提供文件归档、整理和重命名建议
    """
    # 读取CSV文件内容
    files = []
    try:
        with open(csv_path, 'r', encoding='utf-8') as csvfile:
            reader = csv.DictReader(csvfile)
            for row in reader:
                files.append({
                    '文件名': row['文件名'],
                    '摘要': row['摘要'],
                    '文件路径': row['文件路径'],
                    '文件类型': row['文件类型'],
                    '修改时间': row['修改时间']
                })
        print(f"成功读取 {len(files)} 个文件的信息")
    except Exception as e:
        print(f"CSV文件读取失败: {str(e)}")
        return "无法读取文件摘要列表"

    # 构建提示词 - 包含文件信息和要求
    prompt = (
        "你是一个专业的文件管理助手，需要根据提供的文件信息给出文件归档整理建议。\n\n"
        "### 文件列表 ###\n"
        "以下是最多50个文件的信息（文件名、摘要、文件类型和修改时间）：\n"
    )

    # 添加文件信息到提示词
    for i, file in enumerate(files[:50], 1):
        prompt += f"{i}. 文件名: {file['文件名']}\n"
        prompt += f"   摘要: {file['摘要'][:150]}{'...' if len(file['摘要']) > 150 else ''}\n"
        prompt += f"   类型: {file['文件类型']}, 修改时间: {file['修改时间']}\n"

    prompt += (
        "\n### 任务要求 ###\n"
        "1. 分析文件名、摘要和修改时间，识别相似的文件组（如相同主题、相同项目等）\n"
        "2. 提出归档建议：建议新建哪些文件夹，哪些文件应放入哪些文件夹\n"
        "3. 提出重命名建议：对文件名不清晰的文件给出更清晰的文件名建议（使用中文）\n"
        "4. 建议要删除的冗余文件（如有）\n"
        "5. 按以下格式组织回答：\n\n"
        "### 归档建议 ###\n"
        "[列出建议新建的文件夹和应放入的文件名]\n\n"
        "### 重命名建议 ###\n"
        "[列出建议重命名的文件及其新文件名]\n\n"
        "### 其他建议 ###\n"
        "[其他整理建议，如删除冗余文件等]"
    )

    print("正在生成归档建议...")

    # 调用蓝心70B进行智能归档建议
    try:
        # 生成唯一的requestId
        request_id = str(uuid.uuid4())
        params = {'requestId': request_id}

        data = {
            'prompt': prompt,
            'model': 'vivo-BlueLM-TB-Pro',
            'sessionId': str(uuid.uuid4()),
            'extra': {
                'temperature': 0.2,  # 较低的随机性以确保建议的稳定性
                'max_new_tokens': 1000  # 增加输出长度以容纳详细建议
            }
        }

        # 生成签名头
        headers = gen_sign_headers(APP_ID, APP_KEY, 'POST', '/vivogpt/completions', params)
        headers['Content-Type'] = 'application/json'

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
            content = result['data']['content'].strip()

            # 美化输出格式
            formatted_content = format_organize_suggestion(content)

            return formatted_content
        else:
            error_msg = f"归档建议生成失败: {result.get('msg', '未知错误')}"
            print(error_msg)
            return error_msg
    except Exception as e:
        error_msg = f"归档建议生成异常: {str(e)}"
        print(error_msg)
        return error_msg


def format_organize_suggestion(content):
    """格式化归档建议输出，添加标题和分隔线"""
    # 识别内容中的各个部分
    sections = {
        "归档建议": "### 归档建议 ###",
        "重命名建议": "### 重命名建议 ###",
        "其他建议": "### 其他建议 ###"
    }

    formatted = "📁 智能文件归档建议 📁\n\n"
    formatted += "根据您的文件信息，以下是专业的整理建议：\n\n"
    formatted += "=" * 60 + "\n\n"

    # 尝试提取各个部分
    found_sections = 0
    for title, marker in sections.items():
        if marker in content:
            start_idx = content.index(marker) + len(marker)
            end_idx = content.find("###", start_idx) if title != "其他建议" else len(content)
            section_content = content[start_idx:end_idx].strip()

            formatted += f"⭐ {title} ⭐\n"
            formatted += "-" * 50 + "\n"
            formatted += section_content + "\n\n"
            found_sections += 1

    # 如果没有识别到特定部分，直接返回原始内容
    if found_sections == 0:
        formatted += content
    else:
        formatted += "=" * 60 + "\n"
        formatted += "💡 提示：您可以根据这些建议整理您的文件，使网盘更加有序易用！"

    return formatted
