<template>
  <div class="page-wrapper">
    <Sidebar />
    <div class="main-content">
      <div class="settings-page">
        <h2>设置</h2>
        <button class="logout-btn" @click="logout">退出登录</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import Sidebar from '@/components/Sidebar.vue'

const router = useRouter()

const logout = () => {
  localStorage.removeItem('user_token')
  router.push('/login')
}
</script>

<style scoped>
.main-content {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh; /* 占满高度居中 */
  flex-direction: column;
  color: white;
}

.settings-page {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
}

.settings-page h2 {
  font-size: 32px;
  margin-bottom: 40px;
  color: white;
}

.logout-btn {
  padding: 12px 28px;
  font-size: 16px;
  background-color: #f44336;
  border: none;
  border-radius: 8px;
  color: white;
  cursor: pointer;
  transition: background-color 0.3s ease;
}

.logout-btn:hover {
  background-color: #d32f2f;
}
</style>