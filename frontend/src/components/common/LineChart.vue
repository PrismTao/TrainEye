<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  data: number[]
  height?: number
  color?: string
  label?: string
}>()

const W = 420
const H = computed(() => props.height ?? 160)
const PAD = { top: 16, right: 16, bottom: 24, left: 40 }

const points = computed(() => {
  const data = props.data.filter((v) => v != null && !Number.isNaN(v))
  if (data.length === 0) return { path: '', area: '', min: 0, max: 1 }
  const min = Math.min(...data)
  const max = Math.max(...data)
  const range = max - min || 1
  const stepX = (W - PAD.left - PAD.right) / Math.max(data.length - 1, 1)
  const stepY = (H.value - PAD.top - PAD.bottom) / range
  const pts = data.map((v, i) => ({
    x: PAD.left + i * stepX,
    y: H.value - PAD.bottom - (v - min) * stepY,
  }))
  const path = pts.map((p, i) => `${i === 0 ? 'M' : 'L'}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ')
  const area = `${path} L${pts[pts.length - 1].x.toFixed(1)},${H.value - PAD.bottom} L${pts[0].x.toFixed(1)},${H.value - PAD.bottom} Z`
  return { path, area, min, max }
})
</script>

<template>
  <div class="line-chart">
    <svg :width="W" :height="H" class="chart-svg">
      <defs>
        <linearGradient :id="`grad-${label ?? 'line'}`" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" :stop-color="color ?? '#409eff'" stop-opacity="0.25" />
          <stop offset="100%" :stop-color="color ?? '#409eff'" stop-opacity="0" />
        </linearGradient>
      </defs>
      <path :d="points.area" :fill="`url(#grad-${label ?? 'line'})`" />
      <path :d="points.path" fill="none" :stroke="color ?? '#409eff'" stroke-width="2" stroke-linejoin="round" />
      <!-- Y 轴网格 -->
      <line v-for="i in 4" :key="i" :x1="PAD.left" :x2="W - PAD.right" :y1="PAD.top + ((H - PAD.top - PAD.bottom) * i) / 4" :y2="PAD.top + ((H - PAD.top - PAD.bottom) * i) / 4" stroke="#ebeef5" stroke-dasharray="4 4" />
    </svg>
    <div class="chart-footer" v-if="points.min !== points.max || points.path">
      <span class="chart-label">{{ label }}</span>
      <span class="chart-range">{{ points.min.toFixed(3) }} ~ {{ points.max.toFixed(3) }}</span>
    </div>
  </div>
</template>

<style scoped>
.line-chart {
  width: 100%;
}

.chart-svg {
  display: block;
  width: 100%;
  height: auto;
}

.chart-footer {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #909399;
  padding: 4px 4px 0;
}
</style>
