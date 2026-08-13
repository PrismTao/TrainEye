<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, type UploadFile, type UploadRawFile } from 'element-plus'
import http, { getErrorMessage } from '@/api/http'

interface ModelItem {
  id: string
  name: string
  task: string
}

interface DetectionResultItem {
  image_url: string
  count: number
}

interface DetectionResult {
  status: string
  message?: string
  results?: DetectionResultItem[]
  inference_time_ms?: number
  is_video?: boolean
}

interface AlgorithmItem {
  name: string
  label?: string
}

// ===== 单模型检测 =====
const models = ref<ModelItem[]>([])
const loadingModels = ref(false)
const algorithms = ref<AlgorithmItem[]>([])
const detecting = ref(false)

const form = reactive({
  task_type: 'detect',
  model_id: '',
  files: [] as UploadRawFile[],
  conf_thres: 0.25,
  iou_thres: 0.45,
  classes: [] as number[],
  algorithms: [] as string[],
  counting_line: '',
  counting_zone: '',
  target_class_id: '',
  batch_size: 8,
})

const modelClasses = ref<string[]>([])
const classesLoading = ref(false)
const resultVisible = ref(false)
const resultLoading = ref(false)
const resultItems = ref<DetectionResultItem[]>([])
const resultMessage = ref('')
const resultInferenceMs = ref<number | null>(null)

// ===== 对比测试 =====
const compareMode = ref(false)
const comparing = ref(false)
const compareForm = reactive({
  task_type: 'detect',
  model_a_id: '',
  model_b_id: '',
  file: undefined as File | undefined,
  conf_thres_a: 0.25,
  iou_thres_a: 0.45,
  conf_thres_b: 0.25,
  iou_thres_b: 0.45,
})
const compareResultVisible = ref(false)
const compareResult = ref<{
  model_a: { model_info: { name: string }; execution_time_ms: number; result?: unknown }
  model_b: { model_info: { name: string }; execution_time_ms: number; result?: unknown }
  comparison: {
    faster_model: string
    time_difference_ms: number
    performance_improvement_percent: number
    iou_overlap_percent: number
  }
} | null>(null)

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

async function loadAlgorithms() {
  try {
    const res = await http.get<{ algorithms?: AlgorithmItem[] } | AlgorithmItem[] | unknown>('/algorithms/')
    const data = res.data as { algorithms?: AlgorithmItem[] } | AlgorithmItem[] | null
    if (Array.isArray(data)) {
      algorithms.value = data as AlgorithmItem[]
    } else {
      algorithms.value = data?.algorithms ?? []
    }
  } catch {
    // 算法列表加载失败不阻塞页面
  }
}

async function loadModelClasses() {
  if (!form.model_id) {
    modelClasses.value = []
    return
  }
  classesLoading.value = true
  try {
    const res = await http.get<{ classes?: string[]; class_count?: number }>(`/models/${form.model_id}/classes`)
    modelClasses.value = res.data.classes ?? []
    form.classes = []
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取模型类别失败'))
  } finally {
    classesLoading.value = false
  }
}

function onFilesChange(_uploadFile: UploadFile, uploadFiles: UploadFile[]) {
  form.files = uploadFiles
    .map((uf) => uf.raw)
    .filter((f): f is UploadRawFile => !!f)
  resultVisible.value = false
}

function onCompareFileChange(uploadFile: UploadFile) {
  compareForm.file = uploadFile.raw
  compareResultVisible.value = false
}

async function pollResult(taskId: string): Promise<DetectionResult> {
  for (let i = 0; i < 120; i++) {
    const res = await http.get<DetectionResult>(`/detection/${taskId}/result`)
    if (res.data.status === 'completed' || res.data.status === 'error' || res.data.status === 'failed') {
      return res.data
    }
    await new Promise((r) => setTimeout(r, 500))
  }
  throw new Error('检测超时')
}

async function onDetect() {
  if (!form.model_id) {
    ElMessage.warning('请选择模型')
    return
  }
  if (form.files.length === 0) {
    ElMessage.warning('请选择至少一个文件')
    return
  }
  detecting.value = true
  resultVisible.value = true
  resultLoading.value = true
  resultItems.value = []
  resultMessage.value = '正在处理，请稍候...'
  try {
    const fd = new FormData()
    fd.append('model_id', form.model_id)
    for (const f of form.files) fd.append('files', f)
    fd.append('conf_thres', String(form.conf_thres))
    fd.append('iou_thres', String(form.iou_thres))
    fd.append('batch_size', String(form.batch_size))
    if (form.classes.length > 0) fd.append('classes', form.classes.join(','))
    if (form.algorithms.length > 0) {
      fd.append('algorithms', form.algorithms.join(','))
      const algoParams: Record<string, unknown> = {}
      if (form.algorithms.includes('counting')) {
        if (form.counting_line.trim()) algoParams.counting_line = JSON.parse(form.counting_line)
        if (form.counting_zone.trim()) algoParams.counting_zone = JSON.parse(form.counting_zone)
      }
      if (form.algorithms.includes('tracking') && form.target_class_id.trim()) {
        algoParams.target_class_id = parseInt(form.target_class_id)
      }
      if (Object.keys(algoParams).length > 0) {
        fd.append('algorithm_params', JSON.stringify(algoParams))
      }
    }
    const res = await http.post<{ id: string }>('/detection', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    const result = await pollResult(res.data.id)
    resultMessage.value = result.message || ''
    resultItems.value = result.results ?? []
    resultInferenceMs.value = result.inference_time_ms ?? null
  } catch (error) {
    resultMessage.value = getErrorMessage(error, '检测失败')
    ElMessage.error(resultMessage.value)
  } finally {
    resultLoading.value = false
    detecting.value = false
  }
}

async function onCompareDetect() {
  if (!compareForm.model_a_id || !compareForm.model_b_id) {
    ElMessage.warning('请选择模型 A 和模型 B')
    return
  }
  if (compareForm.model_a_id === compareForm.model_b_id) {
    ElMessage.warning('请选择两个不同的模型')
    return
  }
  if (!compareForm.file) {
    ElMessage.warning('请选择图片')
    return
  }
  comparing.value = true
  compareResultVisible.value = true
  try {
    const fd = new FormData()
    fd.append('model_a_id', compareForm.model_a_id)
    fd.append('model_b_id', compareForm.model_b_id)
    fd.append('conf_thres_a', String(compareForm.conf_thres_a))
    fd.append('iou_thres_a', String(compareForm.iou_thres_a))
    fd.append('conf_thres_b', String(compareForm.conf_thres_b))
    fd.append('iou_thres_b', String(compareForm.iou_thres_b))
    fd.append('file', compareForm.file)
    const res = await http.post('/comparison/compare-detection', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    compareResult.value = res.data
  } catch (error) {
    compareResultVisible.value = false
    ElMessage.error(getErrorMessage(error, '对比检测失败'))
  } finally {
    comparing.value = false
  }
}

onMounted(() => {
  void loadModels()
  void loadAlgorithms()
})
</script>

<template>
  <div class="detection-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">模型测试</h2>
        <p class="page-subtitle">使用已训练模型对图片/视频进行推理检测</p>
      </div>
    </div>

    <el-card class="form-card">
      <template #header>
        <div class="card-header-row">
          <span>对比测试</span>
          <el-switch v-model="compareMode" />
        </div>
      </template>

      <!-- 单模型检测 -->
      <el-form v-if="!compareMode" label-width="140px">
        <el-form-item label="选择任务类型">
          <el-select v-model="form.task_type" style="width: 320px" disabled>
            <el-option label="目标检测 (Detection)" value="detect" />
            <el-option label="实例分割 (Segmentation)" value="segment" />
            <el-option label="关键点·姿态估计 (Pose)" value="pose" />
            <el-option label="旋转框检测 (OBB)" value="obb" />
          </el-select>
        </el-form-item>
        <el-form-item label="选择模型">
          <el-select v-model="form.model_id" placeholder="请选择模型" style="width: 320px" :loading="loadingModels" @change="loadModelClasses">
            <el-option v-for="m in models" :key="m.id" :label="m.name" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="上传图片/视频">
          <el-upload :auto-upload="false" multiple accept="image/*,video/*" :on-change="onFilesChange">
            <el-button><el-icon><Upload /></el-icon>&nbsp;选择文件(支持多选)</el-button>
          </el-upload>
        </el-form-item>
        <el-form-item label="置信度阈值">
          <div class="slider-row">
            <el-slider v-model="form.conf_thres" :min="0.1" :max="1.0" :step="0.05" style="flex: 1" />
            <span class="slider-value">{{ form.conf_thres.toFixed(2) }}</span>
          </div>
        </el-form-item>
        <el-form-item label="IoU阈值">
          <div class="slider-row">
            <el-slider v-model="form.iou_thres" :min="0.1" :max="1.0" :step="0.05" style="flex: 1" />
            <span class="slider-value">{{ form.iou_thres.toFixed(2) }}</span>
          </div>
        </el-form-item>
        <el-form-item v-if="modelClasses.length" label="类别过滤">
          <el-checkbox-group v-model="form.classes" class="class-checkboxes">
            <el-checkbox v-for="(cls, idx) in modelClasses" :key="idx" :value="idx">{{ cls }}</el-checkbox>
          </el-checkbox-group>
          <div class="form-tip">可选 - 不选则检测全部类别</div>
        </el-form-item>
        <el-form-item label="算法选择">
          <el-checkbox-group v-model="form.algorithms" class="algo-checkboxes">
            <el-checkbox v-for="a in algorithms" :key="a.name" :value="a.name">
              {{ a.label || a.name }}
            </el-checkbox>
          </el-checkbox-group>
          <div class="form-tip">可选 - 可多选，按勾选顺序执行。先选 tracking 再选 counting，追踪 ID 会传递给计数算法</div>
        </el-form-item>
        <template v-if="form.algorithms.includes('counting')">
          <el-form-item label="越线计数 (JSON)">
            <el-input v-model="form.counting_line" placeholder="例如: [[100,200],[500,200]]" />
          </el-form-item>
          <el-form-item label="区域计数 (JSON)">
            <el-input v-model="form.counting_zone" placeholder="例如: [[100,100],[300,100],[300,300],[100,300]]" />
          </el-form-item>
        </template>
        <el-form-item v-if="form.algorithms.includes('tracking')" label="追踪目标类别">
          <el-select v-model="form.target_class_id" placeholder="不指定(追踪所有类别)" clearable style="width: 320px">
            <el-option v-for="(cls, idx) in modelClasses" :key="idx" :label="cls" :value="String(idx)" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="detecting" @click="onDetect">
            <el-icon><Search /></el-icon>&nbsp;开始检测
          </el-button>
        </el-form-item>
      </el-form>

      <!-- 对比检测 -->
      <el-form v-else label-width="140px">
        <el-form-item label="选择任务类型">
          <el-select v-model="compareForm.task_type" style="width: 320px" disabled>
            <el-option label="目标检测 (Detection)" value="detect" />
            <el-option label="实例分割 (Segmentation)" value="segment" />
            <el-option label="关键点·姿态估计 (Pose)" value="pose" />
            <el-option label="旋转框检测 (OBB)" value="obb" />
          </el-select>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <div class="compare-card model-a">
              <div class="compare-card-title">模型 A</div>
              <el-select v-model="compareForm.model_a_id" placeholder="请选择模型 A" style="width: 100%">
                <el-option v-for="m in models" :key="m.id" :label="m.name" :value="m.id" />
              </el-select>
              <el-form-item label="置信度阈值 A" class="mt-2">
                <el-slider v-model="compareForm.conf_thres_a" :min="0.1" :max="1.0" :step="0.05" />
              </el-form-item>
              <el-form-item label="IoU阈值 A">
                <el-slider v-model="compareForm.iou_thres_a" :min="0.1" :max="1.0" :step="0.05" />
              </el-form-item>
            </div>
          </el-col>
          <el-col :span="12">
            <div class="compare-card model-b">
              <div class="compare-card-title">模型 B</div>
              <el-select v-model="compareForm.model_b_id" placeholder="请选择模型 B" style="width: 100%">
                <el-option v-for="m in models" :key="m.id" :label="m.name" :value="m.id" />
              </el-select>
              <el-form-item label="置信度阈值 B" class="mt-2">
                <el-slider v-model="compareForm.conf_thres_b" :min="0.1" :max="1.0" :step="0.05" />
              </el-form-item>
              <el-form-item label="IoU阈值 B">
                <el-slider v-model="compareForm.iou_thres_b" :min="0.1" :max="1.0" :step="0.05" />
              </el-form-item>
            </div>
          </el-col>
        </el-row>
        <el-form-item label="上传图片">
          <el-upload :auto-upload="false" :limit="1" accept="image/*" :on-change="onCompareFileChange">
            <el-button><el-icon><Upload /></el-icon>&nbsp;选择图片</el-button>
          </el-upload>
        </el-form-item>        <el-form-item>
          <el-button type="primary" :loading="comparing" @click="onCompareDetect">
            <el-icon><Switch /></el-icon>&nbsp;开始对比检测
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 单模型结果 -->
    <el-card v-if="resultVisible" class="result-card">
      <template #header>
        <span>检测结果</span>
        <el-tag v-if="resultMessage && !resultLoading" style="margin-left: 8px">{{ resultMessage }}</el-tag>
        <el-tag v-if="resultInferenceMs != null" type="info" style="margin-left: 8px">
          推理耗时: {{ resultInferenceMs }}ms
        </el-tag>
      </template>
      <div v-loading="resultLoading" class="result-body">
        <div v-if="!resultLoading && resultItems.length === 0" class="result-empty">
          {{ resultMessage || '未找到检测结果' }}
        </div>
        <div v-for="(item, i) in resultItems" :key="i" class="result-item">
          <div class="result-item-header">
            <span>结果 {{ i + 1 }}</span>
            <el-tag size="small" type="success">{{ item.count }} 个目标</el-tag>
          </div>
          <img :src="item.image_url" class="result-image" alt="检测结果" />
        </div>
      </div>
    </el-card>

    <!-- 对比结果 -->
    <div v-if="compareResultVisible && compareResult" class="compare-result">
      <div class="compare-result-grid">
        <div class="compare-result-card model-a">
          <div class="compare-result-title">模型 A 结果 - {{ compareResult.model_a.model_info.name }}</div>
          <div class="compare-result-time">推理耗时: {{ compareResult.model_a.execution_time_ms }}ms</div>
        </div>
        <div class="compare-result-card model-b">
          <div class="compare-result-title">模型 B 结果 - {{ compareResult.model_b.model_info.name }}</div>
          <div class="compare-result-time">推理耗时: {{ compareResult.model_b.execution_time_ms }}ms</div>
        </div>
      </div>
      <el-card class="mt-3">
        <template #header><span>检测时间对比</span></template>
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="更快模型">
            <el-tag :type="compareResult.comparison.faster_model === 'model_a' ? 'primary' : 'success'">
              {{ compareResult.comparison.faster_model === 'model_a'
                ? compareResult.model_a.model_info.name
                : compareResult.model_b.model_info.name }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="时间差">
            {{ compareResult.comparison.time_difference_ms }}ms
          </el-descriptions-item>
          <el-descriptions-item label="性能提升">
            {{ compareResult.comparison.performance_improvement_percent.toFixed(2) }}%
          </el-descriptions-item>
          <el-descriptions-item label="IoU 重叠">
            {{ compareResult.comparison.iou_overlap_percent }}%
          </el-descriptions-item>
        </el-descriptions>
      </el-card>
    </div>
  </div>
</template>

<style scoped>
.detection-page {
  padding: 16px;
}

.form-card {
  max-width: 780px;
}

.card-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.slider-row {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

.slider-value {
  min-width: 40px;
  text-align: right;
  color: #409eff;
  font-weight: 500;
}

.class-checkboxes,
.algo-checkboxes {
  display: flex;
  flex-wrap: wrap;
  gap: 4px 16px;
  max-height: 150px;
  overflow-y: auto;
  width: 100%;
  padding: 8px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
}

.form-tip {
  width: 100%;
  color: #909399;
  font-size: 12px;
}

.compare-card {
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 12px;
  margin-bottom: 12px;
}

.compare-card.model-a {
  border-top: 3px solid #409eff;
}

.compare-card.model-b {
  border-top: 3px solid #67c23a;
}

.compare-card-title {
  font-weight: 600;
  margin-bottom: 8px;
}

.result-card {
  margin-top: 16px;
  max-width: 780px;
}

.result-body {
  min-height: 120px;
}

.result-empty {
  color: #909399;
  text-align: center;
  padding: 24px;
}

.result-item {
  margin-bottom: 16px;
}

.result-item-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
  font-weight: 500;
}

.result-image {
  max-width: 100%;
  border-radius: 4px;
  border: 1px solid #ebeef5;
}

.compare-result {
  margin-top: 16px;
  max-width: 780px;
}

.compare-result-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.compare-result-card {
  border-radius: 6px;
  padding: 16px;
  color: #fff;
}

.compare-result-card.model-a {
  background: #409eff;
}

.compare-result-card.model-b {
  background: #67c23a;
}

.compare-result-title {
  font-weight: 600;
  margin-bottom: 8px;
}

.compare-result-time {
  opacity: 0.9;
  font-size: 14px;
}
</style>
