// src/api/index.js

const API_BASE_URL = '/api';

async function request(url, options = {}) {
  const response = await fetch(`${API_BASE_URL}${url}`, {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.message || '请求失败');
  }

  return response.json();
}

// 获取扫码登录二维码
export const getDeviceCode = () => request('/get_device_code');

// 检查扫码登录授权状态
export const checkAuthStatus = () => request('/check_auth');

// 获取网盘文件列表
export const fetchFileList = () => request('/files');

// 上传文件到网盘
export const uploadFile = (fileData) => request('/upload', {
  method: 'POST',
  body: fileData,
  headers: {},
});

// 获取聊天响应
export const sendChatMessage = (payload) => request('/process_command', {
  method: 'POST',
  body: JSON.stringify(payload),
});

// 上传图片接口（chat.vue 用）
export const uploadImage = (file) => {
  const formData = new FormData();
  formData.append('image', file);
  return fetch('/api/upload_image', {
    method: 'POST',
    body: formData
  }).then(res => res.json());
};

// 提交用户反馈
export const submitFeedback = (data) => request('/feedback', {
  method: 'POST',
  body: JSON.stringify(data),
});


// 导出成绩报告
export const exportReport = (params) => request('/export_report', {
  method: 'POST',
  body: JSON.stringify(params),
});
