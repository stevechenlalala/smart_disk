import re
import csv
import uuid
import requests
from back_end.utils.SmartGrader.auth_util import gen_sign_headers
from back_end.utils.config import CONFIG

APP_ID = CONFIG['blue_lm']['APP_ID']  # 蓝心大模型appid
APP_KEY =  CONFIG['blue_lm']['APP_KEY'] # 蓝心大模型appkey
BLUE_70B_URL = CONFIG['blue_lm']['BLUE_70B_URL']

def smart_search(csv_path, query, top_k=3):
    """智能搜索匹配文件 - 返回格式化字符串结果"""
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
                    '下载链接': row['下载链接'],
                    '文件类型': row['文件类型'],
                    '修改时间': row['修改时间']
                })
    except Exception as e:
        print(f"CSV文件读取失败: {str(e)}")
        return "无法读取文件摘要列表"

    # 简化提示词 - 只要求返回文件名列表
    prompt = (
            "你是一个专业文件搜索助手，需要根据用户查询找出最相关的文件。\n\n"
            "用户查询：\"" + query + "\"\n\n"
                                    "以下是可搜索的文件列表（包含文件名、摘要片段、文件类型和最后修改时间）：\n"
    )
    # 添加文件信息到提示词
    for i, file in enumerate(files[:50], 1):
        prompt += f"{i}. 文件名: {file['文件名']}\n"
        prompt += f"   摘要: {file['摘要'][:200]}{'...' if len(file['摘要']) > 200 else ''}\n"
        prompt += f"   类型: {file['文件类型']}, 修改时间: {file['修改时间']}\n"
    prompt += (
        "\n### 任务要求 ###\n"
        f"1. 找出与用户查询最相关的3个文件（考虑文件名、摘要、修改时间和文件类型）\n"
        "2. 仅返回文件名列表，不要添加任何额外文本或解释\n"
        "3. 文件名必须与列表中的原始文件名完全匹配（包括扩展名）\n"
        "4. 使用以下格式：文件名1, 文件名2, 文件名3\n\n"
        "注意：如果找不到相关文件，请返回空列表"
    )
    print(prompt)
    # 调用蓝心70B进行智能搜索
    try:
        # 生成唯一的requestId
        request_id = str(uuid.uuid4())
        params = {'requestId': request_id}

        data = {
            'prompt': prompt,
            'model': 'vivo-BlueLM-TB-Pro',
            'sessionId': str(uuid.uuid4()),
            'extra': {
                'temperature': 0.1,
                'max_new_tokens': 200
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
            # 解析模型返回的文件名列表
            content = result['data']['content'].strip()
            matched_files = parse_model_output(content, files)

            # 构建格式化结果字符串
            if not matched_files:
                return f"没有找到符合'{query}'的文件"

            result_str = f"根据您的百度网盘文件列表，符合'{query}'的文件是：\n\n"

            for i, file in enumerate(matched_files[:top_k], 1):
                result_str += f"文件 {i}:\n"
                result_str += f"文件名：{file['文件名']}\n"
                result_str += f"摘要：{file['摘要']}\n"
                result_str += f"修改时间：{file['修改时间']}\n"
                result_str += f"文件路径：{file['文件路径']}\n"
                result_str += f"点击下载链接进行下载：{file['下载链接']}\n\n"

            return result_str
        else:
            error_msg = f"智能搜索失败: {result.get('msg', '未知错误')}"
            print(error_msg)
            return error_msg
    except Exception as e:
        error_msg = f"智能搜索异常: {str(e)}"
        print(error_msg)
        return error_msg


def parse_model_output(model_output, file_list):
    """解析模型返回的文件名列表并在原始文件中查找完整信息"""
    # 尝试匹配逗号分隔的文件名列表
    matches = re.findall(r"([^,]+?)(?=,|$)", model_output)
    matched_filenames = [m.strip() for m in matches]

    # 在原始文件中查找匹配项
    results = []
    for filename in matched_filenames:
        for file in file_list:
            # 使用相似度匹配，避免大小写或空格差异
            if filename.lower() in file['文件名'].lower():
                results.append(file)
                break

    return results
