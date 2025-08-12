<template>
  <div style="display: flex; padding: 20px">
    <div style="flex: 4; margin-right: 20px">
      <div ref="canvasWrapper" style="border: 1px solid gray; overflow: hidden; display: flex; align-items: center; justify-content: center; width: 100%; max-width: 1600px; max-height: 1200px;">
        <canvas id="annotation-canvas"></canvas>
      </div>
      <div style="margin-top: 16px; display: flex; align-items: center; gap: 16px; flex-wrap: wrap">
        <button @click="prevImage" :disabled="currentImageIndex === 0">上一张</button>
        <button @click="nextImage" :disabled="currentImageIndex >= imageList.length - 1">下一张</button>
        <button @click="saveTemplate">保存标注</button>
        <button @click="goBack">返回</button>
        <span>当前第 {{ imageList.length === 0 ? 0 : currentImageIndex + 1 }} / {{ imageList.length }} 页</span>
      </div>
    </div>
    <div style="flex: 1.2; background: #f8f8f8; padding: 16px; border: 1px solid #ccc; border-radius: 8px; max-height: 900px; overflow-y: auto;">
      <h3 style="margin-bottom: 18px; font-size: 18px">=========【框选日志】=========</h3>
      <div v-for="(msg, index) in logs" :key="index" style="margin-bottom: 8px; font-size: 15px; white-space: pre-line;">{{ msg }}</div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import { fabric } from 'fabric'

const route = useRoute()
const router = useRouter()
const folderName = route.params.folder
const canvas = ref(null)
const currentImageIndex = ref(0)
const imageList = ref([])
const logs = ref([])
const regionData = ref({})
const imageScales = ref({})

const baseUrl = 'http://localhost:5000/static/resources'
let isDrawing = false
let startX = 0, startY = 0
let rect = null

onMounted(async () => {
  canvas.value = new fabric.Canvas('annotation-canvas', {
    selection: false
  })
  canvas.value.on('mouse:down', handleMouseDown)
  canvas.value.on('mouse:move', handleMouseMove)
  canvas.value.on('mouse:up', handleMouseUp)
  await fetchImageList()
})

async function fetchImageList() {
  try {
    const res = await axios.get(`http://localhost:5000/api/teacher_images?folder=${folderName}`)
    imageList.value = res.data
    loadCurrentImage()
  } catch (err) {
    console.error(err)
    logs.value.push('❌ 获取试卷图片失败')
  }
}

function loadCurrentImage() {
  if (!canvas.value || imageList.value.length === 0) return
  canvas.value.clear()
  const imgPath = imageList.value[currentImageIndex.value]
  const fullUrl = `${baseUrl}/${folderName}/teacher_images/${imgPath}`
  const img = new Image()
  img.onload = () => {
    const maxWidth = 1200
    const maxHeight = 900
    const scale = Math.min(maxWidth / img.width, maxHeight / img.height)
    const scaledWidth = img.width * scale
    const scaledHeight = img.height * scale
    canvas.value.setWidth(scaledWidth)
    canvas.value.setHeight(scaledHeight)
    fabric.Image.fromURL(fullUrl, (fabricImg) => {
      fabricImg.set({ scaleX: scale, scaleY: scale, originX: 'left', originY: 'top' })
      canvas.value.setBackgroundImage(fabricImg, canvas.value.renderAll.bind(canvas.value))
    })
    imageScales.value[currentImageIndex.value] = scale
  }
  img.src = fullUrl
}

function prevImage() {
  if (currentImageIndex.value > 0) {
    currentImageIndex.value--
    loadCurrentImage()
  }
}

function nextImage() {
  if (currentImageIndex.value < imageList.value.length - 1) {
    currentImageIndex.value++
    loadCurrentImage()
  }
}

function saveTemplate() {
  const allRegions = []
  for (const [pageIndex, regionList] of Object.entries(regionData.value)) {
    regionList.forEach(region => {
      allRegions.push({
        question_id: region.question_id,
        question_type: '',
        page_index: parseInt(pageIndex) + 1,
        x: Math.round(region.left),
        y: Math.round(region.top),
        width: Math.round(region.width),
        height: Math.round(region.height)
      })
    })
  }

  const jsonPayload = {
    template_id: `template_${folderName}`,
    template_name: folderName,
    create_time: new Date().toLocaleString('zh-CN'),
    question_regions: allRegions
  }

  axios.post(`http://localhost:5000/api/save_template`, {
    folder: folderName,
    filename: 'exam_template.json',
    data: jsonPayload
  })
      .then(() => {
        logs.value.push('✅ 模板成功保存到 template 文件夹')
        logs.value.push('✅ 可点击【返回】继续后续操作')
      })
      .catch(err => {
        console.error(err)
        logs.value.push('❌ 模板保存失败')
      })
}

function goBack() {
  window.close()
}

function handleMouseDown(opt) {
  const pointer = canvas.value.getPointer(opt.e)
  isDrawing = true
  startX = pointer.x
  startY = pointer.y
  rect = new fabric.Rect({ left: startX, top: startY, width: 0, height: 0, stroke: 'green', fill: 'transparent', strokeWidth: 2, selectable: false, hasControls: false, hasBorders: false })
  canvas.value.add(rect)
}

function handleMouseMove(opt) {
  if (!isDrawing || !rect) return
  const pointer = canvas.value.getPointer(opt.e)
  rect.set({ width: pointer.x - startX, height: pointer.y - startY })
  canvas.value.renderAll()
}

function handleMouseUp(opt) {
  if (!isDrawing) return
  isDrawing = false
  const questionId = prompt('请输入题号')
  if (!questionId || !/^[\w\d\-]+$/.test(questionId)) {
    canvas.value.remove(rect)
    return
  }
  canvas.value.remove(rect)
  const newRect = new fabric.Rect({ left: 0, top: 0, width: rect.width, height: rect.height, stroke: 'green', fill: 'transparent', strokeWidth: 2 })
  const label = new fabric.Text(questionId, { left: 5, top: 5, fontSize: 16, fill: 'green', fontWeight: 'bold', backgroundColor: 'white' })
  const group = new fabric.Group([newRect, label], { left: rect.left, top: rect.top, selectable: false })
  canvas.value.add(group)
  canvas.value.renderAll()
  const scale = imageScales.value[currentImageIndex.value] || 1
  if (!regionData.value[currentImageIndex.value]) regionData.value[currentImageIndex.value] = []
  regionData.value[currentImageIndex.value].push({ question_id: questionId, left: group.left / scale, top: group.top / scale, width: newRect.width / scale, height: newRect.height / scale })
  logs.value.push(`✅ 已添加题目区域：${questionId}，页码 ${currentImageIndex.value + 1}，坐标 ${Math.round(group.left / scale)}, ${Math.round(group.top / scale)}，长宽 ${Math.round(newRect.width / scale)}, ${Math.round(newRect.height / scale)}`)
}
</script>
