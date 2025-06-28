<template>
  <div class="page-wrapper">
    <Sidebar activeItem="资源广场" />
    <main class="main-content">
      <!-- 顶部标题栏 -->
      <section class="top-header">
        <h1 class="share-title">资源广场</h1>
        <p class="share-subtitle">在这里浏览他人分享的学习资料、工具或资源文件</p>
      </section>

      <!-- 内容卡片区 -->
      <section class="card-grid">
        <div class="card" v-for="(item, index) in pagedResources" :key="index">
          <img class="card-cover" :src="item.cover" alt="资源封面" />
          <div class="card-content">
            <h2 class="card-title">{{ item.title }}</h2>
            <p class="card-author">作者：{{ item.author }}</p>
            <p class="card-desc">{{ item.description }}</p>
          </div>
          <button class="card-button">立即查看</button>
        </div>
      </section>
<!-- 分页控制 -->
<div class="pagination">
  <button @click="prevPage" :disabled="currentPage === 1">上一页</button>
  <span>第 {{ currentPage }} 页 / 共 {{ totalPages }} 页</span>
  <button @click="nextPage" :disabled="currentPage === totalPages">下一页</button>
</div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue';
import Sidebar from '@/components/Sidebar.vue';

const resources = [
  {
    title: '数学建模教程 PDF',
    author: 'Xiao',
    description: '适用于建模竞赛的资料包',
    cover: '/images/resource1.png',
  },
  {
    title: 'Python 自动化脚本合集',
    author: 'Chen',
    description: '包含爬虫、批处理、办公自动化',
    cover: '/images/resource2.png',
  },
  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },
    {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },
    {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },
    {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },
    {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },
  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },
  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },
  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },
  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },
  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  },
  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    cover: '/images/resource3.png',
  }
];

const pageSize = 8;
const currentPage = ref(1);
const totalPages = computed(() => Math.ceil(resources.length / pageSize));

const pagedResources = computed(() =>
  resources.slice((currentPage.value - 1) * pageSize, currentPage.value * pageSize)
);

function prevPage() {
  if (currentPage.value > 1) currentPage.value--;
}
function nextPage() {
  if (currentPage.value < totalPages.value) currentPage.value++;
}


</script>

<style scoped>

.main-content {
  flex: 1;
  padding: 1rem 2.5rem 2rem 2.5rem;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
}

/* 让标题靠顶部并与左边导航栏顶齐 */
.top-header {
  margin: 0;
  padding: 0;
  padding-top: 1.5rem;
  padding-left: 0.5rem;
  text-align: center;
}

.share-title {
  font-size: 2.4rem;
  font-weight: bold;
  color: white;
  margin-bottom: 0.4rem;
}

.share-subtitle {
  font-size: 1rem;
  font-weight: bold;
  color: rgba(255, 255, 255, 0.7);
  margin-bottom: 1.5rem;
}
.card-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 5rem;
  justify-content: center;
}

.card {
  width: 260px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.08);
  transition: transform 0.2s ease;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  color: #333;
}

.card:hover {
  transform: translateY(-4px);
}

.card-cover {
  width: 100%;
  height: 150px;
  object-fit: contain;
  background: #f0f0f0;
}

.card-content {
  padding: 1rem;
  flex: 1;
}

.card-title {
  font-weight: 600;
  font-size: 1rem;
  margin-bottom: 4px;
}

.card-author {
  font-size: 13px;
  color: #666;
  margin-bottom: 6px;
}

.card-desc {
  font-size: 13px;
  color: #444;
  line-height: 1.4;
  height: 2.8em;
  overflow: hidden;
  text-overflow: ellipsis;
}

.card-button {
  background-color: #2575fc;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 8px 16px;
  margin: 0 1rem 1rem;
  font-weight: bold;
  cursor: pointer;
  transition: all 0.2s ease;
}

.card-button:hover {
  background-color: #1a5de0;
}
</style>
