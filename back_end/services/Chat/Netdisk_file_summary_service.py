import concurrent.futures
import csv
import os
import time

from back_end.utils.Chat.get_all_files import get_all_files
from back_end.utils.config import CONFIG, CSV_HEADERS
from back_end.utils.Chat.General_Functions import download_file_to_memory, memory_docx_to_text, generate_download_url, call_blue_70b, call_multimodal
# 配置信息
APP_ID = CONFIG['blue_lm']['APP_ID']  # 蓝心大模型appid
APP_KEY =  CONFIG['blue_lm']['APP_KEY'] # 蓝心大模型appkey
BLUE_70B_URL = CONFIG['blue_lm']['BLUE_70B_URL']
MULTIMODAL_URL = CONFIG['blue_lm']['MULTIMODAL_URL']
CSV_HEADERS = CSV_HEADERS
MAX_RETRY = CONFIG['blue_lm']['MAX_RETRY'] # 模型调用重试次数
CONCURRENCY_LEVEL = 4 # 并发级别，用于为所有文件生成索引
DELAY_BETWEEN_REQUESTS = CONFIG['blue_lm']['DELAY_BETWEEN_REQUESTS']  # 请求之间的延迟（秒）
def process_file(access_token, file_info):
    """处理单个文件生成摘要（线程安全）"""
    file_path = file_info['path']
    file_name = file_info['name']
    file_extension = os.path.splitext(file_name)[1].lower()
    mtime = file_info['mtime']

    print(f"处理文件: {file_name}")

    try:
        # 下载文件到内存
        file_content = download_file_to_memory(access_token, file_path)
        if not file_content:
            print(f"  ✗ 文件下载失败")
            return {
                'file_name': file_name,
                'file_extension': file_extension,
                'summary': "文件下载失败",
                'mtime': mtime,
                'file_path': file_path,
                'download_url': "",
                'status': "error"
            }

        # 根据文件类型生成摘要
        summary = ""
        if file_extension in ['.txt', '.docx', '.doc']:
            print(f"  → 使用蓝心70B模型处理{file_extension}文件")

            # 提取文本内容
            if file_extension == '.docx':
                text_content = memory_docx_to_text(file_content)
            else:  # txt 或 doc
                try:
                    text_content = file_content.decode('utf-8', errors='ignore')
                except UnicodeDecodeError:
                    text_content = file_content.decode('gbk', errors='ignore')

            # 验证文本有效性
            if not text_content.strip() or "无法提取" in text_content:
                raise ValueError("文本内容提取失败")

            summary = call_blue_70b(f"请用一段话简要总结以下文档的主要内容:\n\n{text_content[:6000]}",
                                    max_new_tokens=300)
        else:
            print(f"  → 使用多模态模型生成摘要 ({file_extension}文件)")
            summary = call_multimodal(file_content, file_extension,
                                      prompt="请详细描述这个文件的内容并生成一段简洁的摘要")
        # 生成下载链接
        download_url = generate_download_url(access_token, file_path)

        print(f"  ✓ 摘要生成成功")
        return {
            'file_name': file_name,
            'file_extension': file_extension,
            'summary': summary,
            'mtime': mtime,
            'file_path': file_path,
            'download_url': download_url,
            'status': "success"
        }

    except Exception as e:
        error_msg = f"处理失败: {str(e)}"
        print(f"  ✗ {error_msg}")
        return {
            'file_name': file_name,
            'file_extension': file_extension,
            'summary': error_msg,
            'mtime': mtime,
            'file_path': file_path,
            'download_url': "",
            'status': "error"
        }


def summary_all_files(access_token, output_dir='file_summary'):
    """
    并发生成所有文件的摘要并保存为CSV，文件名固定为 Netdisk_file_summary.csv

    参数:
        access_token: 百度网盘API访问令牌
        output_dir: 输出目录，默认为'file_summary'
    """
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)

    # 固定文件名：Netdisk_file_summary.csv
    csv_path = os.path.join(output_dir, "Netdisk_file_summary.csv")

    # 获取所有文件列表
    all_files = get_all_files(access_token, '/')
    if not all_files:
        print("未找到任何文件")
        return csv_path

    total_files = len(all_files)
    print(f"开始并发处理 {total_files} 个文件的摘要生成 (并发度: {CONCURRENCY_LEVEL})...")

    # 创建CSV文件（覆盖模式）
    with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=CSV_HEADERS)
        writer.writeheader()

        success_count = 0
        error_count = 0
        processed_count = 0

        # 使用线程池并发处理文件
        with concurrent.futures.ThreadPoolExecutor(max_workers=CONCURRENCY_LEVEL) as executor:
            # 提交所有文件处理任务
            future_to_file = {
                executor.submit(process_file, access_token, file_info): file_info
                for file_info in all_files
            }

            # 处理完成的任务
            for future in concurrent.futures.as_completed(future_to_file):
                processed_count += 1
                file_info = future_to_file[future]

                try:
                    result = future.result()

                    # 更新统计信息
                    if result['status'] == "success":
                        success_count += 1
                    else:
                        error_count += 1

                    # 写入CSV（保持顺序）
                    writer.writerow({
                        '文件名': result['file_name'],
                        '文件类型': result['file_extension'],
                        '摘要': result['summary'],
                        '修改时间': result['mtime'],
                        '文件路径': result['file_path'],
                        '下载链接': result['download_url']
                    })

                    # 显示进度
                    progress = processed_count / total_files * 100
                    print(
                        f"进度: {processed_count}/{total_files} ({progress:.1f}%), 成功: {success_count}, 失败: {error_count}")

                except Exception as e:
                    error_count += 1
                    print(f"处理文件时发生异常: {str(e)}")

                # 添加延迟避免请求过于频繁
                time.sleep(DELAY_BETWEEN_REQUESTS)

    # 生成结果报告
    result_msg = f"文件摘要生成完成! 总计: {total_files}, 成功: {success_count}, 失败: {error_count}\n"
    result_msg += f"摘要文件已保存到: {csv_path}\n"

    return result_msg
