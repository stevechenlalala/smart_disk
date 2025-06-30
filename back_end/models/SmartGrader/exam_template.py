# back_end/models/exam_template.py

from dataclasses import dataclass
from typing import List, Dict

@dataclass
class QuestionRegion:
    question_id: str         # 题号
    question_type: str       # 题型 (选择题/填空题/解答题等)
    page_index: int          # 第几页（多页试卷情况）
    x: int                   # 区域左上角X坐标
    y: int                   # 区域左上角Y坐标
    width: int               # 区域宽度
    height: int              # 区域高度

@dataclass
class ExamTemplate:
    template_id: str
    template_name: str
    create_time: str         # 模板创建时间
    question_regions: List[QuestionRegion]
