# back_end/models/student_result.py

from dataclasses import dataclass
from typing import List

@dataclass
class QuestionResult:
    question_id: str
    question_type: str
    answer_status: str       # 正确/错误
    error_types: List[str]   # 错误类型（可能多选）
    error_reason: str        # 错误原因
    error_summary: str       # 错误原因总结
    raw_response: str        # 大模型原始返回内容（方便后续debug）

@dataclass
class StudentResult:
    student_id: str
    student_name: str
    exam_id: str
    question_results: List[QuestionResult]
