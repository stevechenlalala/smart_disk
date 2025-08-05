# back_end/services/report_service.py

from typing import List
from back_end.models.SmartGrader.student_result import StudentResult
from back_end.utils.SmartGrader.large_model_client import LargeModelClient

class ReportService:
    def __init__(self, model_client: LargeModelClient):
        self.client = model_client

    def generate_student_report(self, student_result: StudentResult) -> str:
        """
        生成单个学生的个性化分析报告
        """
        prompt = self._build_student_prompt(student_result)
        report = self.client.chat(prompt)
        return report

    def generate_class_report(self, student_results: List[StudentResult], exam_name: str) -> str:
        """
        生成全班整体分析报告
        """
        prompt = self._build_class_prompt(student_results, exam_name)
        report = self.client.chat(prompt)
        return report

    def _build_student_prompt(self, student_result: StudentResult) -> str:
        """
        构建学生个性化报告 prompt
        """
        parts = []
        parts.append(f"【学生ID】{student_result.student_id}")
        parts.append(f"【考试名称】{student_result.exam_id}")
        parts.append("【批改数据】")

        for q in student_result.question_results:
            parts.append(f"题号：{q.question_id}")
            parts.append(f"题型：{q.question_type}")
            parts.append(f"解答情况：{q.answer_status}")
            parts.append(f"错误类型：{'、'.join(q.error_types) if q.error_types else '无'}")
            parts.append(f"错误原因：{q.error_reason if q.error_reason else '无'}")
            parts.append(f"错误原因总结：{q.error_summary if q.error_summary else '无'}")
            parts.append("")

        full_prompt = "\n".join(parts) + """
请你根据上述数据，生成该学生的答题分析报告。报告应包含：
- 知识点薄弱分析
- 易错题型总结
- 错误类型比例统计
- 提高建议
- 学习建议计划

请用简洁清晰的段落文字表述。
"""
        return full_prompt

    def _build_class_prompt(self, student_results: List[StudentResult], exam_name: str) -> str:
        from collections import defaultdict, Counter

        parts = []
        parts.append(f"【考试名称】{exam_name}")
        parts.append("【全班答题数据分析】")

        # 错误统计表：题号 -> [错误人数、总人数]
        question_stats = defaultdict(lambda: {'correct': 0, 'wrong': 0, 'types': Counter()})

        for student in student_results:
            for q in student.question_results:
                if q.answer_status == "正确":
                    question_stats[q.question_id]['correct'] += 1
                else:
                    question_stats[q.question_id]['wrong'] += 1
                    question_stats[q.question_id]['types'].update(q.error_types or [])

        # 输出统计
        parts.append("【题目错误分布】")
        for qid, stat in sorted(question_stats.items()):
            total = stat['correct'] + stat['wrong']
            wrong_pct = 100 * stat['wrong'] / total if total > 0 else 0
            parts.append(f"- 题号 {qid}：共{total}人，错误 {stat['wrong']} 人，错误率 {wrong_pct:.1f}%")

        parts.append("\n【错误类型统计】")
        total_err_types = Counter()
        for stat in question_stats.values():
            total_err_types.update(stat['types'])

        for etype, count in total_err_types.most_common():
            parts.append(f"- {etype}：{count} 次")

        parts.append("\n【原始学生数据】")
        for student in student_results:
            parts.append(f"学生ID：{student.student_id}")
            for q in student.question_results:
                parts.append(f"{q.question_id}：{q.answer_status}（{'、'.join(q.error_types) if q.error_types else '无'}）")
            parts.append("")

        # 加强大模型理解的明确指令
        parts.append("""
    请根据以上数据，生成本次班级考试分析报告。报告必须包含：

    1. 易错题识别（列出题号，说明错误率高的题）
    2. 常见错误类型及分布
    3. 全班答题整体趋势概述
    4. 针对本次具体考试的教学建议（不要空泛套话！结合错误分布说话）
    5. 后续备考/提升建议

    要求语言清晰、有条理，结构明确。
    """)

        return "\n".join(parts)
