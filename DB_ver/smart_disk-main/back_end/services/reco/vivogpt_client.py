# back_end/services/reco/vivogpt_client.py
import os, uuid, time, requests
from back_end.services.reco.auth_util import gen_sign_headers

APP_ID  = '2025393270'
APP_KEY = 'ifYSuyCcDqMTggex'
DOMAIN  = 'api-ai.vivo.com.cn'
URI     = '/vivogpt/completions'
METHOD  = 'POST'
MODEL   = 'vivo-BlueLM-TB-Pro'   # 70B 版按你文档选择

def ask_vivo(prompt: str, temperature=0.3, timeout=8):
    params  = {'requestId': str(uuid.uuid4())}
    headers = gen_sign_headers(APP_ID, APP_KEY, METHOD, URI, params)
    headers['Content-Type'] = 'application/json'
    data = {
        'prompt': prompt,
        'model': MODEL,
        'sessionId': str(uuid.uuid4()),
        'extra': {'temperature': temperature}
    }
    url = f'https://{DOMAIN}{URI}'
    r = requests.post(url, json=data, headers=headers, params=params, timeout=timeout)
    r.raise_for_status()
    obj = r.json()
    if obj.get('code') != 0:
        raise RuntimeError(f'Vivo error: {obj}')
    return obj['data']['content']
