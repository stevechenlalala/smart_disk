# back_end/services/preprocessing_service.py

import os
from typing import List, Tuple
from PIL import Image, ImageDraw
from io import BytesIO
import base64

from back_end.models.SmartGrader.exam_template import ExamTemplate, QuestionRegion


class PreprocessingService:
    def __init__(self, template: ExamTemplate, teacher_images_dir: str, student_images_dir: str):
        """
        :param template: 教师划定好的模板对象
        :param teacher_images_dir: 教师标准答案扫描图片目录
        :param student_images_dir: 学生试卷扫描图片目录
        """
        self.template = template
        self.teacher_images_dir = teacher_images_dir
        self.student_images_dir = student_images_dir

    def process_student(self, student_id: str) -> List[Tuple[str, str]]:
        """
        处理某位学生的所有题目，返回拼接图像（base64编码）

        :param student_id: 学生唯一ID（其扫描图像文件名约定格式为 student_id_第几页.jpg）
        :return: List[(题号, 拼接后图像base64编码)]
        """
        result = []
        for question in self.template.question_regions:
            merged_base64 = self._process_single_question(student_id, question)
            result.append((question.question_id, merged_base64))
        return result

    def _process_single_question(self, student_id: str, question: QuestionRegion) -> str:
        """
        处理单个题目的裁剪拼接
        """
        # 加载教师标准答案对应页码图像
        teacher_image_path = os.path.join(self.teacher_images_dir, f"{question.page_index}.jpg")
        teacher_image = Image.open(teacher_image_path)
        teacher_crop = teacher_image.crop(
            (question.x, question.y, question.x + question.width, question.y + question.height)
        )

        # 加载学生试卷对应页码图像
        student_image_path = os.path.join(self.student_images_dir, f"{student_id}_{question.page_index}.jpg")
        student_image = Image.open(student_image_path)
        student_crop = student_image.crop(
            (question.x, question.y, question.x + question.width, question.y + question.height)
        )

        # 拼接左右对比图像
        merged_image = self._merge_images(teacher_crop, student_crop)

        # 转base64返回
        buffer = BytesIO()
        merged_image.save(buffer, format='JPEG')
        merged_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
        return merged_base64

    def _merge_images(self, img1: Image.Image, img2: Image.Image, line_color=(0, 255, 0), line_width=10) -> Image.Image:
        """
        拼接两张裁剪图像，中间添加绿色分隔线
        """
        if img1.height != img2.height:
            max_height = max(img1.height, img2.height)
            img1 = img1.resize((int(img1.width * max_height / img1.height), max_height))
            img2 = img2.resize((int(img2.width * max_height / img2.height), max_height))

        new_width = img1.width + img2.width + line_width
        new_height = max(img1.height, img2.height)
        new_image = Image.new('RGB', (new_width, new_height), (255, 255, 255))

        new_image.paste(img1, (0, 0))

        draw = ImageDraw.Draw(new_image)
        line_x_start = img1.width
        draw.rectangle([(line_x_start, 0), (line_x_start + line_width - 1, new_height)], fill=line_color)

        new_image.paste(img2, (img1.width + line_width, 0))

        return new_image
