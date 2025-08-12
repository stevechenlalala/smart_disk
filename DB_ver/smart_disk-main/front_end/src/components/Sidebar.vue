<template>
  <aside class="sidebar">
    <h2>灵阅智评</h2>
    <ul>
      <li>
        <RouterLink to="/chat" :class="{ active: isActive('/chat') }">
          <i class="fas fa-comments"></i> 对话
        </RouterLink>
      </li>
      <li>
        <RouterLink to="/workbench" :class="{ active: isActive('/workbench') }">
          <i class="fas fa-desktop"></i> 我的工作台
        </RouterLink>
      </li>
      <li>
        <RouterLink to="/share" :class="{ active: isActive('/share') }">
          <i class="fas fa-share-alt"></i> 资源广场
        </RouterLink>
      </li>
      <li>
        <RouterLink to="/feedback" :class="{ active: isActive('/feedback') }">
          <i class="fas fa-comment-dots"></i> 问题反馈
        </RouterLink>
      </li>
      <li>
        <RouterLink to="/setting" :class="{ active: isActive('/setting') }">
          <i class="fas fa-cog"></i> 设置
        </RouterLink>
      </li>
    </ul>
  </aside>
</template>

<script setup>
import { useRoute } from 'vue-router'
const route = useRoute()
const isActive = (path) => route.path === path
</script>

<style scoped>
  /* 侧边栏样式 */
        .sidebar {
            width: 250px;
            background: rgba(255, 255, 255, 0.15);
            backdrop-filter: blur(15px);
            border-radius: 15px;
            padding: 20px;
            margin: 20px 20px 20px 20px; /* 统一四周边距 */
            display: flex;
            flex-direction: column;
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
            height: calc(100vh - 80px); /* 修正高度计算 */
        }

        .sidebar h2 {
            color: white;
            text-align: center;
            margin-bottom: 20px;
            font-size: 1.5rem;
        }

        .sidebar ul {
            list-style: none;
            padding: 0;
            margin: 0;
            flex-grow: 1;
        }

        .sidebar ul li {
            margin-bottom: 15px;
        }

        .sidebar ul li a {
            color: white;
            text-decoration: none;
            display: flex;
            align-items: center;
            padding: 12px 15px;
            border-radius: 10px;
            transition: all 0.3s ease;
            font-size: 1rem;
        }

        .sidebar ul li a:hover {
            background-color: rgba(255, 255, 255, 0.25);
            transform: translateX(5px);
        }

        .sidebar ul li a.active {
            background-color: rgba(255, 255, 255, 0.35);
        }

        .sidebar ul li a i {
            margin-right: 12px;
            font-size: 1.2rem;
        }


</style>
