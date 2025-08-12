# back_end/services/multimodal_service.py

import re
from typing import List, Tuple
from back_end.models.SmartGrader.student_result import QuestionResult, StudentResult
from back_end.models.SmartGrader.exam_template import ExamTemplate
from back_end.utils.SmartGrader.multimodal_client import BlueMindMultimodalClient

class MultimodalService:
    def __init__(self, multimodal_client: BlueMindMultimodalClient, exam_template: ExamTemplate):
        self.client = multimodal_client
        self.template = exam_template

    def process_student(self, student_id: str, merged_images: List[Tuple[str, str]]) -> StudentResult:
        """
        处理某位学生的所有拼接题图
        :param student_id: 学生ID
        :param merged_images: List of (question_id, merged_image_base64)
        :return: StudentResult
        """
        question_results = []
        for question_id, merged_base64 in merged_images:
            prompt = self.get_prompt()  # 你的大prompt，统一维护
            response = self.client.analyze(merged_base64, prompt)
            if response:
                model_text = response.get('data', {}).get('content', '')
                parsed_result = self.parse_result(question_id, model_text)
                parsed_result.raw_response = model_text  # 保存原始模型输出
                question_results.append(parsed_result)

        return StudentResult(
            student_id=student_id,
            student_name="",  # 暂时留空，未来可以整合学生名册
            exam_id=self.template.template_id,
            question_results=question_results
        )

    def parse_result(self, question_id: str, model_text: str) -> QuestionResult:
        """
        将模型返回的纯文本解析成结构化结果
        """
        # 简单用正则提取
        question_type = self.extract_field(model_text, "题目类型")
        answer_status = self.extract_field(model_text, "解答情况")
        error_types_raw = self.extract_field(model_text, "错误类型")
        error_types = [et.strip() for et in error_types_raw.split("、") if et.strip()] if error_types_raw else []
        error_reason = self.extract_field(model_text, "错误原因")
        error_summary = self.extract_field(model_text, "错误原因总结")

        return QuestionResult(
            question_id=question_id,
            question_type=question_type,
            answer_status=answer_status,
            error_types=error_types,
            error_reason=error_reason,
            error_summary=error_summary,
            raw_response=""
        )

    def extract_field(self, text: str, field_name: str) -> str:
        """
        简单正则提取指定字段
        """
        pattern = rf"{field_name}：(.+)"
        match = re.search(pattern, text)
        return match.group(1).strip() if match else ""

    def get_prompt(self) -> str:
        """
        返回统一的系统Prompt（可维护版）
        """
        return '''
你是一名经验丰富的老师，擅长逐题比对学生的解答与标准答案，分析学生的错误并给出点评。
在这张图片中，左边部分是【标准答案】，右边部分是【学生的解答】，它们之间用一条绿色分隔线隔开。

请严格按照以下步骤进行分析：
1️⃣ 先阅读本体题干并理解【标准答案】，掌握题目的正确做法和答案。
2️⃣ 再仔细阅读本体【学生的解答】，与【标准答案】进行比对。
3️⃣ 输出本体分析结果，判断学生的答案是否正确，如果正确请输出“正确”，如果错误请按照要求输出错误类型和错误原因。

【错误类型】（选一或多选）：
计算错误（马虎）、概念错误、知识点遗漏、逻辑错误、单位错误、抄写错误（马虎）、审题不清（题意理解错误）、表达不清（书写问题）、语法错误、拼写错误、词汇错误、语言组织混乱、书写工整度差、化学式/方程式错误、图像/示意图错误、词性或句型使用错误、观察/实验步骤不完整、作图错误、其他（请说明）。

【错误原因】：
请简要描述学生在解题步骤中的具体错误位置，例如在哪一步写错了数字、公式或单词，并说明为什么出错（例如概念掌握不牢固、计算步骤疏忽、审题不仔细、抄错题干、表达不规范等）。

【错误原因总结】：
请推测导致学生错误的主要原因（例如粗心马虎、知识掌握不牢固、审题能力不足等）。

【输出格式示例】：
【题号】
- 题目类型：选择题/填空题/解答题
- 解答情况：正确/错误
- 错误类型：…
- 错误原因：…
- 错误原因总结：…

请严格按照上述格式逐题输出分析结果，并保持条理清晰、简洁明了，输出文本为普通文本即可，不要markdown格式。
'''

