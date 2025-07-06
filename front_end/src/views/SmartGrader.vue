<template>
  <div class="page-wrapper">
    <Sidebar activeItem="我的工作台" />
    <main class="main-content">
      <div class="disk-container">
        <router-link to="/workbench" tag="button" class="workbench-button no-underline">
          <i class="fas fa-upload"></i> 返回工作台
        </router-link>

        <div style="display: flex; padding: 20px">
          <div style="flex: 4; margin-right: 20px">
            <div style="margin-bottom: 16px">
              <select v-model="selectedFolder">
                <option disabled value="">请选择试卷文件夹</option>
                <option v-for="folder in folders" :key="folder" :value="folder">{{ folder }}</option>
              </select>
              <button @click="refreshTemplateStatus" :disabled="!selectedFolder">🔄 刷新状态</button>
              <button @click="goToAnnotator" :disabled="!selectedFolder">✏️ 标注题目区域</button>
            </div>

            <div style="width: 900px; height: 600px; border: 1px solid #ccc; display: flex; align-items: center; justify-content: center; background: white;">
              <img
                  v-if="previewImages.length > 0"
                  :src="previewImages[currentPage]"
                  style="max-width: 100%; max-height: 100%; object-fit: contain;"
              />
              <span v-else style="color: #888">请先选择一个包含教师试卷图片的文件夹。</span>
            </div>

            <div style="margin-top: 10px">
              <button @click="prevPage" :disabled="currentPage === 0 || previewImages.length === 0">上一页</button>
              <button @click="nextPage" :disabled="currentPage >= previewImages.length - 1 || previewImages.length === 0">下一页</button>
              <span v-if="previewImages.length > 0">第 {{ currentPage + 1 }} / {{ previewImages.length }} 页</span>
              <span v-else>暂无试卷图片</span>
            </div>

            <div style="margin-top: 20px">
              <button @click="startStudentAnalysis" :disabled="!templateExists">开始分析学生试卷</button>
              <button @click="generateStudentReports" :disabled="!templateExists">生成所有学生报告</button>
              <button @click="generateClassReport" :disabled="!templateExists">生成全班报告</button>
              <button @click="downloadStudentReports" :disabled="!templateExists" class="orange-button">下载学生报告</button>
              <button @click="downloadClassReport" :disabled="!templateExists" class="orange-button">下载全班报告</button>
            </div>
          </div>

          <div style="flex: 2; background: #f8f8f8; padding: 16px; border: 1px solid #ccc; border-radius: 8px; max-height: 900px; overflow-y: auto">
            <h3 style="margin-bottom: 12px; font-size: 18px">日志输出</h3>
            <div v-for="(msg, index) in logs" :key="index" style="margin-bottom: 8px; font-size: 15px; white-space: pre-line">{{ msg }}</div>
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup>
import Sidebar from '@/components/Sidebar.vue'
import { ref, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'

const router = useRouter()
const folders = ref([])
const selectedFolder = ref('')
const previewImages = ref([])
const currentPage = ref(0)
const templateExists = ref(false)
const logs = ref([])
const baseUrl = 'http://localhost:5000/static/resources'

onMounted(async () => {
  await fetchFolders()
})

async function fetchFolders() {
  try {
    const res = await axios.get('http://localhost:5000/api/list_exam_folders')
    folders.value = res.data
  } catch (err) {
    console.error(err)
    logs.value.push('❌ 获取试卷文件夹列表失败，可能不是标准的试卷存放格式')
  }
}

watch(selectedFolder, async () => {
  await loadPreview()
})

async function refreshTemplateStatus() {
  try {
    const folder = selectedFolder.value
    const check = await axios.get(`http://localhost:5000/api/template_exists?folder=${folder}`)
    templateExists.value = check.data.exists
    if (templateExists.value) {
      logs.value.push(`✅ 已检测到 "${folder}" 下存在 exam_template.json`)
    } else {
      logs.value.push(`⚠️ 当前 "${folder}" 未检测到模板文件，请先进行标注题目操作`)
    }
  } catch (err) {
    console.error(err)
    logs.value.push('❌ 刷新模板状态获取失败')
  }
}

async function loadPreview() {
  try {
    const folder = selectedFolder.value
    const res = await axios.get(`http://localhost:5000/api/teacher_images?folder=${folder}`)
    previewImages.value = res.data.map(img => `${baseUrl}/${folder}/teacher_images/${img}`)
    currentPage.value = 0
    await refreshTemplateStatus()
  } catch (err) {
    console.error(err)
    logs.value.push('❌ 加载试卷预览失败，可能不是标准的试卷存放格式')
    previewImages.value = []
    templateExists.value = false
  }
}

function goToAnnotator() {
  if (selectedFolder.value) {
    window.open(`/annotate/${selectedFolder.value}`, '_blank')
  }
}

function prevPage() {
  if (currentPage.value > 0) currentPage.value--
}
function nextPage() {
  if (currentPage.value < previewImages.value.length - 1) currentPage.value++
}

async function startStudentAnalysis() {
  if (!selectedFolder.value) {
    logs.value.push('⚠️ 未选择试卷文件夹')
    return
  }

  const folder = selectedFolder.value
  logs.value.push(`📘 正在开始学生试卷分析：${folder} ...`)

  const eventSource = new EventSource(`http://localhost:5000/api/analyze_stream?folder=${folder}`)
  eventSource.onmessage = (event) => {
    const message = event.data
    logs.value.push(message)
    if (message.includes('分析完毕')) {
      eventSource.close()
      logs.value.push('🎉 学生试卷分析流程已完成！')
    }
  }
  eventSource.onerror = () => {
    if (eventSource.readyState !== EventSource.CLOSED) {
      logs.value.push('⚠️ 分析已完成，请检查生成结果')
    }
    eventSource.close()
  }
}

function generateStudentReports() {
  if (!selectedFolder.value) {
    logs.value.push('⚠️ 未选择试卷文件夹')
    return
  }
  const folder = selectedFolder.value
  logs.value.push(`📘 正在生成学生个性化报告：${folder}`)
  const eventSource = new EventSource(`http://localhost:5000/api/generate_student_reports_sse?folder=${folder}`)
  eventSource.onmessage = (event) => {
    const message = event.data
    logs.value.push(message)
    if (message.includes('已生成完毕')) {
      eventSource.close()
    }
  }
  eventSource.onerror = () => {
    if (eventSource.readyState !== EventSource.CLOSED) {
      logs.value.push('❌ 生成学生报告 SSE 连接中断')
    }
    eventSource.close()
  }
}

function generateClassReport() {
  if (!selectedFolder.value) {
    logs.value.push('⚠️ 未选择试卷文件夹')
    return
  }
  const folder = selectedFolder.value
  logs.value.push(`📘 正在生成全班总结报告：${folder}`)
  const eventSource = new EventSource(`http://localhost:5000/api/generate_class_report_sse?folder=${folder}`)
  eventSource.onmessage = (event) => {
    const message = event.data
    logs.value.push(message)
    if (message.includes('总结报告生成完成')) {
      eventSource.close()
    }
  }
  eventSource.onerror = () => {
    if (eventSource.readyState !== EventSource.CLOSED) {
      logs.value.push('❌ 生成全班报告 SSE 连接中断')
    }
    eventSource.close()
  }
}

function downloadStudentReports() {
  if (!selectedFolder.value) return
  const folder = selectedFolder.value
  window.open(`http://localhost:5000/api/download_student_reports?folder=${folder}`, '_blank')
}

function downloadClassReport() {
  if (!selectedFolder.value) return
  const folder = selectedFolder.value
  window.open(`http://localhost:5000/api/download_class_report?folder=${folder}`, '_blank')
}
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
  margin: 20px;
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
  text-decoration: none;
}

select {
  padding: 8px;
  margin-right: 12px;
  border-radius: 4px;
}
button {
  padding: 8px 12px;
  margin-right: 8px;
  border-radius: 4px;
  background: #007bff;
  color: white;
  border: none;
  cursor: pointer;
}
button:disabled {
  background: #ccc;
  cursor: not-allowed;
}

.orange-button {
  background: #ff5900;
}

.orange-button:disabled {
  background: #ccc;
  cursor: not-allowed;
}
</style>
