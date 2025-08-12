import os
import json
import time
from back_end.models.SmartGrader.exam_template import ExamTemplate, QuestionRegion
from back_end.services.SmartGrader.preprocessing_service import PreprocessingService
from back_end.services.SmartGrader.multimodal_service import MultimodalService
from back_end.utils.SmartGrader.multimodal_client import BlueMindMultimodalClient
from back_end.utils.SmartGrader.data_utils import DataUtils

def load_exam_template(template_path: str) -> ExamTemplate:
    with open(template_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    question_regions = [QuestionRegion(**q) for q in data['question_regions']]
    return ExamTemplate(
        template_id=data['template_id'],
        template_name=data['template_name'],
        create_time=data['create_time'],
        question_regions=question_regions
    )

def process_all_students(folder_name: str, log_callback=print):
    """
    遍历该试卷目录中所有学生，执行预处理 + 多模态分析，返回处理人数和日志列表。
    """
    APP_ID = '2025393270'
    APP_KEY = 'ifYSuyCcDqMTggex'

    base_dir = os.path.join('resources', folder_name)
    template_path = os.path.join(base_dir, 'template', 'exam_template.json')
    teacher_dir = os.path.join(base_dir, 'teacher_images')
    student_root = os.path.join(base_dir, 'student_images')
    result_dir = os.path.join(base_dir, 'results_json')
    csv_path = os.path.join(base_dir, 'all_results.csv')

    logs = []
    def log(msg):
        logs.append(msg)
        log_callback(msg)

    if not os.path.exists(template_path):
        raise FileNotFoundError(f"❌ 模板文件不存在: {template_path}")
    if not os.path.exists(student_root):
        raise FileNotFoundError(f"❌ 学生图像目录不存在: {student_root}")

    os.makedirs(result_dir, exist_ok=True)

    exam_template = load_exam_template(template_path)
    multimodal_client = BlueMindMultimodalClient(APP_ID, APP_KEY)
    multimodal_service = MultimodalService(multimodal_client, exam_template)

    student_ids = [
        name for name in os.listdir(student_root)
        if os.path.isdir(os.path.join(student_root, name)) and not name.startswith('.')
    ]

    all_results = []

    for idx, student_id in enumerate(student_ids):
        log(f"📘 开始处理第 {idx+1} 位学生（学号：{student_id}）")
        student_dir = os.path.join(student_root, student_id)

        try:
            pre = PreprocessingService(exam_template, teacher_dir, student_dir)
            merged_images = pre.process_student(student_id)

            student_result = multimodal_service.process_student(student_id, merged_images)
            DataUtils.save_student_json(student_result, result_dir)
            all_results.append(student_result)

            log(f"✅ 学号 {student_id} 分析成功，共合成 {len(merged_images)} 张题目图")
        except Exception as e:
            log(f"❌ 学号 {student_id} 分析失败：{e}")
            continue

    DataUtils.export_all_to_csv(all_results, csv_path)
    log(f"🎯 全部完成，共分析 {len(all_results)} 位学生")

    return len(all_results), logs

def process_all_students_streaming(folder_name: str):
    """
    用于 SSE 流式日志输出 + 汇总导出
    """
    APP_ID = '2025393270'
    APP_KEY = 'ifYSuyCcDqMTggex'

    base_dir = os.path.join('resources', folder_name)
    template_path = os.path.join(base_dir, 'template', 'exam_template.json')
    teacher_dir = os.path.join(base_dir, 'teacher_images')
    student_base = os.path.join(base_dir, 'student_images')
    result_dir = os.path.join(base_dir, 'results_json')
    csv_path = os.path.join(base_dir, 'all_results.csv')

    if not os.path.exists(template_path):
        yield f"❌ 模板文件不存在: {template_path}"
        return

    student_ids = [
        name for name in os.listdir(student_base)
        if os.path.isdir(os.path.join(student_base, name))
    ]

    os.makedirs(result_dir, exist_ok=True)

    exam_template = load_exam_template(template_path)
    multimodal_client = BlueMindMultimodalClient(APP_ID, APP_KEY)
    multimodal_service = MultimodalService(multimodal_client, exam_template)

    all_results = []

    for sid in student_ids:
        try:
            yield f"📘 正在分析学生 {sid}..."
            student_path = os.path.join(student_base, sid)
            pre = PreprocessingService(exam_template, teacher_dir, student_path)
            merged_images = pre.process_student(sid)
            result = multimodal_service.process_student(sid, merged_images)
            DataUtils.save_student_json(result, result_dir)
            all_results.append(result)
            yield f"✅ 学号 {sid} 分析完成，共生成 {len(merged_images)} 张图像"
            time.sleep(0.2)
        except Exception as e:
            yield f"❌ 学号 {sid} 处理失败：{str(e)}"

    DataUtils.export_all_to_csv(all_results, csv_path)
    yield f"🎯 全部完成，共分析 {len(all_results)} 位学生"


# 🧪 调试入口（可忽略）
if __name__ == '__main__':
    folder = input("请输入要分析的试卷文件夹名：").strip()
    count, logs = process_all_students(folder)
    print(f"完成，共处理 {count} 位学生")
