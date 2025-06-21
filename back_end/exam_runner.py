import os
import json
from typing import List
from models.exam_template import ExamTemplate, QuestionRegion
from models.student_result import StudentResult, QuestionResult
from services.preprocessing_service import PreprocessingService
from services.multimodal_service import MultimodalService
from utils.multimodal_client import BlueMindMultimodalClient
from utils.data_utils import DataUtils

# =========================
EXAM_FOLDER = '../resources/exam_01_202406'
APP_ID = '2025393270'
APP_KEY = 'ifYSuyCcDqMTggex'
# 自动遍历 students 目录
STUDENT_IDS = [
    name for name in os.listdir(os.path.join(EXAM_FOLDER, 'students'))
    if os.path.isdir(os.path.join(EXAM_FOLDER, 'students', name)) and not name.startswith('.')
]
# =========================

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

if __name__ == '__main__':
    template_path = os.path.join(EXAM_FOLDER, 'template', 'exam_template.json')
    teacher_images_dir = os.path.join(EXAM_FOLDER, 'teacher_images')
    student_root_dir = os.path.join(EXAM_FOLDER, 'students')
    results_dir = os.path.join(EXAM_FOLDER, 'results_json')
    csv_output = os.path.join(EXAM_FOLDER, 'all_results.csv')

    os.makedirs(results_dir, exist_ok=True)

    exam_template = load_exam_template(template_path)
    preprocess = PreprocessingService(exam_template, teacher_images_dir, "")
    multimodal_client = BlueMindMultimodalClient(APP_ID, APP_KEY)
    multimodal_service = MultimodalService(multimodal_client, exam_template)

    all_results = []

    for student_id in STUDENT_IDS:
        student_image_dir = os.path.join(student_root_dir, student_id)
        preprocess.student_images_dir = student_image_dir

        print(f"🧠 正在处理学生 {student_id}...")
        try:
            merged_images = preprocess.process_student(student_id)
            student_result = multimodal_service.process_student(student_id, merged_images)
            DataUtils.save_student_json(student_result, results_dir)
            all_results.append(student_result)
        except Exception as e:
            print(f"⚠️ 学生 {student_id} 处理失败：{e}")
            continue

    DataUtils.export_all_to_csv(all_results, csv_output)
    print(f"\n✅ 批改完成，共处理 {len(all_results)} 位学生结果！")
