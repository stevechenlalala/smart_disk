<template>
  <div class="page-wrapper">
    <Sidebar />
    <div class="main-content">
      <div class="feedback-container">
        <h2>问题反馈</h2>
        <form @submit.prevent="submitFeedback" enctype="multipart/form-data">
          <label for="category">问题类型</label>
          <select v-model="feedback.category" required>
            <option value="">请选择</option>
            <option>功能异常</option>
            <option>界面问题</option>
            <option>性能问题</option>
            <option>建议反馈</option>
            <option>其他</option>
          </select>

          <label for="description">问题描述</label>
          <textarea v-model="feedback.description" rows="5" required></textarea>

          <!-- 截图上传区域 -->
          <div class="screenshot-section">
            <label for="screenshot">上传截图（最多3张）</label>
            <div class="screenshot-upload">
              <input
                type="file"
                id="screenshot"
                ref="fileInput"
                accept="image/*"
                multiple
                @change="handleFileUpload"
                style="display: none"
              >
              <button type="button" @click="triggerFileInput" class="upload-button">
                <i class="icon">+</i> 选择截图
              </button>
              <p class="hint">支持格式：JPG、PNG（每张不超过5MB）</p>
            </div>

            <div v-if="previewImages.length > 0" class="preview-container">
              <div v-for="(image, index) in previewImages" :key="index" class="image-preview">
                <img :src="image.url" alt="预览图">
                <button type="button" @click="removeImage(index)" class="remove-btn">×</button>
              </div>
            </div>
          </div>

          <label for="email">联系邮箱（可选）</label>
          <input type="email" v-model="feedback.email" placeholder="example@example.com" />

          <button type="submit" :disabled="isSubmitting" class="submit-btn">
            {{ isSubmitting ? '提交中...' : '提交反馈' }}
          </button>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue';
import Sidebar from '@/components/Sidebar.vue';

const feedback = ref({
  category: '',
  description: '',
  email: ''
});
const fileInput = ref(null);
const screenshotFiles = ref([]);
const previewImages = ref([]);
const isSubmitting = ref(false);

// 触发文件选择
const triggerFileInput = () => {
  fileInput.value.click();
};

// 处理文件上传
const handleFileUpload = (e) => {
  const files = e.target.files;
  if (!files || files.length === 0) return;

  // 验证文件数量和大小
  if (files.length + screenshotFiles.value.length > 3) {
    alert('最多只能上传3张截图');
    return;
  }

  // 处理每个文件
  for (let i = 0; i < files.length; i++) {
    const file = files[i];

    if (file.size > 5 * 1024 * 1024) {
      alert(`文件 ${file.name} 超过5MB限制`);
      continue;
    }

    if (!['image/jpeg', 'image/png', 'image/jpg'].includes(file.type)) {
      alert(`文件 ${file.name} 格式不支持`);
      continue;
    }

    // 添加到文件列表
    screenshotFiles.value.push(file);

    // 生成预览
    const reader = new FileReader();
    reader.onload = (e) => {
      previewImages.value.push({
        url: e.target.result,
        name: file.name
      });
    };
    reader.readAsDataURL(file);
  }

  // 重置输入框
  fileInput.value.value = '';
};

// 移除图片
const removeImage = (index) => {
  screenshotFiles.value.splice(index, 1);
  previewImages.value.splice(index, 1);
};

// 提交反馈
const submitFeedback = async () => {
  if (!feedback.value.description.trim()) {
    alert("请输入问题描述");
    return;
  }

  isSubmitting.value = true;

  try {
    const formData = new FormData();
    formData.append('category', feedback.value.category);
    formData.append('description', feedback.value.description);
    formData.append('email', feedback.value.email || '未提供');

    // 添加截图文件
    screenshotFiles.value.forEach(file => {
      formData.append('screenshots', file);
    });

    // 发送到后端
    const response = await fetch('/process_feedback', {
      method: 'POST',
      body: formData
    });

    const result = await response.json();

    if (result.success) {
      alert('问题已成功反馈至运维人员邮箱');
    } else {
      alert(`提交失败: ${result.message}`);
    }
  } catch (error) {
    alert(`网络错误: ${error.message}`);
  } finally {
    isSubmitting.value = false;
    // 重置表单
    feedback.value = { category: '', description: '', email: '' };
    screenshotFiles.value = [];
    previewImages.value = [];
  }
};
</script>

<style scoped>
.feedback-container {
  width: 90%;
  max-width: 600px;
  margin: 2rem auto;
  padding: 2rem;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.1);
}

.feedback-container h2 {
  margin-bottom: 1rem;
  text-align: center;
}

.feedback-container form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.feedback-container label {
  font-weight: bold;
}

.feedback-container select,
.feedback-container textarea,
.feedback-container input {
  padding: 0.75rem;
  border-radius: 8px;
  border: 1px solid #ccc;
  font-size: 1rem;
}

.feedback-container button {
  background-color: #2575fc;
  color: white;
  border: none;
  padding: 0.8rem;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.3s ease;
}

.feedback-container button:hover {
  background-color: #1a5ce1;
}
/* 截图上传区域 */
.screenshot-section {
  margin: 1.5rem 0;
}

.screenshot-upload {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-top: 0.5rem;
}

.upload-button {
  align-self: flex-start;
  background: #f5f7fa;
  border: 1px dashed #c0c4cc;
  border-radius: 6px;
  padding: 8px 16px;
  cursor: pointer;
  transition: all 0.3s;
  display: flex;
  align-items: center;
  gap: 6px;
}

.upload-button:hover {
  border-color: #409eff;
  color: #409eff;
}

.upload-button .icon {
  font-size: 1.2rem;
  font-weight: bold;
}

.hint {
  font-size: 0.85rem;
  color: #909399;
}

.preview-container {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 15px;
}

.image-preview {
  position: relative;
  width: 100px;
  height: 100px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  overflow: hidden;
}

.image-preview img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.remove-btn {
  position: absolute;
  top: 2px;
  right: 2px;
  width: 20px;
  height: 20px;
  background: rgba(0, 0, 0, 0.7);
  color: white;
  border: none;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 14px;
  line-height: 1;
}

.submit-btn:disabled {
  background-color: #a0c0ff;
  cursor: not-allowed;
}
</style>
