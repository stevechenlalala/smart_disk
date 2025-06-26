<style scoped src="../assets/style.css"></style>

<template>
  <div class="page-wrapper">
    <Sidebar />
    <div class="main-content">
      <div class="chat-container">
        <div class="chat-history" ref="chatHistory"></div>
        <div class="input-group">
  <input type="file" ref="imageInput" @change="handleImageUpload" accept="image/*" style="display: none" />
  <button @click="triggerImageUpload" class="upload-btn">上传图片</button>
  <textarea
    v-model="userInputText"
    ref="userInput"
    placeholder="输入指令..."
    @keypress.enter.prevent="sendMessage"
  ></textarea>
          <button
            id="sendButton"
            @click="sendMessage"
            @mousedown="createRipple"
          >发送</button>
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

const createLinkElement = (url) => {
  const a = document.createElement('a');
  try {
    const decoded = decodeURIComponent(url);
    a.href = encodeURI(decoded).replace(/'/g, "%27").replace(/"/g, "%22");
  } catch {
    a.href = url;
  }
  a.target = '_blank';
  a.rel = 'noopener noreferrer';
  a.textContent = url;
  a.style.color = '#2575fc';
  a.style.textDecoration = 'underline';
  return a;
};

const appendMessage = (content, isUser, isHtml = false) => {
  const div = document.createElement('div');
  div.className = `message ${isUser ? 'user-message' : 'bot-message'}`;

  const processText = (text) => {
    const tempDiv = document.createElement('div');
    tempDiv.textContent = text;

    const walker = document.createTreeWalker(tempDiv, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      const parent = node.parentNode;
      if (parent.nodeName === 'A') continue;
      const newHtml = node.nodeValue.replace(
        /(https?:\/\/[^\s]+)/gi,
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

  if (isUser || !isHtml) {
    processText(content);
  } else {
    div.innerHTML = content;
    div.querySelectorAll('p, span, div:not(:has(a))').forEach(element => {
      element.innerHTML = element.innerHTML.replace(
        /(https?:\/\/[^\s<"]+)/gi,
        (match) => createLinkElement(match).outerHTML
      );
    });
  }

  chatHistory.value.appendChild(div);
  chatHistory.value.scrollTop = chatHistory.value.scrollHeight;
  return div;
};

const sendMessage = async () => {
  const command = userInputText.value.trim();
  if (!command) return;

  appendMessage(command, true);
  userInputText.value = '';

  const loadingMsg = appendMessage('系统正在响应中...', false);

  try {
    const res = await fetch('/process_command', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ command }),
    });

    const data = await res.json();
    chatHistory.value.removeChild(loadingMsg);

    if (data.is_html) {
      appendMessage(data.response, false, true);
    } else {
      const responseText = typeof data.response === 'string'
        ? data.response
        : JSON.stringify(data.response, null, 2);
      appendMessage(responseText, false, false);
    }
  } catch (err) {
    chatHistory.value.removeChild(loadingMsg);
    appendMessage(`请求失败：${err.message || err}`, false);
  }
};

onMounted(() => {
  nextTick(() => {
    userInput.value.addEventListener('keypress', (e) => {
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
    // 将 base64 图片插入聊天记录中
    appendMessage(`<img src="${reader.result}" style="max-width: 300px; border-radius: 8px;" />`, true, true);
  };
  reader.readAsDataURL(file);

  // 可选：发送图片到后端
  // const formData = new FormData();
  // formData.append("image", file);
  // await fetch('/api/upload_image', {
  //   method: 'POST',
  //   body: formData
  // });
};

</script>

<style>
 


.chat-container {
  width: 90%;
  max-width: 800px;
  background: white;
  border-radius: 16px;
  padding: 1.5rem;
  box-shadow: 0 10px 20px rgba(0,0,0,0.2);
}

.chat-history {
  height: 400px;
  overflow-y: auto;
  margin-bottom: 1rem;
  border: 1px solid #ccc;
  padding: 1rem;
  background: #f9f9f9;
  border-radius: 12px;
}

textarea {
  flex: 1;
  resize: none;
  padding: 0.75rem;
  border-radius: 8px;
  border: 1px solid #ccc;
}

button {
  padding: 0 1.2rem;
  border: none;
  background: #2575fc;
  color: white;
  border-radius: 8px;
  cursor: pointer;
}

.upload-btn {
  padding: 0 0.8rem;
  background-color: #2575fc;
  color: white;
  border: 1px solid #ccc;
  border-radius: 8px;
  cursor: pointer;
  font-size: 1.2rem;
}
.upload-btn:hover {
  background-color: #ddd;
}
</style>

