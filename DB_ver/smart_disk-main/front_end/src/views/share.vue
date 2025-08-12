<template>
  <div class="page-wrapper">
    <Sidebar activeItem="资源广场" />
    <main class="main-content">
      <div class="btn-group">
        <button class="publish-btn" @click="showPublishForm = true">我要分享</button>
        <router-link to="/my-resources" class="my-btn">我发布的内容</router-link>
        <router-link to="/my-favorites" class="my-btn">我的收藏</router-link>
      </div>

      <section class="top-header">
        <h1 class="share-title">资源广场</h1>
        <p class="share-subtitle">在这里浏览他人分享的学习资料、工具或资源文件</p>
      </section>

      <!-- 发布表单 -->
      <el-dialog v-model="showPublishForm" title="发布资源">
        <el-form>
          <el-form-item label="标题"><el-input v-model="form.title" /></el-form-item>
          <el-form-item label="发布者"><el-input v-model="form.author" disabled/></el-form-item>
          <el-form-item label="描述"><el-input v-model="form.description" /></el-form-item>
          <el-form-item label="详细介绍"><el-input v-model="form.full_description" /></el-form-item>
          <!-- 年级（可选） -->
<el-form-item label="年级（可选）">
  <el-select v-model="form.grade" placeholder="选择年级" clearable filterable style="width: 320px">
    <el-option v-for="g in meta.grades" :key="g" :label="g" :value="g" />
  </el-select>
</el-form-item>

<!-- 学科（可选） -->
<el-form-item label="学科（可选）">
  <el-select v-model="form.subject" placeholder="选择学科" clearable filterable style="width: 320px">
    <el-option v-for="s in meta.subjects" :key="s" :label="s" :value="s" />
  </el-select>
</el-form-item>

<!-- 目标（可选） -->
<el-form-item label="目标（可选）">
  <el-select v-model="form.goal" placeholder="教学目标/用途" clearable filterable style="width: 320px">
    <el-option v-for="g in meta.goals" :key="g" :label="g" :value="g" />
  </el-select>
</el-form-item>

<!-- 难度（可选） -->
<el-form-item label="难度（可选）">
  <el-select v-model="form.difficulty" placeholder="选择难度" clearable style="width: 320px">
    <el-option v-for="d in meta.difficulties" :key="d.value" :label="d.label" :value="d.value" />
  </el-select>
</el-form-item>

          <el-form-item label="上传封面">
            <el-upload
              class="upload-demo" drag action="/api/resource/upload" name="file"
              :on-success="handleCoverSuccess" :limit="1" :show-file-list="false"
            >
              <i class="el-icon-upload"></i>
              <div class="el-upload__text">拖拽上传或点击上传封面</div>
              <img v-if="form.cover_url" :src="form.cover_url" alt="预览封面" style="margin-top:10px; max-width: 100%; max-height: 200px;" />
            </el-upload>
          </el-form-item>
        </el-form>
        <template #footer>
          <el-button @click="showPublishForm = false">取消</el-button>
          <el-button type="primary" @click="submitResource">提交</el-button>
        </template>
      </el-dialog>
      
<section class="rec-wrapper">
  <div class="rec-section">
<!-- 为你推荐（Spotlight + Carousel） -->
<section class="rec-section"
  v-loading="recLoading"
  element-loading-text="蓝心正在为您精选"
  element-loading-background="rgba(13,27,61,.35)">
  <div class="rec-header">
    <h3>蓝心AI为您推荐~</h3>
    <div class="rec-actions">
      <button class="rec-refresh" @click="loadRecommend" :disabled="recLoading"><span v-if="!recLoading">换一批</span><span v-else class="loading-inline"><i></i><i></i><i></i></span></button>
    </div>
  </div>

  <!-- 加载态骨架屏 -->
  <div v-if="recLoading" class="rec-skeleton">
    <div class="rec-skel-card" v-for="i in 8" :key="i"></div>
  </div>

  <!-- 推荐内容 -->
  <div v-else class="rec-spotlight">
    <!-- 左侧 Spotlight 主卡（第 1 条） -->
    <article
      v-if="recommend[0]"
      class="spotlight-card rec-observe"
      :data-id="recommend[0].id"
    >
      <img class="spotlight-cover" :src="recommend[0].cover_url" loading="lazy" alt="封面" />
      <div class="spotlight-info">
        <span class="spotlight-badge">蓝心大模型 推荐</span>
        <h2 class="spotlight-title">{{ recommend[0].title }}</h2>
        <p class="spotlight-author">发布者：{{ recommend[0].author || '未知' }}</p>
        <p class="spotlight-desc">{{ recommend[0].description }}</p>

        <div class="spotlight-actions">
          <button class="spotlight-cta" @click="openModal(recommend[0])">立即查看</button>

          <!-- 点赞 / 收藏（Spotlight 里也保留功能） -->
          <div class="spotlight-social">
            <button class="fav-btn" :class="{ active: isFavorited(recommend[0].id) }" @click.stop="onFavorite(recommend[0])" title="收藏/取消收藏">
              <span class="star-icon">★</span>
              <span class="fav-count">{{ recommend[0].favorite_count || 0 }}</span>
            </button>
            <button class="like-icon" @click.stop="toggleLike(recommend[0])" title="点赞/取消点赞">
              <span :class="{ liked: hasLiked(recommend[0].id) }">❤</span>
              <span class="like-count">{{ recommend[0].like_count || 0 }}</span>
            </button>
          </div>
        </div>

        <p class="spotlight-date">发布时间：{{ formatDate(recommend[0].created_at) }}</p>
      </div>
    </article>


<!-- 右侧副卡（一次两张，可横向翻页） -->
<div class="rec-aside" v-if="asidePages.length">
  <button class="aside-nav prev" :disabled="!canSidePrev" @click="sidePrev">‹</button>

 <div class="aside-window" @mouseenter="stopSideAuto" @mouseleave="startSideAuto">
  <div class="aside-track" :style="{ transform: `translateX(-${asideIndex * 100}%)` }">
    <div class="aside-page" v-for="(page, pi) in asidePages" :key="'ap-'+pi">   
        <!-- 一页里两张卡 -->
        <div
          class="rec-card small"
          v-for="it in page"
          :key="it.id"
          :data-id="it.id"
         @click="openModal(it)">
          <img class="card-cover" :src="it.cover_url" alt="封面" loading="lazy" />
          <div class="card-content">
            <h3 class="card-title">{{ it.title }}</h3>
            <p class="card-author">发布者：{{ it.author || '未知' }}</p>
            <p class="card-desc">{{ it.description }}</p>
          </div>

          
          <!-- 点赞 / 收藏 / 时间（沿用你原有的状态&方法） -->
          <div class="card-footer">
            <button
              class="fav-btn"
              :class="{ active: isFavorited(it.id) }"
              @click.stop="onFavorite(it)"
              title="收藏/取消收藏"
            >
              <span class="star-icon">★</span>
              <span class="fav-count">{{ it.favorite_count || 0 }}</span>
            </button>

            <button
              class="like-icon"
              :disabled="busyLike?.has?.(it.id)"
              @click="toggleLike(it)"
              title="点赞/取消点赞"
            >
              <span :class="{ liked: hasLiked(it.id) }">❤</span>
              <span class="like-count">{{ it.like_count || 0 }}</span>
            </button>

            <p class="card-date">发布时间：{{ formatDate(it.created_at) }}</p>

          </div>
        </div>
      </div>
    </div>
  </div>

  <button class="aside-nav next" :disabled="!canSideNext" @click="sideNext">›</button>
</div>


  </div>
</section>
  </div>
</section>



      <!-- 内容卡片 -->
      <section v-if="!loading" class="card-grid">
        <div class="card" v-for="(item, index) in pagedResources" :key="item.id || index">
          <img class="card-cover" :src="item.cover_url" alt="资源封面" />
          <div class="card-content">
            <h2 class="card-title">{{ item.title }}</h2>
            <p class="card-author">发布者：{{ item.author }}</p>
            <p class="card-desc">{{ item.description }}</p>
          </div>

          <button class="card-button" @click="openModal(item)">立即查看</button>

<div class="card-footer">
<!-- 收藏按钮 -->
<button
  class="fav-btn"
  :class="{ active: isFavorited(item.id) }"
  @click="onFavorite(item)"
  title="收藏/取消收藏"
>
  <span class="star-icon">★</span>
  <span class="fav-count">{{ item.favorite_count || 0 }}</span>
</button>


  <!--  点赞（右边） -->
  <button
    class="like-icon"
    :disabled="busyLike?.has?.(item.id)"
    @click="toggleLike(item)"
    title="点赞/取消点赞"
  >
    <span :class="{ liked: hasLiked(item.id) }">❤</span>
    <span class="like-count">{{ item.like_count || 0 }}</span>
  </button>

  <p class="card-date">发布时间：{{ formatDate(item.created_at) }}</p>
</div>

        </div>
      </section>

      <p v-else style="color: white; text-align: center;">加载中...</p>

      <!-- 分页 -->
      <div class="pagination">
        <button @click="prevPage" :disabled="currentPage === 1">上一页</button>
        <span>第 {{ currentPage }} 页 / 共 {{ totalPages }} 页</span>
        <button @click="nextPage" :disabled="currentPage === totalPages">下一页</button>
      </div>

      <!-- 弹窗 -->
      <div v-if="showModal" class="modal-overlay" @click.self="closeModal">
        <div class="modal-window">
          <button class="close-btn" @click="closeModal">×</button>
          <img class="modal-cover" :src="selectedItem.cover_url" alt="封面" />
          <h2>{{ selectedItem.title }}</h2>
          <p><strong>发布者：</strong>{{ selectedItem.author }}</p>
          <p><strong>发布时间：</strong>{{ formatDate(selectedItem.created_at) }}</p>
          <p>{{ selectedItem.full_description || selectedItem.description }}</p>
          <div class="view-count">
            <i class="fas fa-eye"></i> {{ selectedItem.click_count }}
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick, onBeforeUnmount } from 'vue'
import Sidebar from '@/components/Sidebar.vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

/* ====== 账号与本地状态集合（务必写在前面，其他函数会用到） ====== */
const account = ref(localStorage.getItem('account_number') || '')
const likedResources = ref(new Set(JSON.parse(localStorage.getItem('likedResources') || '[]')))
const favoriteResources = ref(new Set(JSON.parse(localStorage.getItem('favoriteResources') || '[]')))

function hasLiked(id) { return likedResources.value.has(id) }
function isFavorited(id) { return favoriteResources.value.has(id) }

/* ====== 页面状态 ====== */
const resources = ref([])
const loading = ref(false)
const showModal = ref(false)
const selectedItem = ref(null)
const showPublishForm = ref(false)

//推荐相关
const recommend = ref([])         // 推荐列表
const recLoading = ref(false)     // 推荐加载态
const exposed = new Set()         // 已曝光去重
let io = null                     // IntersectionObserver
const carRef = ref(null)

const RECO_SIZE = 9           // 当前接口 size
const EXCLUDE_BATCHES = 3     // 只排除最近3批（可调）

//const MAX_REC = 6





// ===== 副卡轮播（一次显示 2 张） =====
const SIDE_PER_PAGE = 2           // 一页两张
const asideIndex = ref(0)         // 当前页（0 基）
const SIDE_INTERVAL  = 5000   // 自动轮播间隔（毫秒）
const mainRec = computed(() => recommend.value[0] || null)
const sideRecs = computed(() => (recommend.value.length > 1 ? recommend.value.slice(1) : []))

/** 状态（你已有 recommend） */
let   sideTimer = null


/** 1) 副卡候选池（去掉主卡，与你的 UI 对齐） */
const sidePool = computed(() => (recommend.value || []).slice(1))

// 把侧边推荐切成 pages:[[r1,r2],[r3,r4],...]
const asidePages = computed(() => {
  const arr = sideRecs.value
  const pages = []
  for (let i = 0; i < arr.length; i += SIDE_PER_PAGE) {
    pages.push(arr.slice(i, i + SIDE_PER_PAGE))
  }
  return pages
})

const canSidePrev = computed(() => asideIndex.value > 0)
const canSideNext = computed(() => asideIndex.value < asidePages.value.length - 1)




/** 5) 自动轮播（到末尾回到第一页） */
function startSideAuto () {
  stopSideAuto()
  if (asidePages.value.length <= 1) return   // 不足两页就不轮播
  sideTimer = setInterval(() => {
    if (asidePages.value.length <= 1) return
    asideIndex.value = (asideIndex.value + 1) % asidePages.value.length
  }, SIDE_INTERVAL)
}
function stopSideAuto () {
  if (sideTimer) { clearInterval(sideTimer); sideTimer = null }
}


/** 6) 生命周期与数据变化时重置 */
onMounted(startSideAuto)
onBeforeUnmount(stopSideAuto)
watch(() => recommend.value.map(r => r.id).join(','), async () => {
  asideIndex.value = 0
  await nextTick()
  startSideAuto()
})

function sidePrev () {
  if (canSidePrev.value) asideIndex.value--
}
function sideNext () {
  if (canSideNext.value) asideIndex.value++
}

// 每次换一批 / 推荐数据刷新后，重置到第一页并重新埋点
watch(recommend, async () => {
  asideIndex.value = 0
  await nextTick()
  setupExposureObserver()
})

// 读写历史 exclude ids
function loadHistoryIds() {
  try { return JSON.parse(sessionStorage.getItem('reco_exclude_ids') || '[]') }
  catch { return [] }
}
function saveHistoryIds(ids) {
  // 最多保留最近 6 批，避免越积越多（可按需调大/调小）
  const cap = 6 * RECO_SIZE
  const uniq = Array.from(new Set(ids)).slice(-cap)
  sessionStorage.setItem('reco_exclude_ids', JSON.stringify(uniq))
  return uniq
}

async function fetchRecommendOnce(excludeIds) {
  const acc = localStorage.getItem('account_number') || ''
  const params = { account_number: acc, size: RECO_SIZE }
  if (excludeIds && excludeIds.length) params.exclude = excludeIds.join(',')
  const { data } = await axios.get('/api/recommend', { params })
  const seen = new Set()
  const unique = []
  for (const r of (data?.resources || [])) {
    if (!seen.has(r.id)) { seen.add(r.id); unique.push(r) }
  }
  return unique
}





/* ====== 用户信息（作者名等） ====== */
const nickname = ref('')
const form = ref({
  title: '',
  author: nickname,                // 展示用
  description: '',
  full_description: '',
  cover_url: '',
  publisher: account.value || '匿名',
  grade: '',
  subject: '',
  goal: '',
  difficulty: null,   // 数字：1~5；为空就是不选
})

// 选项元数据（年级/学科/目标/难度）
const meta = ref({
  grades: [] ,
  subjects: [] ,
  goals: [] ,
  difficulties: [] ,
})

// 兜底默认（接口不可用时也能用）
const FALLBACK_META = {
  grades: ['一年级','二年级','三年级','四年级','五年级','六年级','初一','初二','初三','高一','高二','高三'],
  subjects: ['语文','数学','英语','物理','化学','生物','历史','地理','政治','信息技术'],
  goals: ['课前准备','课堂讲解','课后练习','单元复习','期末复习','拓展阅读'],
  difficulties: [
    { label: '很容易', value: 1 },
    { label: '容易',   value: 2 },
    { label: '适中',   value: 3 },
    { label: '较难',   value: 4 },
    { label: '很难',   value: 5 },
  ],
}

async function loadMeta() {
  try {
    // 如果你的 setting.vue 用的是 /api/user/subjects_meta，这里改成同一个
    const { data } = await axios.get('/api/subjects_meta')
    meta.value.grades       = data?.grades      ?.length ? data.grades       : FALLBACK_META.grades
    meta.value.subjects     = data?.subjects     ?.length ? data.subjects     : FALLBACK_META.subjects
    meta.value.goals        = data?.goals        ?.length ? data.goals        : FALLBACK_META.goals
    meta.value.difficulties = data?.difficulties ?.length ? data.difficulties : FALLBACK_META.difficulties
  } catch {
    // 接口失败走兜底
    meta.value = { ...FALLBACK_META }
  }
}



/* ====== 生命周期 ====== */
onMounted(async () => {
  await fetchUserInfo()            // 先拿账号/昵称
  await fetchResources()           // 再拉资源（需要账号去同步状态）

  await loadMeta()

})

/* ====== 数据获取 ====== */
async function fetchResources () {
  loading.value = true
  try {
    const res = await axios.get('/api/resource/list', { params: { account: account.value } })
    resources.value = res.data.resources || []

    // 初始化本地集合（用后端字段直接同步）
    const likedSet = new Set()
    const favSet = new Set()
    for (const r of resources.value) {
      if (r.liked) likedSet.add(r.id)
      if (r.favorited) favSet.add(r.id)
    }
    likedResources.value = likedSet
    favoriteResources.value = favSet
    localStorage.setItem('likedResources', JSON.stringify([...likedResources.value]))
    localStorage.setItem('favoriteResources', JSON.stringify([...favoriteResources.value]))
  } finally {
    loading.value = false
  }
}


async function fetchUserInfo() {
  try {
    const acc = localStorage.getItem('account_number')
    if (!acc) return
    const res = await axios.get('/api/user_info', { params: { account_number: acc } })
    if (res.data && res.data.account_number) {
      account.value = res.data.account_number
      nickname.value = res.data.nickname || ''
      form.value.publisher = account.value
    }
  } catch (e) {
    console.warn('获取用户信息失败', e)
  }
}

/* ====== 交互 ====== */
async function openModal(item) {
  selectedItem.value = item
  showModal.value = true

  
  try {
    await axios.post(`/api/resource/click/${item.id}`)
    // await axios.post('/api/resource/track/click', {
    //   account: account.value,
    //   resource_id: item.id
    // }, { headers: { 'Content-Type': 'application/json' } })
    // 点击数更新
    item.click_count = (item.click_count || 0) + 1
  } catch (e) {
    console.warn('记录点击失败', e)
  }
}



function closeModal() { showModal.value = false }

function handleCoverSuccess(response) {
  form.value.cover_url = response.url
}

async function submitResource () {
  const { title, description, full_description, cover_url } = form.value
  if (!title || !description || !full_description || !cover_url) {
    ElMessage.error('请完整填写标题、描述、详细介绍并上传封面'); return
  }

  try {
    // 先拎出要发的 payload（保持 ref 写法）
    const payload = {
      ...form.value,                         // 这里面已经包含 grade/subject/goal/difficulty
      author: nickname.value,                // 以昵称为准
      publisher: account.value || '匿名',
    }

    // 把可选项的空字符串统一成 null，避免后端收到 "" 
    if (!payload.grade)      payload.grade = null
    if (!payload.subject)    payload.subject = null
    if (!payload.goal)       payload.goal = null
    if (payload.difficulty === '' || payload.difficulty === undefined) {
      payload.difficulty = null
    } else {
      payload.difficulty = Number(payload.difficulty) || null
    }

    await axios.post('/api/resource/publish', payload)

    ElMessage.success('资源发布成功！')
    showPublishForm.value = false
    await fetchResources()
  } catch (e) {
    console.error('发布失败', e)
    ElMessage.error('资源发布失败，请稍后再试')
  }
}


/* ====== 点赞/收藏（toggle） ====== */
async function toggleLike(item) {
  if (!account.value) return ElMessage.error('未登录，缺少账号信息')
  const id = item.id
  const cancelling = hasLiked(id)

  // 乐观更新
  if (cancelling) {
    likedResources.value.delete(id)
    item.like_count = Math.max((item.like_count || 0) - 1, 0)
  } else {
    likedResources.value.add(id)
    item.like_count = (item.like_count || 0) + 1
  }
  localStorage.setItem('likedResources', JSON.stringify([...likedResources.value]))

  try {
    await axios.post(`/api/resource/like/${id}`, { account: account.value },
      { headers: { 'Content-Type': 'application/json' } })
  } catch (e) {
    // 失败回滚
    if (cancelling) {
      likedResources.value.add(id)
      item.like_count = (item.like_count || 0) + 1
    } else {
      likedResources.value.delete(id)
      item.like_count = Math.max((item.like_count || 0) - 1, 0)
    }
    localStorage.setItem('likedResources', JSON.stringify([...likedResources.value]))
    ElMessage.error('点赞失败，请稍后再试')
  }
}

async function onFavorite(item) {
  if (!account.value) return ElMessage.error('未登录，缺少账号信息')
  const id = item.id
  const cancelling = isFavorited(id)

  // 乐观更新
  if (cancelling) {
    favoriteResources.value.delete(id)
    item.favorite_count = Math.max((item.favorite_count || 0) - 1, 0)
  } else {
    favoriteResources.value.add(id)
    item.favorite_count = (item.favorite_count || 0) + 1
  }
  localStorage.setItem('favoriteResources', JSON.stringify([...favoriteResources.value]))

  try {
    const { data } = await axios.post(`/api/resource/favorite/${id}`, { account: account.value },
      { headers: { 'Content-Type': 'application/json' } })
    // 以服务端为准
    const serverFav = !!data.favorited
    if (serverFav !== !cancelling) {
      if (serverFav) {
        favoriteResources.value.add(id)
        item.favorite_count = (item.favorite_count || 0) + 1
      } else {
        favoriteResources.value.delete(id)
        item.favorite_count = Math.max((item.favorite_count || 0) - 1, 0)
      }
      localStorage.setItem('favoriteResources', JSON.stringify([...favoriteResources.value]))
    }
  } catch (e) {
    // 失败回滚
    if (cancelling) {
      favoriteResources.value.add(id)
      item.favorite_count = (item.favorite_count || 0) + 1
    } else {
      favoriteResources.value.delete(id)
      item.favorite_count = Math.max((item.favorite_count || 0) - 1, 0)
    }
    localStorage.setItem('favoriteResources', JSON.stringify([...favoriteResources.value]))
    ElMessage.error('收藏失败，请稍后再试')
  }
}

/* ====== 分页 ====== */
const pageSize = 6
const currentPage = ref(1)
const totalPages = computed(() => Math.ceil(resources.value.length / pageSize))
const pagedResources = computed(() =>
  resources.value.slice((currentPage.value - 1) * pageSize, currentPage.value * pageSize)
)
function prevPage() { if (currentPage.value > 1) currentPage.value-- }
function nextPage() { if (currentPage.value < totalPages.value) currentPage.value++ }

watch(resources, () => {
  if (currentPage.value > totalPages.value) currentPage.value = totalPages.value || 1
})

/* ====== 工具 ====== */
function formatDate(s) {
  if (!s) return '未知时间'
  return new Date(s).toLocaleString()
}

//推荐相关
async function loadRecommend () {
  recLoading.value = true
  try {
    const curr = (recommend.value || []).map(r => r.id)

    // ① 只用最近 B 批作为互斥窗口
    const histAll = loadHistoryIds()
    const histWindow = histAll.slice(-(EXCLUDE_BATCHES * RECO_SIZE))
    let exclude = Array.from(new Set([...histWindow, ...curr]))

    // ② 第一次请求（严格互斥）
    let rows = await fetchRecommendOnce(exclude)

    // ③ 不足时逐步放宽（防止空白）
    if (rows.length < RECO_SIZE - 2) {
      // 放宽到最近 (B-1) 批
      exclude = exclude.slice(-((EXCLUDE_BATCHES - 1) * RECO_SIZE))
      rows = await fetchRecommendOnce(exclude)
    }
    if (rows.length < RECO_SIZE - 2) {
      // 最后一次：只排除当前批，允许出现更早看过的内容
      rows = await fetchRecommendOnce(curr)
    }

    recommend.value = rows

    // ④ 更新历史，只记录“窗口+本批”，避免无限增长
    saveHistoryIds([...histAll, ...rows.map(r => r.id)])

    await nextTick()
    setupExposureObserver()
  } catch (e) {
    console.warn('recommend 请求失败:', e)
  } finally {
    recLoading.value = false
  }
}

function carScroll(dir) {
  carRef.value?.scrollBy({ left: dir * 320, behavior: 'smooth' })
}

// 可选：曝光一次性上报
function setupExposureObserver () {
  if (io) io.disconnect()
  io = new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (!en.isIntersecting) return
      const id = en.target?.dataset?.id
      if (!id || exposed.has(id)) return
      exposed.add(id)
      // 按你的后端路由改；示例：/api/event/track 统一埋点
      axios.post('/api/event/track', {
        account: localStorage.getItem('account_number') || '',
        resource_id: Number(id),
        event_type: 'expose',
        event_value: 1
      }).catch(() => {})
      io.unobserve(en.target)
    })
  }, { rootMargin: '0px 0px -10% 0px' })

document.querySelectorAll('.rec-observe').forEach(el => io.observe(el))

}


onMounted(() => {
  loadRecommend()
})


</script>

<style scoped>
.main-content { flex: 1; padding: 1rem 2.5rem 2rem 2.5rem; overflow-y: auto; display: flex; flex-direction: column; justify-content: flex-start; }
 .page-wrapper {
  display: flex;
  height: 100vh;
  width: 100vw;
  background: linear-gradient(to right bottom, #6a11cb, #2575fc);
  justify-content: center;
}
.top-header { margin: 0; padding: 0; padding-top: 1.5rem; padding-left: 0.5rem; text-align: center; }
.share-title { font-size: 2.4rem; font-weight: bold; color: white; margin-bottom: 0.4rem; }
.share-subtitle { font-size: 1rem; font-weight: bold; color: rgba(255, 255, 255, 0.7); margin-bottom: 1.5rem; }
.card-grid { display: grid; grid-template-columns: repeat(6, 1fr); gap: 6.5rem; justify-content: center; }
.card { position: relative; width: 260px; background: white; border-radius: 12px; box-shadow: 0 6px 18px rgba(0, 0, 0, 0.08); transition: transform 0.2s ease; display: flex; flex-direction: column; overflow: hidden; color: #333; }
.card:hover { transform: translateY(-4px); }
.card-cover { width: 100%; height: 150px; object-fit: contain; background: #f0f0f0; }
.card-content { padding: 1rem; flex: 1; }
.card-title { font-weight: 600; font-size: 1rem; margin-bottom: 4px; }
.card-author { font-size: 13px; color: #666; margin-bottom: 6px; }
.card-desc { font-size: 13px; color: #444; line-height: 1.4; height: 2.8em; overflow: hidden; text-overflow: ellipsis; }
.card-button { background-color: #2575fc; color: white; border: none; border-radius: 6px; padding: 8px 16px; margin: 0 1rem 1rem; font-weight: bold; cursor: pointer; transition: all 0.2s ease; }
.card-button:hover { background-color: #1a5de0; }
.modal-overlay { position: fixed; top: 0; left: 0; width: 100%; height: 100%; backdrop-filter: blur(4px); background-color: rgba(0, 0, 0, 0.4); display: flex; justify-content: center; align-items: center; z-index: 999; }
.modal-window { background: white; border-radius: 10px; padding: 2rem; width: 400px; max-width: 90%; box-shadow: 0 12px 24px rgba(0, 0, 0, 0.2); position: relative; text-align: left; animation: fadeIn 0.3s ease; }
.modal-cover { width: 100%; height: 180px; object-fit: contain; margin-bottom: 1rem; background: #f8f8f8; border-radius: 8px; }
.close-btn { position: absolute; top: 10px; right: 14px; background: transparent; border: none; font-size: 24px; cursor: pointer; color: #666; }
.close-btn:hover { color: #000; }
.modal-window p { font-size: 15px; line-height: 1.6; color: #444; }
.publish-btn { position: relative; padding: 10px 16px; background-color: #00c6ad; border: none; border-radius: 8px; color: white; font-weight: bold; cursor: pointer; }
.card-footer { display: flex; justify-content: space-between; align-items: center; padding: 0 1rem 1rem; }

.card-date { font-size: 12px; color: #999; margin-top: 6px; }
.view-count { position: absolute; bottom: 14px; right: 16px; font-size: 14px; color: #888; display: flex; align-items: center; gap: 4px; user-select: none; }
.header-actions { position: absolute; top: 1rem; right: 2rem; display: flex; gap: 1rem; }
.btn-group { position: absolute; align-self: flex-end; margin-bottom: 1rem; margin-right: 2rem; display: flex; gap: 1rem; }
.my-btn { background-color: #4263eb; color: white; padding: 10px 16px; border-radius: 8px; font-weight: bold; text-decoration: none; display: inline-block; transition: background-color 0.2s; }
.my-btn:hover { background-color: #274bdb; }
/* ❤ 现有样式保留 */
.like-icon {
  position: absolute;
  bottom: 2px;
  right: 2px;
  background: none;
  border: none;
  cursor: pointer;
  font-size: 18px;
  color: #3662f4;          /* 蓝色 */
  display: flex;
  align-items: center;
  gap: 4px;
  transition: transform 0.2s ease;
}
.like-icon:hover { transform: scale(1.2); }
.liked { color: #c2185b; } /* 点赞后变红 */

.like-count, .fav-count { font-size: 12px; }

.fav-btn {
  position: absolute;
  bottom: 2px;
  right: 50px;
  background: none;
  border: none;
  cursor: pointer;
  font-size: 18px;
  color: #3662f4; /* 初始蓝色 */
  display: flex;
  align-items: center;
  gap: 4px;
  transition: transform 0.2s ease, color 0.2s ease;
}

.fav-btn:hover { transform: scale(1.2); }

/* 已收藏状态：黄色 */
.fav-btn.active { color: #f2b01e; }

/* 计数字体稍微小一点 */
.fav-count { font-size: 12px; }


.meta { display:flex; gap:8px; margin-top:8px; }

.rec-section { margin-bottom: 28px; }
.rec-header { display:flex; align-items:center; justify-content:space-between; margin-bottom: 12px; }
.rec-header h3 { color:#fff; font-size:20px; font-weight:700; }
.rec-refresh {
  border:none; padding:8px 12px; border-radius:8px; cursor:pointer;
  background:#4263eb; color:#fff; font-weight:600;
}
.rec-refresh:disabled { opacity:.6; cursor:not-allowed; }

.rec-grid {
  display:grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 20px;
}
@media (max-width: 1200px) { .rec-grid { grid-template-columns: repeat(3, 1fr); } }
@media (max-width: 840px)  { .rec-grid { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 520px)  { .rec-grid { grid-template-columns: 1fr; } }

.rec-skeleton { display:grid; grid-template-columns: repeat(4, 1fr); gap:20px; }
.rec-skel-card {
  height: 220px; border-radius: 12px; background: linear-gradient(90deg,#eee,#f6f6f6,#eee);
  animation: shine 1.2s linear infinite; 
}
@keyframes shine {
  0% { background-position: -200px 0; }
  100% { background-position: calc(200px + 100%) 0; }
}

/* === 推荐区：Spotlight + Carousel === */
.rec-spotlight{
  display:grid;
  grid-template-columns:1fr 1fr;
  gap:24px;
  margin-bottom: 28px;
  
}
@media (max-width: 1100px){ .rec-spotlight{ grid-template-columns: 1fr; } }

.spotlight-card{
  position:relative; border-radius:20px; overflow:hidden; min-height:300px;
  background:linear-gradient(180deg,#111827,#0b1220);
  box-shadow:0 0 0 1.5px rgba(99,102,241,.35), 0 12px 30px rgba(0,0,0,.25);
}
.spotlight-cover{
  position:absolute; inset:0; width:100%; height:100%; object-fit:cover;
  filter:brightness(.88);
}
.spotlight-info{
  position:relative; z-index:1; margin:22px; padding:18px;
  width:min(620px,92%);
  border-radius:16px;
  backdrop-filter: blur(8px);
  background:linear-gradient(180deg,rgba(0,0,0,.28),rgba(0,0,0,.18));
}
.spotlight-badge{
  display:inline-block; padding:4px 10px; border-radius:999px; font-size:12px;
  color:#fff; background:linear-gradient(90deg,#7c3aed,#06b6d4);
}
.spotlight-title{ color:#fff; margin:10px 0 6px; font-size:22px; font-weight:800; line-height:1.25 }
.spotlight-author{ color:#e5e7eb; font-size:13px; margin-bottom:6px; opacity:.9 }
.spotlight-desc{ color:#dce2f9; font-size:13px; line-height:1.6; max-height:3.2em; overflow:hidden }

.spotlight-actions{ display:flex; align-items:center; gap:12px; margin-top:10px }
.spotlight-cta{
  padding:8px 14px; border:0; border-radius:10px; color:#0b1220; font-weight:700;
  background:#a5b4fc; cursor:pointer;
}
.spotlight-cta:hover{ filter:brightness(1.05) }
.spotlight-social{ display:flex; gap:10px; align-items:center }
.spotlight-date{ color:#cbd5e1; font-size:12px; margin-top:8px }

/* 走马灯 */
.rec-carousel{ position:relative }
.car-track{
  display:grid; grid-auto-flow:column; grid-auto-columns: 280px;
  gap:14px; overflow-x:auto; padding:4px;
  scroll-snap-type:x mandatory; -webkit-overflow-scrolling:touch;
}
.car-card{
  position:relative; scroll-snap-align:start; border-radius:14px; background:#fff;
  overflow:hidden; cursor:pointer;
  box-shadow:0 6px 18px rgba(0,0,0,.08); transition:.2s;
}
.car-card:hover{ transform:translateY(-2px) }
.car-card img{ width:100%; height:150px; object-fit:cover; background:#f2f3f5 }
.car-meta{ padding:10px }
.car-meta h4{
  font-size:14px; font-weight:700; margin:0 0 4px; color:#111827;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
}
.car-meta p{ font-size:12px; color:#6b7280; height:2.5em; overflow:hidden }

.car-footer{
  display:flex; align-items:center; justify-content:space-between;
  padding: 6px 10px 10px; gap:8px;
}
.car-footer .fav-btn,
.car-footer .like-icon{ position: static; } /* 重置你原来 absolute 的按钮，走马灯里用行内布局 */
.car-footer .card-date{ margin:0; font-size:12px; color:#9aa0a6 }

/* 左右按钮 */
.car-btn{
  position:absolute; top:50%; transform:translateY(-50%);
  width:34px; height:34px; border-radius:10px; border:0;
  background:rgba(255,255,255,.9); box-shadow:0 6px 16px rgba(0,0,0,.15);
  cursor:pointer; font-size:18px; font-weight:900;
}
.car-btn.left{ left:-6px } .car-btn.right{ right:-6px }


/* 推荐区外围容器 */
.rec-wrapper {
  padding: 20px 24px;
  border-radius: 20px;
  background: rgba(255, 255, 255, 0.08); /* 半透明白底 */
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2); /* 阴影突出 */
  backdrop-filter: blur(12px); /* 背景模糊玻璃感 */
  margin-bottom: 32px;
  border: 1px solid rgba(255, 255, 255, 0.15); /* 边框让层次更清晰 */
  
}

/* 保证内部布局不被外层影响 */
.rec-wrapper .rec-section {
  margin: 0;
}

/* 副卡走马灯容器 */
.rec-carousel {
  position: relative;
  display: grid;
  grid-template-columns: 40px 1fr 40px; /* 左箭头 | 视口 | 右箭头 */
  align-items: center;
  gap: 8px;
  margin-top: 8px;
}

/* 视口与轨道 */
.rec-viewport {
  overflow: hidden;
  border-radius: 12px;
}
.rec-track {
  display: flex;
  transition: transform .35s ease;
  will-change: transform;
}

/* 每一屏（2张卡） */
.rec-page {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  min-width: 100%;
  padding: 8px;
}



/* 推荐外层容器你已经有了，这里只补副卡滑动需要的样式 */
.rec-aside {
  display: flex;
  align-items: center;
  gap: 10px;
  
}

.aside-nav {
  border: none;
  width: 32px;
  height: 32px;
  border-radius: 999px;
  background: rgba(255,255,255,.15);
  color: #fff;
  cursor: pointer;
  transition: .2s;
}
.aside-nav:disabled { opacity: .4; cursor: not-allowed; }

.aside-window {
  overflow: hidden;
  flex: 1;
}

.aside-track {
  display: flex;
  transition: transform .35s ease;
  will-change: transform;
}

/* 每一页占据窗口的 100% 宽度；页内两列卡片 */
.aside-page {
  flex: 0 0 100%;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 24px;
 
}

/* 复用你的小卡风格（可按需调整） */
.rec-card.small {
  position: relative;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 6px 18px rgba(0,0,0,.08);
  overflow: hidden;
  color: #333;
}
.rec-card.small .card-cover {
  width: 100%;
  height: 110px;
  object-fit: contain;
  background: #f0f0f0;
}
.rec-card.small .card-content { padding: .75rem .9rem; }
.rec-card.small .card-title { font-size: 15px; font-weight: 600; margin: 0 0 4px; }
.rec-card.small .card-author { font-size: 12px; color: #666; margin: 0 0 6px; }
.rec-card.small .card-desc { font-size: 12px; color: #444; line-height: 1.5; height: 2.9em; overflow: hidden; }

.rec-card.small .card-button {
  margin: 0 .9rem .75rem;
  background: #2575fc;
  color: #fff; border: 0; border-radius: 6px; padding: 6px 10px;
  font-weight: 600; cursor: pointer;
}

.rec-card.small .card-footer {
  display: flex; align-items: center; justify-content: space-between;
  padding: 0 .9rem .9rem;
}



/* === 新增：换一批按钮的简洁加载动画 === */
.loading-inline { display:inline-flex; gap:4px; align-items:center; vertical-align: middle; }
.loading-inline i { width:6px; height:6px; border-radius:50%; background:#fff; display:block; animation: recdots 1s infinite ease-in-out; }
.loading-inline i:nth-child(2){ animation-delay:.15s }
.loading-inline i:nth-child(3){ animation-delay:.3s }
@keyframes recdots { 0%,80%,100%{ transform: scale(0.6); opacity:.6 } 40%{ transform: scale(1); opacity:1 } }

/* ===== 副卡悬停放大：兼容 .rec-card.small 与 .side-card 两种命名 ===== */
/* ================= 副卡：主卡同款视觉 ================= */

/* 容器：相对定位 + 圆角 + 阴影 */
.rec-card.small{
  position: relative;
  border-radius: 20px;
  width: 450px; 
  overflow: hidden;
  min-height: 280px;                 
  background: linear-gradient(180deg,#111827,#0b1220);
  box-shadow: 0 1px 5px rgba(99,102,241,.35), 0 8px 20px rgba(0,0,0,.25);
  transition: transform .18s ease, box-shadow .18s ease;
  cursor: pointer;
  justify-content: center;      /* 核心：把内部副卡整体居中 */
}
.rec-card.small:hover{
  transform: translateY(-2px);
  box-shadow: 0 12px 28px rgba(0,0,0,.28);
}

/* 封面图：绝对定位铺满（关键），只放大图片不放大卡片 */
.rec-card.small .card-cover{
  position: absolute !important;
  inset: 0 !important;
  width: 100% !important;
  height: 100% !important;
  object-fit: cover !important;
  filter: brightness(.9);
  transform: scale(1);
  transition: transform .45s ease, filter .45s ease;
  z-index: 1;
}
.rec-card.small:hover .card-cover{
  transform: scale(1.035);
  filter: brightness(1);
}

/* 玻璃磨砂信息层：用你已有的 .card-content 充当 */
.rec-card.small .card-content{
  position: absolute;
  left: 16px; right: 16px; bottom: 62px; /* 预留给底部计数条的高度 */
  padding: 12px 14px;
  border-radius: 16px;
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  background: linear-gradient(180deg, rgba(0,0,0,.34), rgba(0,0,0,.18));
  border: 1px solid rgba(255,255,255,.12);
  color: #fff;
  z-index: 3;                         /* 文字永远在图之上 */
  box-shadow: inset 0 1px 0 rgba(255,255,255,.06);
}

/* 标题/作者/摘要（沿用你现有的 class） */
.rec-card.small .card-title{
  color:#fff; font-size:16px; font-weight:800; line-height:1.25; margin:0 0 6px;
}
.rec-card.small .card-author{
  color:#e5e7eb; font-size:12px; margin-bottom:4px; opacity:.9;
}
.rec-card.small .card-desc{
  color:#d1d5db; font-size:13px; line-height:1.5;
   -webkit-box-orient:vertical; overflow:hidden;
}

/* 底部计数条：保留你原来的 .card-footer（无需改模板），做成半透明底栏 */
.rec-card.small .card-footer{
  position: absolute;
  left: 0; right: 0; bottom: 0;
  height: 40px;
  padding: 0 16px;
  display:flex; align-items:center; justify-content:space-between;
  background: linear-gradient(180deg, rgba(255, 250, 250, 1), rgba(255, 255, 255, 1));
  z-index: 2;
  border-top: 1px solid rgba(255,255,255,.08);
}


/* 发布时间文本（放在计数条内右侧/或你保留原位置） */
.rec-card.small .card-date{
  color:#999; font-size:12px; margin-left:12px;
}

/* 防止操作按钮触发整卡点击（你模板里已有 .stop，这里兜底） */
.rec-card.small .fav-btn,
.rec-card.small .like-icon{ pointer-events:auto; z-index:4; }

/* 让文字与操作都不被图片遮挡 */
.rec-card.small::after{
  content:"";
  position:absolute; inset:0;
  pointer-events:none; z-index:2; /* 渐变层如需可在此添加 */
}





</style>
