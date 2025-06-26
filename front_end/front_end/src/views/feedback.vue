<template>
  <div class="page-wrapper">
    <Sidebar />
    <div class="main-content">
      <div class="feedback-container">
        <h2>问题反馈</h2>
        <form @submit.prevent="submitFeedback">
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

          <label for="email">联系邮箱（可选）</label>
          <input type="email" v-model="feedback.email" placeholder="example@example.com" />

          <button type="submit">提交反馈</button>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue';
import Sidebar from '@/components/Sidebar.vue';
//import { submitFeedback } from '@/api/index.js';


const feedback = ref({
  category: '',
  description: '',
  email: ''
});

const submitFeedback = () => {
  if (!feedback.value.description.trim()) return alert("请输入问题描述");
  // 你可以将此数据通过 API 发送到后台
  console.log("提交内容：", feedback.value);
  alert("感谢你的反馈，我们会尽快处理！");
  feedback.value = { category: '', description: '', email: '' };
};

// const onSubmit = async () => {
//   try {
//     await submitFeedback({ title: feedbackTitle.value, content: feedbackContent.value });
//     alert('反馈提交成功！');
//   } catch (err) {
//     alert('提交失败：' + err.message);
//   }
// };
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
</style>
