# encoding: utf-8
import base64
import uuid
import time
import requests
from auth_util import gen_sign_headers
from PIL import Image, ImageDraw
from io import BytesIO

# 请替换APP_ID、APP_KEY
APP_ID = '2025393270'
APP_KEY = 'ifYSuyCcDqMTggex'
URI = '/vivogpt/completions'
DOMAIN = 'api-ai.vivo.com.cn'
METHOD = 'POST'
PIC_FILE = 'test5.jpg'

#=============================
PIC_FILE_ANS = 'test3.jpg'
#=============================

def stream_vivogpt():
    params = {
        'requestId': str(uuid.uuid4())
    }
    print('requestId:', params['requestId'])
    picture = PIC_FILE
    with open(picture, "rb") as f:
        b_image = f.read()
    #image = base64.b64encode(b_image).decode('utf-8')

    #=======================================================
    picture1 = PIC_FILE_ANS
    with open(picture1, "rb") as f:
        ans_image = f.read()
    #image1 = base64.b64encode(ans_image).decode('utf-8')

    image = merge_images(ans_image, b_image)
    #=======================================================

    data = {
        'prompt': '你是一名经验丰富的老师，擅长批改学生作业并给出错误类型和原因。',
        'sessionId': str(uuid.uuid4()),
        'requestId': params['requestId'],
        'model': 'vivo-BlueLM-V-2.0',
        "messages": [
            {
                "role": "user",
                "content": "data:image/JPEG;base64," + image,
                "contentType": "image"
            },
            {
                "role": "user",
                "content":
                    '''
                        你是一名经验丰富的老师，擅长逐题比对学生的解答与标准答案，分析学生的错误并给出点评。  
                        在这张图片中，左边部分是【标准答案】，右边部分是【学生的解答】，它们之间用一条绿色分隔线隔开。  
                        
                        请严格按照以下步骤进行分析：  
                        1️⃣ 先阅读本体题干并理解【标准答案】，掌握题目的正确做法和答案。  
                        2️⃣ 再仔细阅读本体【学生的解答】，与【标准答案】进行比对。  
                        3️⃣ 输出本体分析结果，判断学生的答案是否正确，如果正确请输出“正确”，如果错误请按照要求输出错误类型和错误原因。
                        
                        【错误类型】（可多选）：  
                        - 计算错误（马虎）、概念错误、知识点遗漏、逻辑错误、单位错误、抄写错误（马虎）、审题不清（题意理解错误）、表达不清（书写问题）、语法错误、拼写错误、词汇错误、语言组织混乱、书写工整度差、化学式/方程式错误、图像/示意图错误、词性或句型使用错误、观察/实验步骤不完整、作图错误、其他（请说明）。
                        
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
                    ''',
                "contentType": "text"
            }
        ],
    }
    headers = gen_sign_headers(APP_ID, APP_KEY, METHOD, URI, params)
    headers['Content-Type'] = 'application/json'

    start_time = time.time()
    url = 'http://{}{}'.format(DOMAIN, URI)
    response = requests.post(url, json=data, headers=headers, params=params)

    if response.status_code == 200:
        print(response.json())
    else:
        print(response.status_code, response.text)
    end_time = time.time()
    timecost = end_time - start_time
    print("请求耗时: %.2f秒" % timecost)

#===========================================================================================
def merge_images(image1_bytes, image2_bytes, line_color=(0, 255, 0), line_width=10):
    """
    拼接两张图片，并在中间加一条高对比度分隔线。
    """
    # 1. 读取两张图片
    img1 = Image.open(BytesIO(image1_bytes))
    img2 = Image.open(BytesIO(image2_bytes))

    # 2. 调整高度一致（如果需要）
    if img1.height != img2.height:
        max_height = max(img1.height, img2.height)
        img1 = img1.resize((int(img1.width * max_height / img1.height), max_height))
        img2 = img2.resize((int(img2.width * max_height / img2.height), max_height))

    # 3. 创建新画布（加上分隔线的宽度）
    new_width = img1.width + img2.width + line_width
    new_height = max(img1.height, img2.height)
    new_image = Image.new('RGB', (new_width, new_height), (255, 255, 255))  # 白底

    # 4. 粘贴左图
    new_image.paste(img1, (0, 0))

    # 5. 画分隔线
    draw = ImageDraw.Draw(new_image)
    line_x_start = img1.width
    draw.rectangle(
        [(line_x_start, 0), (line_x_start + line_width - 1, new_height)],
        fill=line_color
    )

    # 6. 粘贴右图
    new_image.paste(img2, (img1.width + line_width, 0))

    #===================
    #new_image.show()
    # ===================

    # 7. 转成base64
    buffer = BytesIO()
    new_image.save(buffer, format='JPEG')
    merged_image_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    return merged_image_base64
#===========================================================================================

if __name__ == "__main__":
    stream_vivogpt()