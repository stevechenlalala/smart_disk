<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'

/* 顶部 tab 与搜索 */
const active = ref('users')
const q = ref('')

/* 表格高度（内部滚动） */
const tableHeight = ref(520)
function calcTableHeight () {
  // 视图高度 - 顶栏(64) - 工具条(60) - 外边距/分页(120)
  const h = window.innerHeight - 64 - 60 - 120
  tableHeight.value = Math.max(360, h)
}
onMounted(() => {
  calcTableHeight()
  window.addEventListener('resize', calcTableHeight)
})
onBeforeUnmount(() => window.removeEventListener('resize', calcTableHeight))

/* ---------- 用户管理 ---------- */
const uList = ref([])
const uTotal = ref(0)
const uPage = ref(1)
const uSize = ref(10)
const uLoading = ref(false)

async function loadUsers () {
  try {
    uLoading.value = true
    const { data } = await axios.get('/api/admin/users', {
      params: { page: uPage.value, size: uSize.value, kw: q.value }
    })
    uList.value = data.list || []
    uTotal.value = data.total || 0
  } catch (e) {
    ElMessage.error('用户列表加载失败')
  } finally {
    uLoading.value = false
  }
}
async function delUser (row) {
  try {
    await ElMessageBox.confirm(`确认删除用户 ${row.account_number} ？此操作不可恢复！`, '警告', { type: 'warning' })
    await axios.delete(`/api/admin/user/${encodeURIComponent(row.account_number)}`)
    ElMessage.success('已删除')
    loadUsers()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

/* ---------- 资源管理 ---------- */
const rList = ref([])
const rTotal = ref(0)
const rPage = ref(1)
const rSize = ref(10)
const rLoading = ref(false)

async function loadResources () {
  try {
    rLoading.value = true
    const { data } = await axios.get('/api/resource/admin/resources', {
      params: { page: rPage.value, size: rSize.value, kw: q.value }
    })
    rList.value = data.list || []
    rTotal.value = data.total || 0
  } catch (e) {
    ElMessage.error('资源列表加载失败')
  } finally {
    rLoading.value = false
  }
}
async function delRes (row) {
  try {
    await ElMessageBox.confirm(`确认删除资源 #${row.id}《${row.title}》？`, '警告', { type: 'warning' })
    await axios.delete(`/api/resource/admin/resource/${row.id}`)
    ElMessage.success('已删除')
    loadResources()
  } catch (e) {
    if (e !== 'cancel') ElMessage.error('删除失败')
  }
}

/* 搜索 / Tab 切换 */
function search () {
  if (active.value === 'users') {
    uPage.value = 1; loadUsers()
  } else {
    rPage.value = 1; loadResources()
  }
}
watch(active, () => search())

/* 进入页面：校验管理员态并加载 */
onMounted(async () => {
  await axios.get('/api/admin/me', { withCredentials: true }).catch(() => {
    ElMessage.error('管理员权限校验失败')
  })
  search()
})
</script>

<template>
  <!-- 用全局布局容器替代原来的 admin-page -->
  <div class="page-wrapper">
    <!-- main-content 会居中内容；这里放一个纵向栈容器承载 顶栏 + 卡片 -->
    <main class="main-content">
      <div class="admin-stack">
        <!-- 顶栏 -->
        <header class="admin-top">
          <h1>管理员控制台</h1>
          <div class="search-row">
            <el-input
              v-model="q"
              placeholder="搜索账号/昵称/标题..."
              clearable
              @keyup.enter="search"
              class="search-inp"
            />
            <el-button type="primary" @click="search">搜索</el-button>
          </div>
        </header>

        <!-- 卡片容器 -->
        <div class="admin-card">
          <!-- 粘性工具条 -->
          <div class="toolbar">
            <el-tabs v-model="active" class="tabs">
              <el-tab-pane label="用户管理" name="users" />
              <el-tab-pane label="资源管理" name="resources" />
            </el-tabs>
          </div>

          <!-- 表格区域：内部滚动 -->
          <div class="table-area">
            <!-- 用户表 -->
            <el-table
              v-if="active==='users'"
              :data="uList"
              :height="tableHeight"
              border
              stripe
              :header-cell-style="{background:'#111827', color:'#fff', fontWeight:700, fontSize:'14px'}"
              :cell-style="{color:'#000000', fontSize:'13px'}"
              v-loading="uLoading"
            >
              <el-table-column prop="account_number" label="账号" width="180" />
              <el-table-column prop="nickname" label="昵称" width="160" />
              <el-table-column prop="role" label="角色" width="110" />
              <el-table-column prop="user_status" label="状态" width="100" />
              <el-table-column prop="sign_in_time" label="注册时间" />
              <el-table-column label="操作" width="120" fixed="right">
                <template #default="{row}">
                  <el-button type="danger" size="small" @click="delUser(row)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>

            <!-- 资源表 -->
            <el-table
              v-else
              :data="rList"
              :height="tableHeight"
              border
              stripe
              :header-cell-style="{background:'#111827', color:'#fff', fontWeight:700, fontSize:'14px'}"
              :cell-style="{color:'#000000', fontSize:'13px'}"
              v-loading="rLoading"
            >
              <el-table-column prop="id" label="ID" width="90" />
              <el-table-column prop="title" label="标题" min-width="280" show-overflow-tooltip />
              <el-table-column prop="author" label="作者" width="140" />
              <el-table-column prop="publisher" label="发布者" width="160" />
              <el-table-column prop="subject" label="学科" width="110" />
              <el-table-column prop="grade" label="年级" width="110" />
              <el-table-column prop="click_count" label="点击" width="90" />
              <el-table-column prop="like_count" label="点赞" width="90" />
              <el-table-column prop="favorite_count" label="收藏" width="90" />
              <el-table-column prop="created_at" label="发布时间" width="180" />
              <el-table-column label="操作" width="120" fixed="right">
                <template #default="{row}">
                  <el-button type="danger" size="small" @click="delRes(row)">删除</el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <!-- 分页 -->
          <div class="pager">
            <el-pagination
              v-if="active==='users'"
              v-model:current-page="uPage"
              v-model:page-size="uSize"
              :total="uTotal"
              layout="prev, pager, next, sizes, total"
              @current-change="loadUsers"
              @size-change="loadUsers"
            />
            <el-pagination
              v-else
              v-model:current-page="rPage"
              v-model:page-size="rSize"
              :total="rTotal"
              layout="prev, pager, next, sizes, total"
              @current-change="loadResources"
              @size-change="loadResources"
            />
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<style scoped>
/* 覆盖全局 .main-content 的垂直居中，改为靠上展示（更符合管理台） */
:global(.main-content){
  align-items: flex-start;
  padding-top: 24px;
}

/* 主体栈容器：统一宽度与居中规则 */
.admin-stack{
  width: min(1200px, calc(100vw - 40px)); /* 左右各 20px 留白 */
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* 顶栏 */
.admin-top{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.admin-top h1{
  font-size: 22px;
  font-weight: 800;
  color: #fff;
  letter-spacing: .5px;
  text-shadow: 0 6px 20px rgba(0,0,0,.35);
  margin: 0;
}
.search-row{ display:flex; align-items:center; gap:10px; }
.search-inp{ width: 320px; }

/* 卡片容器（铺满 admin-stack） */
.admin-card{
  width: 100%;
  background: linear-gradient(180deg, rgba(255,255,255,.06), rgba(255,255,255,.03));
  border-radius: 16px;
  box-shadow: 0 8px 26px rgba(0,0,0,.28);
  padding: 12px;
  border: 1px solid rgba(255,255,255,.08);
}

/* 粘性工具条（tabs） */
.toolbar{ position: sticky; top: 8px; z-index: 2; background: transparent; padding: 6px 6px 0; }
.tabs :deep(.el-tabs__header){ margin: 0 0 8px; }
.tabs :deep(.el-tabs__item.is-active){ font-weight: 700; }

/* 表格区域：内部滚动、不溢出页面 */
.table-area{ padding: 0 6px; }

/* 表格细节优化（暗色 + 高对比） */
:deep(.el-table){
  --el-table-border-color: rgba(255,255,255,.08);
  --el-table-row-hover-bg-color: rgba(255,255,255,.06);
  background: rgba(13,27,61,.35);
  color: #000000;
}
:deep(.el-table__body tr:hover>td){
  background-color: rgba(255,255,255,.08) !important;
}

/* 危险按钮配色 */
:deep(.el-button--danger){
  --el-button-bg-color: #ef4444;
  --el-button-hover-bg-color: #dc2626;
  border: none;
}

/* 分页 */
.pager{
  display: flex;
  justify-content: flex-start;
  padding: 10px 6px 2px;
}
</style>
