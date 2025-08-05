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
         <button class="card-button" @click="openModal(item)">立即查看</button>
        </div>
      </section>
<!-- 分页控制 -->
<div class="pagination">
  <button @click="prevPage" :disabled="currentPage === 1">上一页</button>
  <span>第 {{ currentPage }} 页 / 共 {{ totalPages }} 页</span>
  <button @click="nextPage" :disabled="currentPage === totalPages">下一页</button>
</div>
<!-- 弹窗组件 -->
<div v-if="showModal" class="modal-overlay" @click.self="closeModal">
  <div class="modal-window">
    <button class="close-btn" @click="closeModal">×</button>
    <img class="modal-cover" :src="selectedItem.cover" alt="封面" />
    <h2>{{ selectedItem.title }}</h2>
    <p><strong>作者：</strong>{{ selectedItem.author }}</p>
    <p>{{ selectedItem.fullDescription || selectedItem.description }}</p>
  </div>
</div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue';
import Sidebar from '@/components/Sidebar.vue';

const showModal = ref(false);
const selectedItem = ref(null);

function openModal(item) {
  selectedItem.value = item;
  showModal.value = true;
}

function closeModal() {
  showModal.value = false;
}
const resources = [
  {
    title: ' 《五年高考·三年模拟》2024 A+B 版（语、数、英）',
    author: 'Xiao',
    description: '由曲一线出版社推出，覆盖语文、数学、英语（A+B版各科任意搭配）',
    fullDescription: '由曲一线出版社推出，覆盖语文、数学、英语（A+B版各科任意搭配），适配新高考地区使用，包含真题演练、知识清单及答题解析，助力学生全面复习备考。https://www.sohu.com/a/815837692_121124347?',
    cover: '/images/resource_a.png',
  },
  {
    title: '衡水中学模拟考试试题合集',
    author: 'Chen',
    description: '学科网等平台收录最新河北衡水中学高三模拟试题',
    fullDescription: '学科网等平台收录最新河北衡水中学高三模拟试题（涵盖语文、数学、物理、化学、生物、历史、地理、政治等）。https://mingxiao.zxxk.com/docs/554824/list/?utm_source=chatgpt.com',
    cover: '/images/resource_b.png',
  },
  {
    title: '试题网',
    author: 'Subrota',
    description: '初高中各科试题、试卷、教案、课件等资源齐备',
    fullDescription: '初高中各科试题、试卷、教案、课件等资源齐备，每日更新，适合教师与学生下载使用。https://stzy.com/',
    cover: '/images/resource_c.png',
  },
  {
    title: ' 高考资源网',
    author: 'Xiao',
    description: '提供教学课件、教案、学案、作文素材等',
    fullDescription: '提供教学课件、教案、学案、作文素材等，并紧跟高考考点变化，资源覆盖全国多版本教材。https://www.ks5u.com/',
    cover: '/images/resource_d.png',
  },
  {
    title: '湖北省咸宁市2024-2025学年高二下学期期末试题',
    author: 'Chen',
    description: '湖北省咸宁市2024-2025学年高二下学期期末调研考试数学试题',
    fullDescription: '湖北省咸宁市2024-2025学年高二下学期期末调研考试数学试题(图片版,含详解) https://zy.21cnjy.com/23346488',
    cover: '/images/resource_e.png',
  },
  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    fullDescription: '快速上手高效文献管理。This is draft documentation for the new PDF reader and note editor in Zotero 6. See the Zotero 6 announcement for more information. https://www.zotero.org/support/pdf_reader',
    cover: '/images/resource3.png',
  },{
    title: ' LaTeX 入门教程 - Overleaf 官方指南',
    author: 'Xiao',
    description: 'Overleaf 提供的 LaTeX 快速入门指南',
    fullDescription: 'Overleaf 提供的 LaTeX 快速入门指南，适合写学术论文、技术文档。https://www.overleaf.com/learn/latex/Learn_LaTeX_in_30_minutes',
    cover: '/images/resource1.png',
  },
  {
    title: 'Python 自动化脚本合集',
    author: 'Chen',
    description: '包含爬虫、批处理、办公自动化',
    fullDescription: '包含爬虫、批处理、办公自动化：https://github.com/topics/automation-script',
    cover: '/images/resource2.png',
  },
  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    fullDescription: '快速上手高效文献管理。This is draft documentation for the new PDF reader and note editor in Zotero 6. See the Zotero 6 announcement for more information. https://www.zotero.org/support/pdf_reader',
    cover: '/images/resource3.png',
  },{
    title: ' LaTeX 入门教程 - Overleaf 官方指南',
    author: 'Xiao',
    description: 'Overleaf 提供的 LaTeX 快速入门指南',
    fullDescription: 'Overleaf 提供的 LaTeX 快速入门指南，适合写学术论文、技术文档。https://www.overleaf.com/learn/latex/Learn_LaTeX_in_30_minutes',
    cover: '/images/resource1.png',
  },
  {
    title: 'Python 自动化脚本合集',
    author: 'Chen',
    description: '包含爬虫、批处理、办公自动化',
    fullDescription: '包含爬虫、批处理、办公自动化：https://github.com/topics/automation-script',
    cover: '/images/resource2.png',
  },
  {
    title: '文献管理神器 Zotero 教程',
    author: 'Subrota',
    description: '快速上手高效文献管理',
    fullDescription: '快速上手高效文献管理。This is draft documentation for the new PDF reader and note editor in Zotero 6. See the Zotero 6 announcement for more information. https://www.zotero.org/support/pdf_reader',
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

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  backdrop-filter: blur(4px); /* 背景模糊 */
  background-color: rgba(0, 0, 0, 0.4); /* 半透明遮罩 */
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 999;
}

.modal-window {
  background: white;
  border-radius: 10px;
  padding: 2rem;
  width: 400px;
  max-width: 90%;
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.2);
  position: relative;
  text-align: left;
  animation: fadeIn 0.3s ease;
}

.modal-cover {
  width: 100%;
  height: 180px;
  object-fit: contain;
  margin-bottom: 1rem;
  background: #f8f8f8;
  border-radius: 8px;
}

.close-btn {
  position: absolute;
  top: 10px;
  right: 14px;
  background: transparent;
  border: none;
  font-size: 24px;
  cursor: pointer;
  color: #666;
}

.close-btn:hover {
  color: #000;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: scale(0.9);
  }

  to {
    opacity: 1;
    transform: scale(1);
  }
}

/*段落样式美化*/
.modal-window p {
  font-size: 15px;
  line-height: 1.6;
  color: #444;
}
</style>
