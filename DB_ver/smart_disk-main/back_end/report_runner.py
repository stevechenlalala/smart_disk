import os
import json
from typing import List
from back_end.models.SmartGrader.student_result import StudentResult, QuestionResult
from back_end.utils.SmartGrader.large_model_client import LargeModelClient
from back_end.services.SmartGrader.report_service import ReportService

APP_ID = '2025393270'
APP_KEY = 'ifYSuyCcDqMTggex'

def load_exam_name(template_path):
    with open(template_path, 'r', encoding='utf-8') as f:
        return json.load(f).get("template_name", "未命名考试")


def load_student_result(file_path: str) -> StudentResult:
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    question_results = [
        QuestionResult(**q)
        for q in data["question_results"]
    ]

    return StudentResult(
        student_id=data["student_id"],
        student_name=data["student_name"],
        exam_id=data["exam_id"],
        question_results=question_results
    )


def generate_all_student_reports_sse(folder):
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    exam_dir = os.path.join(base_dir, 'resources', folder)
    results_dir = os.path.join(exam_dir, 'results_json')
    reports_dir = os.path.join(exam_dir, 'reports/students_report')
    template_path = os.path.join(exam_dir, 'template', 'exam_template.json')

    os.makedirs(reports_dir, exist_ok=True)
    model_client = LargeModelClient(APP_ID, APP_KEY)
    report_service = ReportService(model_client)

    yield f"data: 📘 正在生成学生个性化报告...\n\n"

    student_files = [f for f in os.listdir(results_dir) if f.endswith('.json')]
    student_results = []

    for file in student_files:
        try:
            result = load_student_result(os.path.join(results_dir, file))
            student_results.append(result)
        except Exception as e:
            yield f"data: ⚠️ 跳过文件 {file}：{e}\n\n"

    for student in student_results:
        yield f"data: 🧠 正在处理学生 {student.student_id}...\n\n"
        report = report_service.generate_student_report(student)
        save_path = os.path.join(reports_dir, f"{student.student_id}_report.txt")
        with open(save_path, 'w', encoding='utf-8') as f:
            f.write(report)
        yield f"data: ✅ 学生 {student.student_id} 报告保存完毕\n\n"

    yield f"data: 🎉 所有学生报告已生成完毕，共 {len(student_results)} 位，可进行【所有学生报告】下载\n\n"
    yield "event: done\ndata: complete\n\n"


def generate_class_report_sse(folder):
    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    exam_dir = os.path.join(base_dir, 'resources', folder)
    results_dir = os.path.join(exam_dir, 'results_json')
    reports_dir = os.path.join(exam_dir, 'reports')
    template_path = os.path.join(exam_dir, 'template', 'exam_template.json')

    os.makedirs(reports_dir, exist_ok=True)
    model_client = LargeModelClient(APP_ID, APP_KEY)
    report_service = ReportService(model_client)
    exam_name = load_exam_name(template_path)

    student_results = []
    for file in os.listdir(results_dir):
        if file.endswith('.json'):
            try:
                student = load_student_result(os.path.join(results_dir, file))
                student_results.append(student)
            except Exception as e:
                yield f"data: ⚠️ 跳过文件 {file}：{e}\n\n"

    yield f"data: 📊 开始生成全班总结报告...\n\n"
    class_report = report_service.generate_class_report(student_results, exam_name)
    class_path = os.path.join(reports_dir, "class_report.txt")
    with open(class_path, 'w', encoding='utf-8') as f:
        f.write(class_report)
    yield f"data: ✅ 全班总结报告生成完成，可进行【全班总结报告】下载\n\n"
    yield "event: done\ndata: complete\n\n"
