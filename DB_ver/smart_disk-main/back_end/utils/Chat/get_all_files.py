import csv
import os
import time
from datetime import datetime
import requests
from urllib.parse import quote

###########################
# 递归获取百度网盘文件树
###########################
def get_all_files(access_token, dir_path='/'):
    """递归获取目录下所有文件"""
    results = []
    url = "https://pan.baidu.com/rest/2.0/xpan/multimedia?method=listall"
    params = {
        'access_token': access_token,
        'path': dir_path,
        'recursion': 1,  # 递归获取
        'start': 0,
        'limit': 1000
    }
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        if data.get('errno') == 0:
            for item in data.get('list', []):
                if item.get('isdir') == 0:  # 只处理文件
                    results.append({
                        'path': item.get('path'),
                        'name': item.get('server_filename'),
                        'size': item.get('size'),
                        'mtime': datetime.fromtimestamp(item.get('server_mtime')).strftime('%Y-%m-%d %H:%M:%S')
                    })
        return results
    except Exception as e:
        print(f"获取文件列表失败: {str(e)}")
        return []