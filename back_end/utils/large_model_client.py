# back_end/utils/large_model_client.py

import uuid
import time
import requests
from utils.auth_util import gen_sign_headers

class LargeModelClient:
    def __init__(self, app_id, app_key, domain="api-ai.vivo.com.cn", uri="/vivogpt/completions"):
        self.app_id = app_id
        self.app_key = app_key
        self.domain = domain
        self.uri = uri
        self.url = f"https://{self.domain}{self.uri}"

    def chat(self, prompt: str, temperature: float = 0.7) -> str:
        """
        同步请求大语言模型，返回自然语言文本
        """
        request_id = str(uuid.uuid4())
        session_id = str(uuid.uuid4())
        params = {"requestId": request_id}

        data = {
            'prompt': prompt,
            'model': 'vivo-BlueLM-TB-Pro',
            'sessionId': session_id,
            'extra': {
                'temperature': temperature
            }
        }

        headers = gen_sign_headers(self.app_id, self.app_key, "POST", self.uri, params)
        headers['Content-Type'] = 'application/json'

        try:
            start_time = time.time()
            response = requests.post(self.url, json=data, headers=headers, params=params)
            response.raise_for_status()
            res_obj = response.json()
            end_time = time.time()
            print(f"请求耗时: {end_time - start_time:.2f}秒")

            if res_obj['code'] == 0 and res_obj.get('data'):
                return res_obj['data']['content']
            else:
                return ""
        except requests.exceptions.RequestException as e:
            print(f"大模型请求异常: {e}")
            return ""
