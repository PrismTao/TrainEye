<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import http, { getErrorMessage } from '@/api/http'
import LineChart from '@/components/common/LineChart.vue'
import { triggerBlobDownload } from '@/utils/model-format'

interface TrainingTask {
  id: string
  name: string
  status: string
  start_time?: string | null
  end_time?: string | null
  iteration?: number
  parent_task_id?: string | null
  parameters?: Record<string, unknown>
}

interface ModelItem {
  id: string
  name: string
}

interface DatasetItem {
  id: string
  name: string
}

const loading = ref(false)
const tasks = ref<TrainingTask[]>([])

/** 状态文本(与原版 getStatusText 一致) */
function statusText(status: string): string {
  switch (status) {
    case 'processing': return '处理中'
    case 'available': return '可用'
    case 'error': return '错误'
    case 'pending': return '未训练'
    case 'running': return '运行中'
    case 'training': return '训练中'
    case 'completed': return '已完成'
    case 'failed': return '失败'
    case 'cancelled': return '已取消'
    case 'active': return '进行中'
    case 'inactive': return '已完成'
    case 'downloading_model': return '下载模型中'
    default: return status
  }
}

function statusType(status: string): 'success' | 'warning' | 'danger' | 'primary' | 'info' {
  switch (status) {
    case 'processing':
    case 'pending':
    case 'downloading_model': return 'warning'
    case 'available':
    case 'completed':
    case 'inactive': return 'success'
    case 'error':
    case 'failed': return 'danger'
    case 'running':
    case 'training':
    case 'active': return 'primary'
    default: return 'info'
  }
}

/** 任务类型文本(与原版一致) */
function taskTypeText(task: string | undefined): string {
  switch (task) {
    case 'detect': return '目标检测 (Detection)'
    case 'segment': return '实例分割 (Segmentation)'
    case 'pose': return '关键点·姿态估计 (Pose)'
    case 'obb': return '旋转框检测 (OBB)'
    default: return task || '目标检测'
  }
}

const RUNNING_STATES = ['running', 'training', 'downloading_model']

async function loadTasks() {
  loading.value = true
  try {
    const res = await http.get<TrainingTask[]>('/training/')
    tasks.value = Array.isArray(res.data) ? res.data : []
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取训练任务失败'))
  } finally {
    loading.value = false
  }
}

async function onStart(task: TrainingTask) {
  try {
    await http.post(`/training/${task.id}/start`)
    ElMessage.success('训练已启动')
    void loadTasks()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '启动失败'))
  }
}

async function onStop(task: TrainingTask) {
  try {
    await ElMessageBox.confirm(`确定要停止训练「${task.name}」吗？`, '停止训练', { type: 'warning' })
  } catch {
    return
  }
  try {
    await http.post(`/training/${task.id}/stop`)
    ElMessage.success('已发送停止指令')
    void loadTasks()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '停止失败'))
  }
}

async function onResume(task: TrainingTask) {
  try {
    await http.post(`/training/${task.id}/resume`)
    ElMessage.success('训练已恢复')
    void loadTasks()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '恢复失败'))
  }
}

async function onDelete(task: TrainingTask) {
  try {
    await ElMessageBox.confirm(`确定要删除训练任务「${task.name}」吗？`, '删除任务', { type: 'warning' })
  } catch {
    return
  }
  try {
    await http.delete(`/training/${task.id}`)
    ElMessage.success('任务已删除')
    void loadTasks()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '删除失败'))
  }
}

async function restartTensorBoard() {
  try {
    await http.post('/training/restart-tensorboard')
    ElMessage.success('TensorBoard 服务已重启，请重新打开 TensorBoard')
  } catch (error) {
    ElMessage.error(getErrorMessage(error, 'TensorBoard 重启失败'))
  }
}

function openTensorBoard(task: TrainingTask) {
  const token = localStorage.getItem('access_token') || ''
  window.open(`/api/training/${task.id}/tensorboard?token=${encodeURIComponent(token)}`, '_blank')
}

function openLogs(task: TrainingTask) {
  window.open(`/api/training/${task.id}/logs?filename=train.log`, '_blank')
}

function artifactUrl(taskId: string, name: string): string {
  const token = localStorage.getItem('access_token') || ''
  return `/api/training/${taskId}/artifact/${name}?token=${encodeURIComponent(token)}`
}

// ===== 导出模型 =====
const exportVisible = ref(false)
const exportTask = ref<TrainingTask | null>(null)
const exportingType = ref('')

function onOpenExport(task: TrainingTask) {
  exportTask.value = task
  exportVisible.value = true
}

async function onDownloadModel(modelType: string) {
  if (!exportTask.value) return
  try {
    const res = await http.get<Blob>(`/training/${exportTask.value.id}/download-model/${modelType}`, {
      responseType: 'blob',
    })
    triggerBlobDownload(res.data, `${exportTask.value.name}_${modelType}.pt`)
    ElMessage.success('下载成功')
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '下载失败'))
  }
}

async function onUploadModel(modelType: string) {
  if (!exportTask.value) return
  exportingType.value = modelType
  try {
    await http.post(`/training/${exportTask.value.id}/upload-model/${modelType}`)
    ElMessage.success(`${modelType === 'best' ? '最佳模型' : '最后模型'}已上传到模型管理`)
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '上传失败'))
  } finally {
    exportingType.value = ''
  }
}

// ===== 训练详情 =====
const detailVisible = ref(false)
const detailTask = ref<TrainingTask | null>(null)
const metricsLoading = ref(false)
const metricSeries = ref<Record<string, number[]>>({})

const paramEntries = computed(() => {
  const params = detailTask.value?.parameters ?? {}
  return Object.entries(params).filter(([, v]) => v != null && v !== '')
})

async function onOpenDetail(task: TrainingTask) {
  detailTask.value = task
  detailVisible.value = true
  metricSeries.value = {}
  metricsLoading.value = true
  try {
    const res = await http.get<{
      available?: boolean
      status?: string
      reason?: string
      series?: Record<string, number[]>
    }>(`/training/${task.id}/metrics`)
    const data = res.data
    if (data.available && data.series) {
      metricSeries.value = data.series
    } else if (data.reason) {
      ElMessage.info(`指标不可用: ${data.reason}`)
    }
  } catch {
    // 指标不可用时静默
  } finally {
    metricsLoading.value = false
  }
}

// ===== 迭代训练 =====
const iterateVisible = ref(false)
const iterateTarget = ref<TrainingTask | null>(null)
const iterating = ref(false)
const iterateForm = reactive({ epochs: 100, batch_size: 16, imgsz: 640 })

function onOpenIterate(task: TrainingTask) {
  iterateTarget.value = task
  iterateForm.epochs = Number(task.parameters?.epochs ?? 100)
  iterateForm.batch_size = Number(task.parameters?.batch_size ?? 16)
  const imgSize = task.parameters?.img_size
  iterateForm.imgsz = Array.isArray(imgSize) ? Number(imgSize[0]) : Number(imgSize ?? 640)
  iterateVisible.value = true
}

async function onSubmitIterate() {
  if (!iterateTarget.value) return
  iterating.value = true
  try {
    await http.post(`/training/${iterateTarget.value.id}/iterate`, {
      epochs: iterateForm.epochs,
      batch_size: iterateForm.batch_size,
      img_size: iterateForm.imgsz,
    })
    ElMessage.success('迭代训练已创建并启动')
    iterateVisible.value = false
    void loadTasks()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '迭代训练失败'))
  } finally {
    iterating.value = false
  }
}

// ===== 指标曲线(独立对话框) =====
const metricsVisible = ref(false)
const metricsTask = ref<TrainingTask | null>(null)
const metricsLoading2 = ref(false)
const metricSeries2 = ref<Record<string, number[]>>({})

async function onOpenMetrics(task: TrainingTask) {
  metricsTask.value = task
  metricsVisible.value = true
  metricSeries2.value = {}
  metricsLoading2.value = true
  try {
    const res = await http.get<{ available?: boolean; series?: Record<string, number[]>; reason?: string }>(
      `/training/${task.id}/metrics`,
    )
    if (res.data.available && res.data.series) {
      metricSeries2.value = res.data.series
    } else if (res.data.reason) {
      ElMessage.info(`指标不可用: ${res.data.reason}`)
    }
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取指标失败'))
  } finally {
    metricsLoading2.value = false
  }
}

// ===== 迭代谱系 =====
const lineageVisible = ref(false)
const lineageList = ref<TrainingTask[]>([])
const lineageLoading = ref(false)

async function onOpenLineage(task: TrainingTask) {
  lineageVisible.value = true
  lineageList.value = []
  lineageLoading.value = true
  try {
    const res = await http.get<{ lineage?: TrainingTask[]; chain?: TrainingTask[] } | TrainingTask[]>(
      `/training/${task.id}/lineage`,
    )
    const data = res.data
    lineageList.value = Array.isArray(data) ? data : (data.lineage ?? data.chain ?? [])
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取谱系失败'))
  } finally {
    lineageLoading.value = false
  }
}

// ===== 创建训练 =====
const createVisible = ref(false)
const createFormRef = ref<FormInstance>()
const creating = ref(false)
const models = ref<ModelItem[]>([])
const datasets = ref<DatasetItem[]>([])
const gpuList = ref<string[]>([])
const ascendList = ref<string[]>([])
const gpuInfoLoading = ref(false)
const ascendInfoLoading = ref(false)

const createForm = reactive({
  name: '',
  task_type: 'detect',
  dataset_id: '',
  model_id: '',
  epochs: 100,
  batch_size: 16,
  lr: 0.01,
  enable_rect: false,
  img_size: 640,
  img_width: 640,
  img_height: 480,
  device_type: 'cpu',
  cpu_cores: 8,
  auto_select_gpu: true,
  gpu_indices: [] as number[],
  gpu_memory: 4096,
  ascend_memory: 8192,
  ascend_index: '',
  memory: 8192,
})

const createRules: FormRules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  dataset_id: [{ required: true, message: '请选择数据集', trigger: 'change' }],
}

async function onOpenCreate() {
  createVisible.value = true
  const [m, d] = await Promise.all([
    http.get<ModelItem[]>('/models/'),
    http.get<DatasetItem[]>('/datasets/'),
  ])
  models.value = Array.isArray(m.data) ? m.data : []
  datasets.value = Array.isArray(d.data) ? d.data : []
}

async function loadGpuInfo() {
  gpuInfoLoading.value = true
  try {
    const res = await http.get<{ gpus?: string[]; gpu_list?: string[] } | string[] | unknown>('/training/all-gpus-info')
    const data = res.data as { gpus?: string[]; gpu_list?: string[]; gpu_indices?: string[] } | string[] | null
    if (Array.isArray(data)) {
      gpuList.value = data as string[]
    } else {
      gpuList.value = data?.gpus ?? data?.gpu_list ?? data?.gpu_indices ?? []
    }
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取 GPU 信息失败'))
  } finally {
    gpuInfoLoading.value = false
  }
}

async function loadAscendInfo() {
  ascendInfoLoading.value = true
  try {
    const res = await http.get<{ npus?: string[]; ascend?: string[] } | string[] | unknown>('/training/ascend-info')
    const data = res.data as { npus?: string[]; ascend?: string[] } | string[] | null
    if (Array.isArray(data)) {
      ascendList.value = data as string[]
    } else {
      ascendList.value = data?.npus ?? data?.ascend ?? []
    }
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取昇腾信息失败'))
  } finally {
    ascendInfoLoading.value = false
  }
}

async function onSubmitCreate() {
  if (!createFormRef.value) return
  await createFormRef.value.validate()
  creating.value = true
  try {
    const parameters: Record<string, unknown> = {
      epochs: createForm.epochs,
      batch_size: createForm.batch_size,
      lr0: createForm.lr,
    }
    if (createForm.enable_rect) {
      parameters.img_size = [createForm.img_width, createForm.img_height]
      parameters.rect = true
    } else {
      parameters.img_size = createForm.img_size
    }

    const hardwareConfig: Record<string, unknown> = { device_type: createForm.device_type }
    if (createForm.device_type === 'cpu') {
      hardwareConfig.cpu_cores = createForm.cpu_cores
    } else if (createForm.device_type === 'gpu') {
      hardwareConfig.auto_select_gpu = createForm.auto_select_gpu
      hardwareConfig.gpu_memory = createForm.auto_select_gpu ? -1 : createForm.gpu_memory
      if (!createForm.auto_select_gpu) {
        const indices = createForm.gpu_indices
        if (indices.length === 1) hardwareConfig.gpu_index = indices[0]
        else if (indices.length > 1) hardwareConfig.gpu_indices = indices
      }
    } else if (createForm.device_type === 'ascend') {
      hardwareConfig.ascend_memory = createForm.ascend_memory
      if (createForm.ascend_index !== '') hardwareConfig.ascend_index = Number(createForm.ascend_index)
    }

    await http.post('/training/', {
      name: createForm.name,
      model_id: createForm.model_id || null,
      task_type: createForm.task_type,
      dataset_id: createForm.dataset_id,
      parameters,
      hardware_config: hardwareConfig,
    })
    ElMessage.success('训练任务已创建')
    createVisible.value = false
    createForm.name = ''
    void loadTasks()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '创建失败'))
  } finally {
    creating.value = false
  }
}

onMounted(loadTasks)
</script>

<template>
  <div class="training-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">训练管理</h2>
      </div>
      <div class="header-actions">
        <el-button type="warning" @click="restartTensorBoard">
          <el-icon><Refresh /></el-icon>&nbsp;重启TensorBoard
        </el-button>
        <el-button type="primary" @click="onOpenCreate">
          <el-icon><Plus /></el-icon>&nbsp;创建训练任务
        </el-button>
      </div>
    </div>

    <el-table v-loading="loading" :data="tasks" stripe border>
      <el-table-column prop="name" label="名称" min-width="150" show-overflow-tooltip />
      <el-table-column label="开始时间" width="155">
        <template #default="{ row }">
          {{ row.start_time ? new Date(row.start_time).toLocaleString() : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="结束时间" width="155">
        <template #default="{ row }">
          {{ row.end_time ? new Date(row.end_time).toLocaleString() : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="任务类型" width="170">
        <template #default="{ row }">
          {{ taskTypeText((row.parameters?.task_type as string) || 'detect') }}
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag size="small" :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" min-width="340" align="center" fixed="right">
        <template #default="{ row }">
          <template v-if="row.status === 'pending'">
            <el-button link type="success" @click="onStart(row)">开始训练</el-button>
          </template>
          <el-button
            v-if="RUNNING_STATES.includes(row.status) || row.status === 'pending'"
            link
            type="warning"
            @click="onStop(row)"
          >
            停止训练
          </el-button>
          <el-button v-if="['cancelled', 'failed'].includes(row.status)" link type="success" @click="onResume(row)">
            继续训练
          </el-button>
          <el-button v-if="['running', 'completed'].includes(row.status)" link @click="openTensorBoard(row)">
            TensorBoard
          </el-button>
          <el-button link type="primary" @click="onOpenDetail(row)">训练详情</el-button>
          <el-button v-if="row.status === 'completed'" link @click="onOpenMetrics(row)">训练指标曲线</el-button>
          <el-button v-if="row.status === 'completed'" link type="warning" @click="onOpenIterate(row)">
            迭代训练
          </el-button>
          <el-button
            v-if="RUNNING_STATES.includes(row.status) || ['completed', 'failed', 'cancelled'].includes(row.status)"
            link
            type="info"
            @click="openLogs(row)"
          >
            查看日志
          </el-button>
          <el-button v-if="row.status === 'completed'" link @click="onOpenExport(row)">导出模型</el-button>
          <el-button
            v-if="(row.iteration ?? 1) > 1 || row.parent_task_id"
            link
            type="info"
            @click="onOpenLineage(row)"
          >
            迭代谱系
          </el-button>
          <el-button
            v-if="!RUNNING_STATES.includes(row.status)"
            link
            type="danger"
            @click="onDelete(row)"
          >
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 训练详情 -->
    <el-dialog v-model="detailVisible" :title="`训练详情 - ${detailTask?.name ?? ''}`" width="760px" top="4vh">
      <div v-if="detailTask" v-loading="metricsLoading">
        <el-descriptions :column="3" border size="small">
          <el-descriptions-item label="状态">
            <el-tag size="small" :type="statusType(detailTask.status)">{{ statusText(detailTask.status) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="迭代次数">{{ detailTask.iteration || 1 }}</el-descriptions-item>
          <el-descriptions-item label="开始时间">
            {{ detailTask.start_time ? new Date(detailTask.start_time).toLocaleString() : '-' }}
          </el-descriptions-item>
        </el-descriptions>
        <el-divider content-position="left">训练参数</el-divider>
        <el-descriptions :column="3" border size="small">
          <el-descriptions-item v-for="[k, v] in paramEntries" :key="k" :label="String(k)">
            {{ String(v) }}
          </el-descriptions-item>
        </el-descriptions>
        <el-divider content-position="left">训练结果图</el-divider>
        <el-row :gutter="12">
          <el-col :span="12">
            <img :src="artifactUrl(detailTask.id, 'results.png')" class="artifact-img" alt="results" />
          </el-col>
          <el-col :span="12">
            <img :src="artifactUrl(detailTask.id, 'confusion_matrix.png')" class="artifact-img" alt="confusion matrix" />
          </el-col>
        </el-row>
        <el-divider content-position="left">指标曲线</el-divider>
        <div v-if="Object.keys(metricSeries).length" class="metric-grid">
          <div v-for="(values, name) in metricSeries" :key="name" class="metric-card">
            <LineChart :data="values" :label="String(name)" />
          </div>
        </div>
        <el-empty v-else description="暂无指标数据" :image-size="60" />
      </div>
      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 导出模型 -->
    <el-dialog v-model="exportVisible" :title="`导出模型 - ${exportTask?.name ?? ''}`" width="560px">
      <div class="export-grid">
        <div class="export-card">
          <div class="export-card-title">最佳模型 (best.pt)</div>
          <p class="export-card-desc">训练过程中表现最好的模型权重</p>
          <div class="export-card-actions">
            <el-button type="primary" @click="onDownloadModel('best')">
              <el-icon><Download /></el-icon>&nbsp;下载到本地
            </el-button>
            <el-button type="success" :loading="exportingType === 'best'" @click="onUploadModel('best')">
              <el-icon><Upload /></el-icon>&nbsp;上传到模型管理
            </el-button>
          </div>
        </div>
        <div class="export-card">
          <div class="export-card-title">最后模型 (last.pt)</div>
          <p class="export-card-desc">训练完成时的最后一个模型权重</p>
          <div class="export-card-actions">
            <el-button type="primary" @click="onDownloadModel('last')">
              <el-icon><Download /></el-icon>&nbsp;下载到本地
            </el-button>
            <el-button type="success" :loading="exportingType === 'last'" @click="onUploadModel('last')">
              <el-icon><Upload /></el-icon>&nbsp;上传到模型管理
            </el-button>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="exportVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 指标曲线 -->
    <el-dialog v-model="metricsVisible" :title="`训练指标曲线 - ${metricsTask?.name ?? ''}`" width="760px" top="4vh">
      <div v-loading="metricsLoading2">
        <div v-if="Object.keys(metricSeries2).length" class="metric-grid">
          <div v-for="(values, name) in metricSeries2" :key="name" class="metric-card">
            <LineChart :data="values" :label="String(name)" />
          </div>
        </div>
        <el-empty v-else description="暂无指标数据" :image-size="60" />
      </div>
      <template #footer>
        <el-button @click="metricsVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 迭代谱系 -->
    <el-dialog v-model="lineageVisible" title="迭代谱系" width="560px">
      <div v-loading="lineageLoading">
        <el-timeline>
          <el-timeline-item
            v-for="t in lineageList"
            :key="t.id"
            :timestamp="t.start_time ? new Date(t.start_time).toLocaleString() : '-'"
            :type="t.status === 'completed' ? 'success' : t.status === 'failed' ? 'danger' : 'primary'"
          >
            {{ t.name }}
            <el-tag size="small" style="margin-left: 8px">{{ statusText(t.status) }}</el-tag>
            <span v-if="t.iteration" class="lineage-iter">迭代 {{ t.iteration }}</span>
          </el-timeline-item>
        </el-timeline>
        <el-empty v-if="!lineageLoading && lineageList.length === 0" description="暂无谱系数据" :image-size="60" />
      </div>
      <template #footer>
        <el-button @click="lineageVisible = false">关闭</el-button>
      </template>
    </el-dialog>

    <!-- 迭代训练 -->
    <el-dialog v-model="iterateVisible" :title="`迭代训练 - ${iterateTarget?.name ?? ''}`" width="440px">
      <p class="iterate-hint">将基于父任务的最佳权重创建新训练并自动启动。</p>
      <el-form label-width="110px">
        <el-form-item label="轮次">
          <el-input-number v-model="iterateForm.epochs" :min="1" :max="10000" />
        </el-form-item>
        <el-form-item label="Batch Size">
          <el-input-number v-model="iterateForm.batch_size" :min="1" :max="512" />
        </el-form-item>
        <el-form-item label="输入尺寸">
          <el-input-number v-model="iterateForm.imgsz" :min="32" :max="2048" :step="32" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="iterateVisible = false">取消</el-button>
        <el-button type="warning" :loading="iterating" @click="onSubmitIterate">创建并启动</el-button>
      </template>
    </el-dialog>

    <!-- 创建训练任务 -->
    <el-dialog v-model="createVisible" title="创建训练任务" width="640px" top="4vh" :close-on-click-modal="false">
      <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-width="110px">
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="createForm.name" placeholder="训练任务名称" />
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="createForm.task_type" style="width: 100%">
            <el-option label="目标检测 (Detection)" value="detect" />
            <el-option label="实例分割 (Segmentation)" value="segment" />
            <el-option label="关键点·姿态估计 (Pose)" value="pose" />
            <el-option label="旋转框检测 (OBB)" value="obb" />
          </el-select>
        </el-form-item>
        <el-form-item label="数据集" prop="dataset_id">
          <el-select v-model="createForm.dataset_id" placeholder="请选择数据集" style="width: 100%">
            <el-option v-for="d in datasets" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="预训练模型">
          <el-select v-model="createForm.model_id" placeholder="从零开始训练" clearable style="width: 100%">
            <el-option v-for="m in models" :key="m.id" :label="m.name" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="训练轮数">
          <el-input-number v-model="createForm.epochs" :min="1" :max="10000" />
        </el-form-item>
        <el-form-item label="批次大小">
          <el-input-number v-model="createForm.batch_size" :min="1" :max="512" />
        </el-form-item>
        <el-form-item label="学习率">
          <el-input-number v-model="createForm.lr" :min="0.0001" :max="1" :step="0.001" :precision="4" />
        </el-form-item>
        <el-form-item label="矩形训练模式">
          <el-switch v-model="createForm.enable_rect" />
          <span class="form-tip">适用于非 1:1 比例图像</span>
        </el-form-item>
        <el-form-item v-if="!createForm.enable_rect" label="图像大小(正方形)">
          <el-input-number v-model="createForm.img_size" :min="32" :max="2048" :step="32" />
        </el-form-item>
        <template v-else>
          <el-form-item label="图像宽度">
            <el-input-number v-model="createForm.img_width" :min="32" :max="2048" :step="32" />
          </el-form-item>
          <el-form-item label="图像高度">
            <el-input-number v-model="createForm.img_height" :min="32" :max="2048" :step="32" />
          </el-form-item>
        </template>

        <el-divider content-position="left">硬件配置</el-divider>
        <el-form-item label="设备类型">
          <el-radio-group v-model="createForm.device_type">
            <el-radio-button value="cpu">CPU</el-radio-button>
            <el-radio-button value="gpu">GPU</el-radio-button>
            <el-radio-button value="ascend">华为昇腾</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="createForm.device_type === 'cpu'" label="CPU 核心数">
          <el-input-number v-model="createForm.cpu_cores" :min="1" :max="128" />
        </el-form-item>
        <template v-if="createForm.device_type === 'gpu'">
          <el-form-item label="GPU 选择">
            <el-button size="small" :loading="gpuInfoLoading" @click="loadGpuInfo">获取GPU信息</el-button>
            <el-checkbox v-model="createForm.auto_select_gpu" style="margin-left: 12px">自动选择空闲GPU</el-checkbox>
          </el-form-item>
          <el-form-item v-if="!createForm.auto_select_gpu" label="GPU (可多选)">
            <el-select v-model="createForm.gpu_indices" multiple placeholder="按住 Ctrl 可多选" style="width: 100%">
              <el-option v-for="(g, i) in gpuList" :key="i" :label="String(g)" :value="i" />
            </el-select>
          </el-form-item>
          <el-form-item v-if="!createForm.auto_select_gpu" label="显存限制(MB)">
            <el-input-number v-model="createForm.gpu_memory" :min="1024" :step="1024" />
          </el-form-item>
        </template>
        <template v-if="createForm.device_type === 'ascend'">
          <el-form-item label="昇腾 NPU">
            <el-button size="small" :loading="ascendInfoLoading" @click="loadAscendInfo">获取昇腾信息</el-button>
          </el-form-item>
          <el-form-item label="选择 NPU">
            <el-select v-model="createForm.ascend_index" placeholder="请选择" clearable style="width: 100%">
              <el-option v-for="(a, i) in ascendList" :key="i" :label="String(a)" :value="i" />
            </el-select>
          </el-form-item>
          <el-form-item label="NPU内存限制(MB)">
            <el-input-number v-model="createForm.ascend_memory" :min="1024" :step="1024" />
          </el-form-item>
        </template>
        <el-form-item label="内存 (MB)">
          <el-input-number v-model="createForm.memory" :min="1024" :step="1024" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="creating" @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="onSubmitCreate">创建任务</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.training-page {
  padding: 16px;
}

.artifact-img {
  width: 100%;
  border-radius: 4px;
  border: 1px solid #ebeef5;
  background: #f5f7fa;
}

.metric-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.metric-card {
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 8px;
}

.iterate-hint {
  margin: 0 0 12px;
  color: #909399;
  font-size: 13px;
}

.form-tip {
  margin-left: 8px;
  font-size: 12px;
  color: #909399;
}

.export-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.export-card {
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 16px;
}

.export-card-title {
  font-weight: 600;
  color: #303133;
  margin-bottom: 8px;
}

.export-card-desc {
  color: #909399;
  font-size: 13px;
  margin: 0 0 12px;
}

.export-card-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.lineage-iter {
  color: #909399;
  font-size: 12px;
  margin-left: 8px;
}
</style>
