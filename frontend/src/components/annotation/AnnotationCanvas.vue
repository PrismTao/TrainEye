<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import type { YoloAnnotation } from '@/api/modules/annotation'

const props = defineProps<{
  imageUrl: string
  annotations: YoloAnnotation[]
  classes: string[]
  currentClassId: number
}>()

const emit = defineEmits<{
  (e: 'update:annotations', v: YoloAnnotation[]): void
}>()

const canvasRef = ref<HTMLCanvasElement>()
const containerRef = ref<HTMLDivElement>()

const PALETTE = ['#409eff', '#f56c6c', '#67c23a', '#e6a23c', '#909399', '#9c27b0', '#00bcd4', '#ff5722', '#8bc34a', '#ff9800']

let image: HTMLImageElement | null = null
let drawing = false
let startPoint: { x: number; y: number } | null = null
let currentRect: { x: number; y: number; width: number; height: number; class_id: number } | null = null
let selectedIndex = -1
let dragState: { index: number; offsetX: number; offsetY: number } | null = null

function canvasSize() {
  const canvas = canvasRef.value
  return { width: canvas?.width ?? 0, height: canvas?.height ?? 0 }
}

function yoloToCanvas(ann: YoloAnnotation) {
  const { width, height } = canvasSize()
  return {
    x: ann.x_center * width - (ann.width * width) / 2,
    y: ann.y_center * height - (ann.height * height) / 2,
    width: ann.width * width,
    height: ann.height * height,
    class_id: ann.class_id,
  }
}

function canvasToYolo(rect: { x: number; y: number; width: number; height: number; class_id: number }): YoloAnnotation {
  const { width, height } = canvasSize()
  return {
    class_id: rect.class_id,
    x_center: Math.max(0, Math.min(1, (rect.x + rect.width / 2) / width)),
    y_center: Math.max(0, Math.min(1, (rect.y + rect.height / 2) / height)),
    width: Math.max(0, Math.min(1, rect.width / width)),
    height: Math.max(0, Math.min(1, rect.height / height)),
  }
}

function colorForClass(classId: number): string {
  return PALETTE[classId % PALETTE.length]
}

function redraw() {
  const canvas = canvasRef.value
  if (!canvas) return
  const ctx = canvas.getContext('2d')
  if (!ctx) return
  ctx.clearRect(0, 0, canvas.width, canvas.height)

  // 绘制图片背景
  if (image) {
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height)
  }

  props.annotations.forEach((ann, i) => {
    const r = yoloToCanvas(ann)
    const color = colorForClass(ann.class_id)
    ctx.strokeStyle = i === selectedIndex ? '#44ff44' : color
    ctx.lineWidth = i === selectedIndex ? 2.5 : 2
    ctx.strokeRect(r.x, r.y, r.width, r.height)

    const label = props.classes[ann.class_id] ?? `class_${ann.class_id}`
    ctx.fillStyle = i === selectedIndex ? '#44ff44' : color
    ctx.font = '12px sans-serif'
    const text = `${label} ${(ann.width * 100).toFixed(1)}%`
    const tw = ctx.measureText(text).width
    ctx.fillRect(r.x, Math.max(0, r.y - 16), tw + 8, 16)
    ctx.fillStyle = '#fff'
    ctx.fillText(text, r.x + 4, Math.max(12, r.y - 4))
  })

  if (currentRect) {
    const color = colorForClass(currentRect.class_id)
    ctx.strokeStyle = color
    ctx.lineWidth = 2
    ctx.setLineDash([6, 4])
    ctx.strokeRect(currentRect.x, currentRect.y, currentRect.width, currentRect.height)
    ctx.setLineDash([])
  }
}

function resizeCanvas() {
  const canvas = canvasRef.value
  const container = containerRef.value
  if (!canvas || !container || !image) return
  const scale = Math.min(container.clientWidth / image.naturalWidth, container.clientHeight / image.naturalHeight, 1)
  canvas.width = Math.max(1, Math.floor(image.naturalWidth * scale))
  canvas.height = Math.max(1, Math.floor(image.naturalHeight * scale))
  redraw()
}

function getPos(e: MouseEvent) {
  const canvas = canvasRef.value
  if (!canvas) return { x: 0, y: 0 }
  const rect = canvas.getBoundingClientRect()
  return { x: e.clientX - rect.left, y: e.clientY - rect.top }
}

function getAnnotationAt(x: number, y: number): number {
  for (let i = props.annotations.length - 1; i >= 0; i--) {
    const r = yoloToCanvas(props.annotations[i])
    if (x >= r.x && x <= r.x + r.width && y >= r.y && y <= r.y + r.height) return i
  }
  return -1
}

function onMouseDown(e: MouseEvent) {
  if (e.button !== 0) return
  const pos = getPos(e)
  const hit = getAnnotationAt(pos.x, pos.y)
  if (hit >= 0) {
    selectedIndex = hit
    const r = yoloToCanvas(props.annotations[hit])
    dragState = { index: hit, offsetX: pos.x - r.x, offsetY: pos.y - r.y }
    redraw()
    return
  }
  selectedIndex = -1
  drawing = true
  startPoint = pos
  currentRect = { x: pos.x, y: pos.y, width: 0, height: 0, class_id: props.currentClassId }
}

function onMouseMove(e: MouseEvent) {
  const pos = getPos(e)
  if (dragState) {
    const r = yoloToCanvas(props.annotations[dragState.index])
    r.x = pos.x - dragState.offsetX
    r.y = pos.y - dragState.offsetY
    const next = [...props.annotations]
    next[dragState.index] = canvasToYolo(r)
    emit('update:annotations', next)
    redraw()
    return
  }
  if (drawing && startPoint && currentRect) {
    currentRect.x = Math.min(startPoint.x, pos.x)
    currentRect.y = Math.min(startPoint.y, pos.y)
    currentRect.width = Math.abs(pos.x - startPoint.x)
    currentRect.height = Math.abs(pos.y - startPoint.y)
    redraw()
  }
}

function onMouseUp() {
  if (drawing && currentRect && currentRect.width > 2 && currentRect.height > 2) {
    const next = [...props.annotations, canvasToYolo(currentRect)]
    selectedIndex = next.length - 1
    emit('update:annotations', next)
  }
  drawing = false
  startPoint = null
  currentRect = null
  dragState = null
  redraw()
}

function deleteSelected() {
  if (selectedIndex < 0) return
  const next = props.annotations.filter((_, i) => i !== selectedIndex)
  selectedIndex = -1
  emit('update:annotations', next)
}

function loadImage() {
  if (!props.imageUrl) {
    image = null
    return
  }
  const img = new Image()
  img.onload = () => {
    image = img
    resizeCanvas()
  }
  img.src = props.imageUrl
}

watch(() => props.imageUrl, loadImage)
watch(() => props.annotations, () => redraw(), { deep: true })

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Delete' || e.key === 'Backspace') {
    e.preventDefault()
    deleteSelected()
  }
}

onMounted(() => {
  window.addEventListener('keydown', onKeydown)
  window.addEventListener('resize', resizeCanvas)
  loadImage()
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  window.removeEventListener('resize', resizeCanvas)
})

defineExpose({ deleteSelected })
</script>

<template>
  <div ref="containerRef" class="canvas-container">
    <canvas
      ref="canvasRef"
      class="annotation-canvas"
      @mousedown="onMouseDown"
      @mousemove="onMouseMove"
      @mouseup="onMouseUp"
      @mouseleave="onMouseUp"
      @wheel.prevent
    />
  </div>
</template>

<style scoped>
.canvas-container {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #1e1e1e;
  display: flex;
  align-items: center;
  justify-content: center;
}

.annotation-canvas {
  cursor: crosshair;
}
</style>
