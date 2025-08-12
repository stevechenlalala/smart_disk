# 通用配置，包括各个开发平台的账号信息等
CONFIG = {
    'mail': [
        {
            'sender_email': '939338102@qq.com',
            'sender_password': 'wikgjqrslqlzbfac',
            'receiver_email': '1985785172@qq.com',
            'student_name': '王小明'
        },
        {
            'sender_email': '939338102@qq.com',
            'sender_password': 'wikgjqrslqlzbfac',
            'receiver_email': '1985785172@qq.com',
            'student_name': '张三'
        },
        {
            'sender_email': '939338102@qq.com',
            'sender_password': 'wikgjqrslqlzbfac',
            'receiver_email': '1985785172@qq.com',
            'student_name': '李四'
        },
        {
            'sender_email': '939338102@qq.com',
            'sender_password': 'wikgjqrslqlzbfac',
            'receiver_email': '1985785172@qq.com',
            'student_name': '王五'
        },
        {
            'sender_email': '939338102@qq.com',
            'sender_password': 'wikgjqrslqlzbfac',
            'receiver_email': '1985785172@qq.com',
            'student_name': '赵小红'
        }
    ],

    'baidu_token': '123.1ef9d987a20884d996863c7c36993e7a.YmdzsWQ9btlG4Fg9gPDKG6JI5Hwz6o8sG8roiHL.3Mad7w',
    'client_id' : 'WqM4WMYOV8A1WwhIHM0tDyY0Hz22tsZv',
    'client_secret' : 'fPNA3KDpqHVUeEfOxLjOqbgz2mHeg1Rm',

    'blue_lm':{
        'APP_ID' : '2025393270',  # 替换为实际APP_ID
        'APP_KEY' : 'ifYSuyCcDqMTggex',  # 替换为实际APP_KEY
        'BLUE_70B_URL' : 'https://api-ai.vivo.com.cn/vivogpt/completions',
        'MULTIMODAL_URL' : 'https://api-ai.vivo.com.cn/vivogpt/completions',
        'MAX_RETRY' : 3,  # 模型调用重试次数
        'DELAY_BETWEEN_REQUESTS' : 1.0  # 请求之间的延迟（秒）
    }
}

#文件索引摘要功能配置
CSV_HEADERS = ['文件名', '文件类型', '摘要', '修改时间', '文件路径', '下载链接']
CSV_PATH = 'file_summary/Netdisk_file_summary.csv'
