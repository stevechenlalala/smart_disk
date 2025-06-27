# back_end/utils/multimodal_client.py

import uuid
import requests
import time
from utils.auth_util import gen_sign_headers

class BlueMindMultimodalClient:
    def __init__(self, app_id, app_key, domain="api-ai.vivo.com.cn", uri="/vivogpt/completions"):
        self.app_id = app_id
        self.app_key = app_key
        self.domain = domain
        self.uri = uri
        self.url = f"http://{self.domain}{self.uri}"

    def analyze(self, merged_image_base64, prompt):
        """
        多模态批改主函数
        :param merged_image_base64: 拼接后图像的base64编码
        :param prompt: 批改任务的指令
        :return: 大模型返回结果
        """
        request_id = str(uuid.uuid4())
        session_id = str(uuid.uuid4())
        params = {'requestId': request_id}

        data = {
            'prompt': '你是一名经验丰富的老师，擅长批改学生作业并给出错误类型和原因。',
            'sessionId': session_id,
            'requestId': request_id,
            'model': 'vivo-BlueLM-V-2.0',
            "messages": [
                {
                    "role": "user",
                    "content": "data:image/JPEG;base64," + merged_image_base64,
                    "contentType": "image"
                },
                {
                    "role": "user",
                    "content": prompt,
                    "contentType": "text"
                }
            ]
        }

        headers = gen_sign_headers(self.app_id, self.app_key, "POST", self.uri, params)
        headers['Content-Type'] = 'application/json'

        try:
            start_time = time.time()
            response = requests.post(self.url, json=data, headers=headers, params=params)
            response.raise_for_status()
            end_time = time.time()
            print(f"请求耗时: {end_time - start_time:.2f}秒")
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"多模态请求异常: {e}")
            return None
