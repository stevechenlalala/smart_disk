import os
import json
from back_end.models.SmartGrader.exam_template import ExamTemplate
from back_end.utils.SmartGrader.multimodal_client import BlueMindMultimodalClient
from back_end.utils.SmartGrader.large_model_client import LargeModelClient

from .preprocessing_service import PreprocessingService
from .multimodal_service import MultimodalService
from .report_service import ReportService


def get_paths_by_paper_id(paper_id: str) -> dict:
    base = os.path.join("./resources", paper_id)
    return {
        "template_path": os.path.join(base, "template", "exam_template.json"),
        "teacher_img_dir": os.path.join(base, "teacher_images"),
        "student_img_dir": os.path.join(base, "student_images"),
    }


def load_template(template_path: str) -> ExamTemplate:
    with open(template_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return ExamTemplate.parse_obj(data)


def run_full_analysis(student_id: str, paper_id: str) -> dict:
    paths = get_paths_by_paper_id(paper_id)

    # 1. 加载模板
    template = load_template(paths["template_path"])

    # 2. 图像裁剪拼接
    preprocessor = PreprocessingService(template, paths["teacher_img_dir"], paths["student_img_dir"])
    merged_images = preprocessor.process_student(student_id)

    # 3. 多模态分析
    multimodal_client = BlueMindMultimodalClient()
    mm_service = MultimodalService(multimodal_client, template)
    student_result = mm_service.process_student(student_id, merged_images)

    # 4. 报告生成
    report_client = LargeModelClient()
    report_service = ReportService(report_client)
    student_report = report_service.generate_student_report(student_result)

    # 5. 返回结果
    return {
        "student_id": student_result.student_id,
        "exam_id": student_result.exam_id,
        "questions": [q.dict() for q in student_result.question_results],
        "report": student_report
    }
