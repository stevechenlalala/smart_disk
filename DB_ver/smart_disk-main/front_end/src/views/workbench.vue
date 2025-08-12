<template>
  <div class="page-wrapper">
    <Sidebar activeItem="我的工作台" />
    <main class="main-content">
      <div class="disk-container">
        <div class="file-grid">
          <router-link to="/smart-grader" tag="div" class="file-card cursor-pointer no-underline">
            <i class="fa-solid fa-file-circle-check"></i>
            <span>试卷智能批改</span>
          </router-link>
          <router-link class="file-card cursor-pointer no-underline">
            <i class="fa-regular fa-clock"></i>
            <span>敬请期待更多功能...</span>
          </router-link>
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
  margin: 20px; /* 统一四周边距 */
  height: calc(100vh - 80px);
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
}

.upload-button:hover {
  background: linear-gradient(135deg, #5a0db9 0%, #1c68e8 100%);
  transform: translateY(-2px);
}

.file-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 20px;
}

.file-card {
  background: white;
  border-radius: 15px;
  padding: 15px;
  display: flex;
  flex-direction: column;
  align-items: center;
  box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
  transition: all 0.3s ease;
}

.file-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 8px 25px rgba(0, 0, 0, 0.15);
}

.file-card i {
  font-size: 2.5rem;
  color: #6a11cb;
  margin-bottom: 10px;
}

.file-card span {
  text-align: center;
  word-break: break-word;
  font-size: 0.95rem;
}

.no-underline {
  text-decoration: none;
}
</style>
