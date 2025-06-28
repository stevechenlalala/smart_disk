import os
import json
from typing import List
from models.student_result import StudentResult, QuestionResult
from models.exam_template import ExamTemplate, QuestionRegion
from utils.large_model_client import LargeModelClient
from services.report_service import ReportService

# =========================
# 配置区（只改这行考试文件夹）
EXAM_ID = 'exam_01_202406'
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
EXAM_DIR = os.path.join(BASE_DIR, 'resources', EXAM_ID)

RESULTS_DIR = os.path.join(EXAM_DIR, 'results_json')
REPORTS_DIR = os.path.join(EXAM_DIR, 'reports')
TEMPLATE_PATH = os.path.join(EXAM_DIR, 'template', 'exam_template.json')

APP_ID = '2025393270'
APP_KEY = 'ifYSuyCcDqMTggex'
# =========================


def load_exam_name(path: str) -> str:
    if not os.path.exists(path):
        raise FileNotFoundError(f"❌ 找不到模板文件：{path}")
    with open(path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        return data.get("template_name", "未命名考试")


def load_student_result(file_path: str) -> StudentResult:
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    question_results = [
        QuestionResult(
            question_id=q["question_id"],
            question_type=q["question_type"],
            answer_status=q["answer_status"],
            error_types=q["error_types"],
            error_reason=q["error_reason"],
            error_summary=q["error_summary"],
            raw_response=q.get("raw_response", "")
        )
        for q in data["question_results"]
    ]

    return StudentResult(
        student_id=data["student_id"],
        student_name=data["student_name"],
        exam_id=data["exam_id"],
        question_results=question_results
    )


if __name__ == '__main__':
    os.makedirs(REPORTS_DIR, exist_ok=True)
    exam_name = load_exam_name(TEMPLATE_PATH)

    # 1. 初始化模型服务
    model_client = LargeModelClient(APP_ID, APP_KEY)
    report_service = ReportService(model_client)

    # 2. 加载所有学生批改结果
    student_results: List[StudentResult] = []
    for filename in os.listdir(RESULTS_DIR):
        if filename.endswith('.json'):
            file_path = os.path.join(RESULTS_DIR, filename)
            try:
                student_result = load_student_result(file_path)
                student_results.append(student_result)
            except Exception as e:
                print(f"⚠ 跳过无效文件 {filename}：{e}")

    print(f"\n📊 共加载 {len(student_results)} 位学生分析结果。")

    # 3. 生成每位学生个性化报告
    for student_result in student_results:
        print(f"🧠 正在生成学生【{student_result.student_id}】报告...")
        student_report = report_service.generate_student_report(student_result)
        report_path = os.path.join(REPORTS_DIR, f"{student_result.student_id}_report.txt")
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(student_report)
        print(f"✅ 已保存至：{report_path}")

    # 4. 生成全班教师总结报告
    print("\n📘 正在生成全班总结报告...")
    class_report = report_service.generate_class_report(student_results, exam_name=exam_name)
    class_path = os.path.join(REPORTS_DIR, "class_report.txt")
    with open(class_path, 'w', encoding='utf-8') as f:
        f.write(class_report)
    print(f"📁 班级报告已保存至：{class_path}")

    print("\n🎉 所有报告已生成完毕！")
