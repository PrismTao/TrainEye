<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http, { getErrorMessage } from '@/api/http'

interface ModelItem {
  id: string
  name: string
  task: string
}

interface DetectionResult {
  status: string
  message?: string
  results?: unknown[]
}

const models = ref<ModelItem[]>([])
const loadingModels = ref(false)
const detecting = ref(false)
const form = reactive({
  model_id: '',
  conf_thres: 0.25,
  iou_thres: 0.45,
  file: undefined as File | undefined,
})

const resultImageUrl = ref('')
const resultSummary = ref('')

async function loadModels() {
  loadingModels.value = true
  try {
    const res = await http.get<ModelItem[]>('/models/')
    models.value = Array.isArray(res.data) ? res.data : []
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取模型列表失败'))
  } finally {
    loadingModels.value = false
  }
}

function onFileChange(files: File[]) {
  form.file = files[0]
  resultImageUrl.value = ''
  resultSummary.value = ''
}

async function pollResult(taskId: string): Promise<DetectionResult> {
  for (let i = 0; i < 60; i++) {
    const res = await http.get<DetectionResult>(`/detection/${taskId}/result`)
    if (res.data.status === 'completed' || res.data.status === 'failed') return res.data
    await new Promise((r) => setTimeout(r, 500))
  }
  throw new Error('检测超时')
}

async function onDetect() {
  if (!form.model_id) {
    ElMessage.warning('请先选择模型')
    return
  }
  if (!form.file) {
    ElMessage.warning('请选择图片文件')
    return
  }
  detecting.value = true
  try {
    const fd = new FormData()
    fd.append('model_id', form.model_id)
    fd.append('conf_thres', String(form.conf_thres))
    fd.append('iou_thres', String(form.iou_thres))
    fd.append('file', form.file)
    const res = await http.post<{ id: string }>('/detection', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    // 轮询等待检测结果
    const taskId = res.data.id
    const polled = await pollResult(taskId)
    resultSummary.value =
      polled.status === 'completed'
        ? `检测完成，共 ${polled.results?.length ?? 0} 个目标`
        : polled.message || '检测未完成'
    // 结果图由后端提供
    resultImageUrl.value = `/api/detection/${taskId}/result-image?t=${Date.now()}`
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '检测失败'))
  } finally {
    detecting.value = false
  }
}

onMounted(loadModels)
</script>

<template>
  <div class="detection-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">模型检测</h2>
        <p class="page-subtitle">使用已训练模型对图片进行推理检测</p>
      </div>
    </div>

    <el-card class="form-card">
      <el-form label-width="100px">
        <el-form-item label="选择模型">
          <el-select v-model="form.model_id" placeholder="选择模型" style="width: 320px" :loading="loadingModels">
            <el-option v-for="m in models" :key="m.id" :label="m.name" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="置信度阈值">
          <el-input-number v-model="form.conf_thres" :min="0.01" :max="1" :step="0.05" :precision="2" />
        </el-form-item>
        <el-form-item label="IoU 阈值">
          <el-input-number v-model="form.iou_thres" :min="0.01" :max="1" :step="0.05" :precision="2" />
        </el-form-item>
        <el-form-item label="检测图片">
          <el-upload :auto-upload="false" :limit="1" accept="image/*" :on-change="onFileChange">
            <el-button><el-icon><Upload /></el-icon>&nbsp;选择图片</el-button>
          </el-upload>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="detecting" @click="onDetect">
            <el-icon><Search /></el-icon>&nbsp;开始检测
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card v-if="resultImageUrl || resultSummary" class="result-card">
      <template #header>
        <span>检测结果</span>
        <el-tag v-if="resultSummary" style="margin-left: 8px">{{ resultSummary }}</el-tag>
      </template>
      <img v-if="resultImageUrl" :src="resultImageUrl" class="result-image" alt="检测结果" />
    </el-card>
  </div>
</template>

<style scoped>
.detection-page {
  padding: 16px;
}

.form-card {
  max-width: 720px;
}

.result-card {
  margin-top: 16px;
  max-width: 720px;
}

.result-image {
  max-width: 100%;
  border-radius: 4px;
}
</style>
