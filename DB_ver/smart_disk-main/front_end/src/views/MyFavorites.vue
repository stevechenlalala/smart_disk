<template>
  <div class="page-wrapper">
    <Sidebar activeItem="资源广场" />
    <main class="main-content">
      <section class="top-header">
        <h1 class="share-title">我的收藏</h1>
        <p class="share-subtitle">查看你标记为⭐的资源</p>
      </section>

      <section v-if="!loading" class="card-grid">
        <div v-if="list.length === 0" style="color:#fff;padding:2rem 0;">暂无收藏</div>

        <div class="card" v-for="item in list" :key="item.id">
          <img class="card-cover" :src="item.cover_url" alt="封面" />
          <div class="card-content">
            <h2 class="card-title">{{ item.title }}</h2>
            <p class="card-author">发布者：{{ item.author }}</p>
            <p class="card-desc">{{ item.description }}</p>
          </div>

          <button class="card-button" @click="openModal(item)">立即查看</button>

          <div class="card-footer">
            <!-- 仍然可以点赞/取消 -->
            <button class="like-icon" :disabled="busyLike.has(item.id)" @click="toggleLike(item)">
              <span :class="{ liked: hasLiked(item.id) }">❤</span>
              <span class="like-count">{{ item.like_count || 0 }}</span>
            </button>

            <!-- 取消收藏后，当前列表中直接移除 -->
            <button class="icon-btn" :disabled="busyFav.has(item.id)" @click="toggleFavorite(item)">
              ⭐ 取消收藏
            </button>

            <p class="card-date">发布时间：{{ formatDate(item.created_at) }}</p>
          </div>
        </div>
      </section>

      <p v-else style="color:#fff;text-align:center;">加载中...</p>

      <!-- 分页 -->
      <div class="pagination" v-if="total > 0">
        <button @click="prevPage" :disabled="page===1">上一页</button>
        <span>第 {{ page }} 页 / 共 {{ totalPages }} 页</span>
        <button @click="nextPage" :disabled="page===totalPages">下一页</button>
      </div>

      <!-- 详情弹窗（复用你在 share.vue 的样式） -->
      <div v-if="showModal" class="modal-overlay" @click.self="showModal=false">
        <div class="modal-window">
          <button class="close-btn" @click="showModal=false">×</button>
          <img class="modal-cover" :src="selected?.cover_url" alt="封面" />
          <h2>{{ selected?.title }}</h2>
          <p><strong>发布者：</strong>{{ selected?.author }}</p>
          <p><strong>发布时间：</strong>{{ formatDate(selected?.created_at) }}</p>
          <p>{{ selected?.full_description || selected?.description }}</p>
          <div class="view-count"><i class="fas fa-eye"></i> {{ selected?.click_count }}</div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import axios from 'axios'
import Sidebar from '@/components/Sidebar.vue'
import { ElMessage } from 'element-plus'

const account = ref(localStorage.getItem('account_number') || '')
const page = ref(1)
const size = ref(12)
const total = ref(0)
const list = ref([])
const loading = ref(false)

const likedSet = ref(new Set())       // 本页用来点亮❤
const busyLike = ref(new Set())
const busyFav  = ref(new Set())

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / size.value)))

onMounted(fetchFavorites)

async function fetchFavorites () {
  if (!account.value) {
    ElMessage.error('未登录，缺少账号信息')
    return
  }
  loading.value = true
  try {
    const { data } = await axios.get('/api/resource/favorite/list', {
      params: { account: account.value, page: page.value, size: size.value }
    })
    list.value = data.list || []
    total.value = data.total || 0

    // 点赞亮灯（可选：如果后端没返回 liked 字段，用本页拉一遍）
    likedSet.value = new Set(list.value.filter(x => x.liked).map(x => x.id))
  } finally {
    loading.value = false
  }
}

function hasLiked(id){ return likedSet.value.has(id) }

function prevPage(){ if (page.value>1){ page.value--; fetchFavorites() } }
function nextPage(){ if (page.value<totalPages.value){ page.value++; fetchFavorites() } }

function formatDate(s){ if(!s) return '未知时间'; return new Date(s).toLocaleString() }

const showModal = ref(false)
const selected  = ref(null)
async function openModal(item){
  selected.value = item
  showModal.value = true
  try {
    await axios.post('/api/resource/track/click', {
      account: account.value, resource_id: item.id
    }, { headers: { 'Content-Type': 'application/json' }})
    item.click_count = (item.click_count || 0) + 1
  } catch {}
}

/* ========== 交互 ========== */
async function toggleLike(item){
  if (busyLike.value.has(item.id)) return
  busyLike.value.add(item.id)
  const cancelling = likedSet.value.has(item.id)

  // 乐观更新
  if (cancelling){ likedSet.value.delete(item.id); item.like_count = Math.max((item.like_count||0)-1,0) }
  else { likedSet.value.add(item.id); item.like_count = (item.like_count||0)+1 }

  try{
    await axios.post(`/api/resource/like/${item.id}`, { account: account.value }, { headers:{'Content-Type':'application/json'} })
  }catch(e){
    // 回滚
    if (cancelling){ likedSet.value.add(item.id); item.like_count = (item.like_count||0)+1 }
    else { likedSet.value.delete(item.id); item.like_count = Math.max((item.like_count||0)-1,0) }
    ElMessage.error('点赞失败，请稍后再试')
  }finally{
    busyLike.value.delete(item.id)
  }
}

async function toggleFavorite(item){
  if (busyFav.value.has(item.id)) return
  busyFav.value.add(item.id)
  try{
    const { data } = await axios.post(`/api/resource/favorite/${item.id}`, { account: account.value }, { headers:{'Content-Type':'application/json'} })
    // 如果取消收藏，直接把这一卡移除；如果仍是收藏，保持
    if (data && data.favorited === false){
      list.value = list.value.filter(x => x.id !== item.id)
      // 如果这一页被删空了，且还有上一页，翻回上一页
      if (list.value.length === 0 && page.value > 1){
        page.value -= 1
        await fetchFavorites()
      } else {
        // 同步总数
        total.value = Math.max(0, total.value - 1)
      }
    }
  }catch(e){
    ElMessage.error('操作失败，请稍后再试')
  }finally{
    busyFav.value.delete(item.id)
  }
}
</script>

<style scoped>
/* 直接复用 share.vue 的样式 */
.main-content { flex:1; padding:1rem 2.5rem 2rem 2.5rem; overflow-y:auto; display:flex; flex-direction:column; justify-content:flex-start; }
.top-header { margin:0; padding:0; padding-top:1.5rem; padding-left:0.5rem; text-align:center; }
.share-title { font-size:2.4rem; font-weight:bold; color:white; margin-bottom:0.4rem; }
.share-subtitle { font-size:1rem; font-weight:bold; color:rgba(255,255,255,.7); margin-bottom:1.5rem; }
.card-grid { display:grid; grid-template-columns:repeat(4,1fr); gap:5rem; justify-content:center; }
.card { position:relative; width:260px; background:#fff; border-radius:12px; box-shadow:0 6px 18px rgba(0,0,0,.08); transition:transform .2s; display:flex; flex-direction:column; overflow:hidden; color:#333; }
.card:hover { transform: translateY(-4px); }
.card-cover { width:100%; height:150px; object-fit:contain; background:#f0f0f0; }
.card-content { padding:1rem; flex:1; }
.card-title { font-weight:600; font-size:1rem; margin-bottom:4px; }
.card-author { font-size:13px; color:#666; margin-bottom:6px; }
.card-desc { font-size:13px; color:#444; line-height:1.4; height:2.8em; overflow:hidden; text-overflow:ellipsis; }
.card-button { background:#2575fc; color:#fff; border:none; border-radius:6px; padding:8px 16px; margin:0 1rem 1rem; font-weight:bold; cursor:pointer; transition:all .2s; }
.card-button:hover { background:#1a5de0; }
.card-footer { display:flex; justify-content:space-between; align-items:center; padding:0 1rem 1rem; }
.like-icon { position:absolute; bottom:2px; right:2px; background:none; border:none; cursor:pointer; font-size:18px; color:#3662f4; display:flex; align-items:center; gap:4px; transition:transform .2s; }
.like-icon:hover { transform: scale(1.2); }
.liked { color:#c2185b; }
.card-date { font-size:12px; color:#999; margin-top:6px; }
.modal-overlay { position:fixed; inset:0; backdrop-filter: blur(4px); background:rgba(0,0,0,.4); display:flex; justify-content:center; align-items:center; z-index:999; }
.modal-window { background:#fff; border-radius:10px; padding:2rem; width:400px; max-width:90%; box-shadow:0 12px 24px rgba(0,0,0,.2); position:relative; text-align:left; }
.modal-cover { width:100%; height:180px; object-fit:contain; margin-bottom:1rem; background:#f8f8f8; border-radius:8px; }
.close-btn { position:absolute; top:10px; right:14px; background:transparent; border:none; font-size:24px; cursor:pointer; color:#666; }
.pagination { display:flex; gap:12px; align-items:center; justify-content:center; color:#fff; margin-top:16px; }
</style>
