# back_end/main.py

from back_end.utils.SmartGrader.multimodal_client import BlueMindMultimodalClient
from back_end.utils.SmartGrader.image_utils import merge_images

# 建议把这些API配置项后期挪入config.py统一管理
APP_ID = '2025393270'
APP_KEY = 'ifYSuyCcDqMTggex'

# 定义标准答案和学生答题图片路径
ANS_IMAGE_PATH = '../resources/test_images/test1.jpg'
STUDENT_IMAGE_PATH = '../resources/test_images/test3.jpg'

# 读取两张图片并合并
def get_merged_base64(ans_path, stu_path):
    with open(ans_path, 'rb') as f:
        ans_image = f.read()
    with open(stu_path, 'rb') as f:
        student_image = f.read()
    return merge_images(ans_image, student_image)

# 你的标准大模型prompt（其实就是你原来写的，非常好）
PROMPT = '''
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

if __name__ == "__main__":
    # 拼接图片
    merged_base64 = get_merged_base64(ANS_IMAGE_PATH, STUDENT_IMAGE_PATH)


    # 初始化多模态客户端
    multimodal_client = BlueMindMultimodalClient(APP_ID, APP_KEY)

    # 调用大模型
    result = multimodal_client.analyze(merged_base64, PROMPT)

    if result:
        print(result)
