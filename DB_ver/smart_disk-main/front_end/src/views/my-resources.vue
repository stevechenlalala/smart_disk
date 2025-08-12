<template>
  <div class="page-wrapper">
    <Sidebar activeItem="我的发布" />
    <main class="main-content">
      <h1 class="title">我发布的资源</h1>

      <section v-if="!loading" class="resource-list">
        <div
          v-for="item in pagedResources"
          :key="item.id"
          class="resource-card"
        >
          <img v-if="item.cover_url" :src="item.cover_url" class="cover" />
          <div class="info">
            <h2 class="res-title">{{ item.title }}</h2>
            <p class="desc">{{ item.description }}</p>
            <p class="timestamp">发布时间：{{ formatDate(item.created_at) }}</p>
            <el-button type="danger" size="small" @click="deleteResource(item.id)">删除</el-button>
          </div>
        </div>
      </section>

      <p v-else style="color: white; text-align: center">加载中...</p>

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
import { ref, onMounted, computed, watch } from 'vue'
import Sidebar from '@/components/Sidebar.vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

const myResources = ref([])
const loading = ref(false)

const pageSize = 8
const currentPage = ref(1)

const pagedResources = computed(() =>
  myResources.value.slice((currentPage.value - 1) * pageSize, currentPage.value * pageSize)
)
const totalPages = computed(() =>
  Math.ceil(myResources.value.length / pageSize)
)

function prevPage() {
  if (currentPage.value > 1) currentPage.value--
}
function nextPage() {
  if (currentPage.value < totalPages.value) currentPage.value++
}

const account = localStorage.getItem('account_number')

async function fetchMyResources() {
  loading.value = true
  try {
    const res = await axios.get('/api/resource/my_list', {
      params: { account }
    })
    myResources.value = res.data.resources
  } catch (err) {
    console.error('获取我的资源失败', err)
  } finally {
    loading.value = false
  }
}

async function deleteResource(id) {
  try {
    await ElMessageBox.confirm('确认删除这条资源吗？', '提示', {
      confirmButtonText: '确认',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await axios.delete(`/api/resource/delete/${id}`, {
      params: { account }
    })

    ElMessage.success('删除成功')
    fetchMyResources()
  } catch (err) {
    console.error('删除失败', err)
    if (err !== 'cancel') ElMessage.error('删除失败')
  }
}

function formatDate(dateStr) {
  if (!dateStr) return '未知'
  const date = new Date(dateStr)
  return date.toLocaleString()
}

onMounted(fetchMyResources)

watch(myResources, () => {
  if (currentPage.value > totalPages.value) {
    currentPage.value = totalPages.value || 1
  }
})
</script>

<style scoped>
.main-content {
  flex: 1;
  color: white;
  padding: 1rem 2.5rem 2rem 2.5rem;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
}

.title {
  font-size: 1.8rem;
  margin-bottom: 1rem;
  text-align: center;
}

.resource-list {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 2rem;
  justify-content: center;
  margin-bottom: 2rem;
}

.resource-card {
  background: white;
  border-radius: 10px;
  padding: 1rem;
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.1);
  color: #333;
  display: flex;
  flex-direction: column;
  align-items: center;
  height: 280px;
  overflow: hidden;
  text-align: left;
}

.cover {
  width: 100%;
  height: 120px;
  object-fit: contain;
  background-color: #f0f0f0;
  border-radius: 8px;
  margin-bottom: 1rem;
}

.info {
  flex: 1;
  width: 100%;
}

.res-title {
  font-size: 16px;
  font-weight: bold;
  margin-bottom: 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.desc {
  font-size: 13px;
  color: #555;
  height: 38px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.timestamp {
  font-size: 12px;
  color: #999;
  margin: 6px 0;
}

.pagination {
  text-align: center;
  margin-top: 1rem;
  color: white;
}

.pagination button {
  margin: 0 10px;
  background: #4263eb;
  color: white;
  border: none;
  padding: 6px 14px;
  border-radius: 6px;
  cursor: pointer;
}

.pagination button:disabled {
  background: #888;
  cursor: not-allowed;
}
</style>
