# back_end/utils/data_utils.py

import json
import csv
import os
from typing import List
from models.SmartGrader.student_result import StudentResult, QuestionResult

class DataUtils:

    @staticmethod
    def save_student_json(student_result: StudentResult, output_dir: str):
        """
        将单个学生结果保存为json文件
        """
        os.makedirs(output_dir, exist_ok=True)
        file_path = os.path.join(output_dir, f"{student_result.student_id}.json")
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(DataUtils.student_result_to_dict(student_result), f, ensure_ascii=False, indent=4)
        print(f"学生{student_result.student_id}结果已保存到 {file_path}")

    @staticmethod
    def export_all_to_csv(student_results: List[StudentResult], output_path: str):
        """
        将全班学生结果导出为csv表格
        """
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            fieldnames = ['student_id', 'question_id', 'question_type', 'answer_status',
                          'error_types', 'error_reason', 'error_summary']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for student in student_results:
                for q in student.question_results:
                    writer.writerow({
                        'student_id': student.student_id,
                        'question_id': q.question_id,
                        'question_type': q.question_type,
                        'answer_status': q.answer_status,
                        'error_types': "、".join(q.error_types),
                        'error_reason': q.error_reason,
                        'error_summary': q.error_summary
                    })

        print(f"全班批改结果已导出到 {output_path}")

    @staticmethod
    def student_result_to_dict(student_result: StudentResult):
        """
        将StudentResult对象转为dict，方便存json
        """
        return {
            "student_id": student_result.student_id,
            "student_name": student_result.student_name,
            "exam_id": student_result.exam_id,
            "question_results": [
                {
                    "question_id": q.question_id,
                    "question_type": q.question_type,
                    "answer_status": q.answer_status,
                    "error_types": q.error_types,
                    "error_reason": q.error_reason,
                    "error_summary": q.error_summary,
                    "raw_response": q.raw_response
                } for q in student_result.question_results
            ]
        }
