<template>
  <div class="page-wrapper">
    <Sidebar activeItem="我的工作台" />
    <main class="main-content">
      <div class="disk-container">
        <router-link to="/workbench" tag="button" class="workbench-button no-underline">
          <i class="fas fa-upload"></i> 返回工作台
        </router-link>
        <div class="top-bar">请选择要处理的试卷文件夹路径</div>
        <div class="main-content-grid">
          <div class="cut-area">试卷裁剪区域</div>
          <div class="log-area">后端消息显示区域</div>
        </div>
        <div class="bottom-bar">
          <div class="action-buttons">操作按钮区域</div>
          <div class="expand-area">可扩展模块（暂不处理）</div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import Sidebar from '@/components/Sidebar.vue'
</script>

<style scoped>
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
  box-sizing: border-box;
}

.disk-container {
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

.workbench-button {
  background: linear-gradient(135deg, #6a11cb 0%, #2575fc 100%);
  color: white;
  padding: 12px 25px;
  border: none;
  border-radius: 50px;
  cursor: pointer;
  font-size: 1rem;
  font-weight: bold;
  margin-bottom: 20px;
  align-self: flex-start;
  box-shadow: 0 6px 15px rgba(33, 150, 243, 0.3);
  text-decoration: none;
}

.top-bar {
  background: purple;
  color: white;
  padding: 15px;
  text-align: center;
  border-radius: 10px;
  margin-bottom: 15px;
}

.main-content-grid {
  display: flex;
  flex: 1;
  margin-bottom: 15px;
}

.cut-area {
  flex: 2;
  background: #ffe6e6;
  margin-right: 12px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.log-area {
  flex: 1;
  background: #e6f0ff;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.bottom-bar {
  display: flex;
  height: 180px; /* 👈 可根据需要自行调整高度 */
}

.action-buttons {
  flex: 2;
  background: #f0e6ff;
  margin-right: 12px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.expand-area {
  flex: 1;
  background: #fff0e6;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.no-underline {
  text-decoration: none;
}
</style>