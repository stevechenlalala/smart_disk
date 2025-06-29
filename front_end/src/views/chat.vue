<template>
  <div class="page-wrapper">
    <Sidebar />
    <div class="main-content">
      <div class="chat-container">
        <div class="chat-history" ref="chatHistory"></div>
        <!-- 添加文件状态提示区 -->
        <div class="file-status" v-if="currentAttachment">
          <div class="file-info">
            <span class="file-icon">📎</span>
            <span class="file-name">{{ currentAttachment.name }}</span>
            <span class="file-size">({{ formatFileSize(currentAttachment.size) }})</span>
          </div>
          <button class="remove-btn" @click="removeAttachment">×</button>
        </div>
        <div class="input-area">
          <div class="input-group">
            <input
              type="file"
              ref="imageInput"
              @change="handleFileUpload"
              style="display: none" />
            <textarea
              v-model="userInputText"
              ref="userInput"
              placeholder="输入指令或上传文件..."
              @keypress.enter.prevent="sendMessage"
            ></textarea>
            <div class="button-container">
              <button @click="triggerFileUpload" class="upload-btn">
                <span>📁</span>
              </button>
              <button
                id="sendButton"
                @click="sendMessage"
                @mousedown="createRipple"
              >发送</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue';
import Sidebar from '@/components/Sidebar.vue'
import { sendChatMessage, uploadImage } from '@/api/index.js';

const chatHistory = ref(null);
const userInputText = ref('')
const userInput = ref(null);
const currentAttachment = ref(null); // 存储当前附件


const createRipple = (event) => {
  const button = event.currentTarget;
  const circle = document.createElement("span");
  const diameter = Math.max(button.clientWidth, button.clientHeight);
  const radius = diameter / 2;

  circle.style.width = circle.style.height = `${diameter}px`;
  circle.style.left = `${event.clientX - button.offsetLeft - radius}px`;
  circle.style.top = `${event.clientY - button.offsetTop - radius}px`;
  circle.classList.add("ripple");

  const ripple = button.getElementsByClassName("ripple")[0];
  if (ripple) ripple.remove();

  button.appendChild(circle);
};

// 改进链接处理函数
const createLinkElement = (url) => {
  const a = document.createElement('a');

  // 清理 URL：删除多余引号和解码 HTML 实体
  let cleanedUrl = url
    .replace(/["']/g, '')  // 删除多余引号
    .replace(/&amp;/g, '&')  // 解码 &amp;
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>');

  // 尝试解码 URI 组件
  try {
    cleanedUrl = decodeURIComponent(cleanedUrl);
  } catch {
    // 解码失败时保持原样
  }

  a.href = cleanedUrl;
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  a.textContent = '点击进行文件下载'; // 统一显示为"下载"
  a.style.color = '#2575fc';
  a.style.textDecoration = 'underline';

  // 添加下载属性强制触发下载
  if (cleanedUrl.match(/\.(docx|doc|pdf|xlsx|txt|jpg|png|jpeg)$/i)) {
    const fileName = cleanedUrl.split('/').pop().split('?')[0];
    a.download = fileName || 'file';
  }

  return a;
};

// 改进链接识别正则表达式
const urlPattern = /(https?:\/\/[^\s"<]+)(?![^<]*>)/gi;

const appendMessage = (content, isUser, isHtml = false) => {
  const div = document.createElement('div');
  div.className = `message ${isUser ? 'user-message' : 'bot-message'}`;

  // 处理复合消息（文本+附件）
  if (isUser && typeof content === 'object' && content.attachment !== undefined) {
    // 附件部分
    if (content.attachment) {
      const fileInfo = document.createElement('div');
      fileInfo.className = 'file-info';
      fileInfo.innerHTML = `
        <span class="file-icon">📄</span>
        <span class="file-name">${content.attachment.filename}</span>
      `;
      div.appendChild(fileInfo);
    }

    // 文本部分
    if (content.text) {
      const textDiv = document.createElement('div');
      textDiv.className = 'text-content';
      textDiv.textContent = content.text;
      div.appendChild(textDiv);
    }
  }
  // 2. 处理纯附件消息（无文本）- 确保不处理复合消息
  else if (typeof content === 'object' && content.filename && content.text === undefined) {
    const fileInfo = document.createElement('div');
    fileInfo.className = 'file-info';
    fileInfo.innerHTML = `
      <span class="file-icon">📄</span>
      <span class="file-name">${content.filename}</span>
    `;
    div.appendChild(fileInfo);
  }
  // 处理纯文本消息
  else if (typeof content === 'string') {
    const processText = (text) => {
      const tempDiv = document.createElement('div');
      tempDiv.textContent = text;

      const walker = document.createTreeWalker(tempDiv, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const node = walker.currentNode;
        const parent = node.parentNode;
        if (parent.nodeName === 'A') continue;

        // 使用改进的正则表达式匹配URL
        const newHtml = node.nodeValue.replace(
          urlPattern,
          (match) => createLinkElement(match).outerHTML
        );
        if (newHtml !== node.nodeValue) {
          const span = document.createElement('span');
          span.innerHTML = newHtml;
          parent.replaceChild(span, node);
        }
      }

      const lines = tempDiv.innerHTML.split('\n');
      lines.forEach(line => {
        if (line.trim() === '') return;
        const p = document.createElement('p');
        p.style.margin = '0.5rem 0';
        p.innerHTML = line;
        div.appendChild(p);
      });
    };

    if (isHtml) {
      // 直接插入HTML内容，不进行额外处理
      div.innerHTML = content;
    } else {
      // 创建临时容器处理文本
      const tempContainer = document.createElement('div');
      tempContainer.textContent = content;

      // 处理文本中的URL
      const walker = document.createTreeWalker(tempContainer, NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const node = walker.currentNode;
        const parent = node.parentNode;
        if (parent.nodeName === 'A') continue;

        const newHtml = node.nodeValue.replace(
          urlPattern,
          (match) => createLinkElement(match).outerHTML
        );

        if (newHtml !== node.nodeValue) {
          const span = document.createElement('span');
          span.innerHTML = newHtml;
          parent.replaceChild(span, node);
        }
      }

      // 将处理后的内容直接添加到消息div
      while (tempContainer.firstChild) {
        div.appendChild(tempContainer.firstChild);
      }
    }
  }
  // 处理纯附件消息
  else if (typeof content === 'object' && content.filename) {
    const fileInfo = document.createElement('div');
    fileInfo.className = 'file-info';

    const fileIcon = document.createElement('span');
    fileIcon.className = 'file-icon';
    fileIcon.textContent = '📄'; // 统一使用📄图标

    const fileName = document.createElement('span');
    fileName.className = 'file-name';
    fileName.textContent = content.filename;

    fileInfo.appendChild(fileIcon);
    fileInfo.appendChild(fileName);
    div.appendChild(fileInfo);
  }

  chatHistory.value.appendChild(div);
  chatHistory.value.scrollTop = chatHistory.value.scrollHeight;
  return div;
};

const sendMessage = async () => {
  const command = userInputText.value.trim();
  // 如果没有指令也没有附件，不发送
  if (!command && !currentAttachment.value) return;

  // 创建复合消息内容
  const messageContent = {
    text: command,
    attachment: currentAttachment.value ? {
      filename: currentAttachment.value.name,
      content: currentAttachment.value.base64.split(',')[1] // 去掉base64前缀
    } : null
  };

  // 显示复合消息（文本和附件一起显示）
  appendMessage(messageContent, true);

  // 清空输入
  userInputText.value = '';

  // 显示加载状态
  const loadingMsg = appendMessage('系统正在响应中...', false);

  try {
    // 准备请求数据
    const payload = {
      command: command
    };

    // 如果有附件，添加到请求
    if (currentAttachment.value) {
      payload.attachment = {
        filename: currentAttachment.value.name,
        content: currentAttachment.value.base64.split(',')[1] // 去掉base64前缀
      };
    }

    const res = await fetch('/process_command', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });

    const data = await res.json();
    chatHistory.value.removeChild(loadingMsg);

    // 改进响应处理：确保链接正确处理
    if (data.is_html) {
      // 直接插入HTML内容
      appendMessage(data.response, false, true);
    } else {
      const responseText = typeof data.response === 'string'
        ? data.response
        : JSON.stringify(data.response, null, 2);

      // 直接作为纯文本处理，appendMessage内部会处理链接
      appendMessage(responseText, false, false);
    }
  } catch (err) {
    chatHistory.value.removeChild(loadingMsg);
    appendMessage(`请求失败：${err.message || err}`, false);
  } finally {
    // 清空当前附件
    currentAttachment.value = null;
  }
};
// 触发文件上传
const triggerFileUpload = () => {
  imageInput.value.accept = '*';  // 允许所有文件类型
  imageInput.value.click();
};
// 新增：格式化文件大小显示
const formatFileSize = (bytes) => {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2) + ' ' + sizes[i]);
};
// 新增：移除附件功能
const removeAttachment = () => {
  currentAttachment.value = null;
};
// 处理文件上传
const handleFileUpload = async (event) => {
  const file = event.target.files[0];
  if (!file) return;

  // 重置input，允许重复选择同一文件
  event.target.value = null;

  const reader = new FileReader();
  reader.onload = () => {
    currentAttachment.value = {
      name: file.name,
      type: file.type,
      size: file.size,
      base64: reader.result
    };
    //appendMessage(`文件 "${file.name}" 已上传，请输入指令或直接发送以获取文件摘要。`, true);
  };
  reader.readAsDataURL(file);
};

onMounted(() => {
  nextTick(() => {
    // 添加Enter键监听
    document.querySelector('textarea').addEventListener('keypress', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
      }
    });

    setTimeout(() => {
      appendMessage('你好！我是灵阅智评，可以帮助你管理网盘文件、批改试卷、生成报告等。你可以输入"帮助"来查看可用指令哦。', false);
    }, 500);
  });
});

const imageInput = ref(null);

const triggerImageUpload = () => {
  imageInput.value.click();
};

const handleImageUpload = async (event) => {
  const file = event.target.files[0];
  if (!file) return;

  try {
    const result = await uploadImage(file);
    appendMessage(`图片上传成功，访问链接：${result.url}`, false);
  } catch (err) {
    appendMessage(`图片上传失败：${err.message}`, false);
  }

  const reader = new FileReader();
  reader.onload = () => {
    appendMessage(`<img src="${reader.result}" style="max-width: 300px; border-radius: 8px;" />`, true, true);
  };
  reader.readAsDataURL(file);
};

</script>

<style scoped>
/* 新增布局样式 */
.page-wrapper {
  display: flex;
  height: 100vh;
  background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
}

.main-content {
  flex: 1;
  padding: 20px;
  display: flex;
  justify-content: center;
  align-items: center;
  margin: 20px; /* 统一四周边距 */
  height: calc(100vh - 80px);
  box-sizing: border-box;
}

.chat-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  width: 100%;
  max-width: 100%;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(10px);
  border-radius: 20px;
  padding: 25px;
  box-shadow: 0 15px 35px rgba(0, 0, 0, 0.2);
  position: relative;
}

.chat-history {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  margin-bottom: 20px;
  word-break: break-word;
  background: rgba(242, 246, 249, 0.6);
  border-radius: 15px;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
}

.message {
  max-width: 85%;
  padding: 15px 20px;
  border-radius: 18px;
  margin: 12px 0;
  line-height: 1.5;
  position: relative;
  box-shadow: 0 4px 8px rgba(0, 0, 0, 0.05);
  transition: transform 0.3s ease, box-shadow 0.3s ease;
  animation: fadeIn 0.3s ease forwards;
}

.message:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 12px rgba(0, 0, 0, 0.1);
}

.user-message {
  background: linear-gradient(135deg, rgba(106, 158, 255, 0.9) 0%, rgba(37, 117, 252, 0.8) 100%);
  align-self: flex-end;
  color: white;
  border-bottom-right-radius: 5px;
}

.bot-message {
  background: linear-gradient(135deg, rgba(245, 245, 245, 0.95) 0%, rgba(230, 230, 250, 0.92) 100%);
  align-self: flex-start;
  color: #333;
  border-bottom-left-radius: 5px;
}

.input-group {
  position: relative;
  margin-top: 10px;
  margin-bottom: 10px;
  display: block; /* 覆盖全局样式 */
}

/* 优化多行输入 */
textarea {
  width: 100%;
  min-height: 80px;
  padding: 15px 140px 15px 20px; /* 右侧空间增加 */
  border: none;
  border-radius: 15px;
  font-size: 16px;
  background: rgba(255, 255, 255, 0.95);
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
  resize: vertical;
  transition: all 0.3s ease;
  line-height: 1.5;
  box-sizing: border-box;
}

textarea:focus {
  outline: none;
  box-shadow: 0 4px 20px rgba(37, 117, 252, 0.25);
}

/* 按钮容器 */
.button-container {
  position: absolute;
  bottom: 10px;
  right: 10px;
  display: flex;
  gap: 10px;
  align-items: center; /* 确保按钮高度一致 */
}

/* 图片上传按钮 */
.upload-btn {
  padding: 10px 15px;
  background: rgba(245, 245, 245, 0.95);
  color: #555;
  border: 1px solid #ddd;
  border-radius: 50px;
  cursor: pointer;
  transition: all 0.3s;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  height: 41px; /* 与发送按钮高度一致 */
  min-width: 41px; /* 防止变形 */
}

.upload-btn:hover {
  background: rgba(230, 230, 250, 0.92);
  transform: translateY(-2px);
}

/* 发送按钮 - 覆盖全局样式 */
#sendButton {
  padding: 10px 24px;
  background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
  color: white;
  border: none;
  border-radius: 50px;
  cursor: pointer;
  font-weight: 500;
  transition: all 0.3s ease;
  box-shadow: 0 4px 15px rgba(33, 150, 243, 0.3);
  height: 41px; /* 与附件按钮高度一致 */
  position: static; /* 覆盖全局绝对定位 */
  min-width: 80px; /* 防止文字竖排 */
  display: flex; /* 确保内容水平排列 */
  align-items: center;
  justify-content: center;
}

#sendButton:hover {
  background: linear-gradient(135deg, #5a0db9 0%, #1c68e8 100%);
  box-shadow: 0 6px 20px rgba(33, 150, 243, 0.4);
  transform: translateY(-2px);
}

/* 动画效果 */
@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes ripple {
  to { transform: scale(4); opacity: 0; }
}

/* 响应式调整 */
@media (max-width: 768px) {
  .main-content {
    margin: 10px;
    padding: 10px;
    height: calc(100vh - 20px);
  }

  .chat-container {
    padding: 15px;
  }

  textarea {
    padding-right: 120px; /* 减少右侧空间以适应小屏幕 */
  }

  .button-container {
    gap: 5px;
  }

  #sendButton {
    min-width: 70px; /* 小屏幕调整 */
    padding: 10px 15px;
  }
}

/* Markdown元素样式 */
.bot-message h1, .bot-message h2, .bot-message h3 {
  margin: 0.5em 0;
  font-weight: bold;
}

.bot-message h1 {
  font-size: 1.5em;
  border-bottom: 1px solid #eee;
  padding-bottom: 0.3em;
}

.bot-message h2 {
  font-size: 1.4em;
  border-bottom: 1px solid #f0f0f0;
  padding-bottom: 0.2em;
}

.bot-message h3 {
  font-size: 1.3em;
}

.bot-message ul, .bot-message ol {
  margin: 0.5em 0;
  padding-left: 2em;
}

.bot-message li {
  margin-bottom: 0.5em;
}

.bot-message blockquote {
  margin: 0.5em 0;
  padding: 0.5em 1em;
  background-color: #f9f9f9;
  border-left: 4px solid #ddd;
  color: #555;
}

.bot-message code {
  background-color: #f5f5f5;
  padding: 0.2em 0.4em;
  border-radius: 3px;
  font-family: monospace;
}

.bot-message pre {
  background-color: #f5f5f5;
  padding: 0.5em;
  border-radius: 4px;
  overflow: auto;
}

.bot-message pre code {
  background: none;
}

.bot-message strong {
  font-weight: bold;
}

.bot-message em {
  font-style: italic;
}

.bot-message hr {
  border: 0;
  height: 1px;
  background: linear-gradient(to right, rgba(0,0,0,0.1), rgba(0,0,0,0.2), rgba(0,0,0,0.1));
  margin: 1em 0;
}
/* 新增文件状态提示区样式 */
.file-status {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: rgba(37, 117, 252, 0.1);
  border-radius: 10px;
  padding: 10px 15px;
  margin-bottom: 15px;
  animation: fadeIn 0.3s ease;
}

.file-info {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.file-icon {
  font-size: 16px;
}

.file-name {
  font-weight: 500;
  max-width: 250px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-size {
  color: #666;
  font-size: 12px;
}

.remove-btn {
  background: rgba(255, 255, 255, 0.7);
  border: none;
  border-radius: 50%;
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 16px;
  transition: all 0.2s;
}

.remove-btn:hover {
  background: rgba(255, 0, 0, 0.1);
  color: #ff0000;
  transform: scale(1.1);
}

/* 响应式调整 */
@media (max-width: 768px) {
  .file-name {
    max-width: 180px;
  }
}
</style>