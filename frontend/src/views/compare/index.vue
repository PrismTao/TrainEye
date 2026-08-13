<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http, { getErrorMessage } from '@/api/http'

interface ModelItem {
  id: string
  name: string
  task: string
}

const models = ref<ModelItem[]>([])
const comparing = ref(false)
const form = reactive({
  model_a_id: '',
  model_b_id: '',
  file: undefined as File | undefined,
  conf_thres_a: 0.25,
  conf_thres_b: 0.25,
  iou_thres_a: 0.45,
  iou_thres_b: 0.45,
})

const resultImageUrl = ref('')
const resultSummary = ref('')

async function loadModels() {
  try {
    const res = await http.get<ModelItem[]>('/models/')
    models.value = Array.isArray(res.data) ? res.data : []
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取模型列表失败'))
  }
}

function onFileChange(files: File[]) {
  form.file = files[0]
  resultImageUrl.value = ''
  resultSummary.value = ''
}

async function onCompare() {
  if (!form.model_a_id || !form.model_b_id) {
    ElMessage.warning('请选择两个模型')
    return
  }
  if (form.model_a_id === form.model_b_id) {
    ElMessage.warning('请选择两个不同的模型')
    return
  }
  if (!form.file) {
    ElMessage.warning('请选择图片文件')
    return
  }
  comparing.value = true
  try {
    const fd = new FormData()
    fd.append('model_a_id', form.model_a_id)
    fd.append('model_b_id', form.model_b_id)
    fd.append('conf_thres_a', String(form.conf_thres_a))
    fd.append('conf_thres_b', String(form.conf_thres_b))
    fd.append('iou_thres_a', String(form.iou_thres_a))
    fd.append('iou_thres_b', String(form.iou_thres_b))
    fd.append('file', form.file)
    const res = await http.post<{ message?: string }>('/comparison/compare-detection', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    resultSummary.value = res.data.message || '对比完成'
    resultImageUrl.value = `/api/comparison/compare-detection-result?t=${Date.now()}`
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '对比失败'))
  } finally {
    comparing.value = false
  }
}

onMounted(loadModels)
</script>

<template>
  <div class="compare-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">模型对比</h2>
        <p class="page-subtitle">对同一张图片使用两个模型进行检测对比</p>
      </div>
    </div>

    <el-card class="form-card">
      <el-form label-width="110px">
        <el-form-item label="模型 A">
          <el-select v-model="form.model_a_id" placeholder="选择模型 A" style="width: 320px">
            <el-option v-for="m in models" :key="m.id" :label="m.name" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="模型 B">
          <el-select v-model="form.model_b_id" placeholder="选择模型 B" style="width: 320px">
            <el-option v-for="m in models" :key="m.id" :label="m.name" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="对比图片">
          <el-upload :auto-upload="false" :limit="1" accept="image/*" :on-change="onFileChange">
            <el-button><el-icon><Upload /></el-icon>&nbsp;选择图片</el-button>
          </el-upload>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="comparing" @click="onCompare">
            <el-icon><Switch /></el-icon>&nbsp;开始对比
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card v-if="resultImageUrl || resultSummary" class="result-card">
      <template #header>
        <span>对比结果</span>
        <el-tag v-if="resultSummary" style="margin-left: 8px">{{ resultSummary }}</el-tag>
      </template>
      <img v-if="resultImageUrl" :src="resultImageUrl" class="result-image" alt="对比结果" />
    </el-card>
  </div>
</template>

<style scoped>
.compare-page {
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
