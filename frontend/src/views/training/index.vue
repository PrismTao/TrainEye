<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import http, { getErrorMessage } from '@/api/http'
import LineChart from '@/components/common/LineChart.vue'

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

const statusText: Record<string, string> = {
  pending: '待开始',
  running: '训练中',
  training: '训练中',
  downloading_model: '下载模型',
  completed: '已完成',
  failed: '失败',
  cancelled: '已取消',
}

const statusType: Record<string, 'success' | 'warning' | 'info' | 'danger' | 'primary'> = {
  pending: 'info',
  running: 'warning',
  training: 'warning',
  downloading_model: 'info',
  completed: 'success',
  failed: 'danger',
  cancelled: 'info',
}

const taskTypeText: Record<string, string> = {
  detect: '目标检测',
  segment: '实例分割',
  classify: '图像分类',
  pose: '姿态估计',
  obb: '旋转框',
}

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

function openTensorBoard(task: TrainingTask) {
  window.open(`/api/training/${task.id}/tensorboard`, '_blank')
}

function openLogs(task: TrainingTask) {
  window.open(`/api/training/${task.id}/logs?filename=train.log`, '_blank')
}

function artifactUrl(taskId: string, name: string): string {
  const token = localStorage.getItem('access_token') || ''
  return `/api/training/${taskId}/artifact/${name}?token=${encodeURIComponent(token)}`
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
  iterateForm.imgsz = Number(task.parameters?.imgsz ?? 640)
  iterateVisible.value = true
}

async function onSubmitIterate() {
  if (!iterateTarget.value) return
  iterating.value = true
  try {
    await http.post(`/training/${iterateTarget.value.id}/iterate`, {
      epochs: iterateForm.epochs,
      batch_size: iterateForm.batch_size,
      imgsz: iterateForm.imgsz,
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

// ===== 创建训练 =====
const createVisible = ref(false)
const createFormRef = ref<FormInstance>()
const creating = ref(false)
const models = ref<ModelItem[]>([])
const datasets = ref<DatasetItem[]>([])

const createForm = reactive({
  name: '',
  dataset_id: '',
  model_id: '',
  epochs: 100,
  batch_size: 16,
  imgsz: 640,
  task_type: 'detect',
})

const createRules: FormRules = {
  name: [{ required: true, message: '请输入任务名称', trigger: 'blur' }],
  dataset_id: [{ required: true, message: '请选择数据集', trigger: 'change' }],
  model_id: [{ required: true, message: '请选择基础模型', trigger: 'change' }],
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

async function onSubmitCreate() {
  if (!createFormRef.value) return
  await createFormRef.value.validate()
  creating.value = true
  try {
    await http.post('/training/train', {
      name: createForm.name,
      dataset_id: createForm.dataset_id,
      model_id: createForm.model_id,
      epochs: createForm.epochs,
      batch_size: createForm.batch_size,
      imgsz: createForm.imgsz,
      task_type: createForm.task_type,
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
        <h2 class="page-title">训练任务</h2>
        <p class="page-subtitle">创建、监控与管理 YOLO 训练任务</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="onOpenCreate">
          <el-icon><Plus /></el-icon>&nbsp;创建训练
        </el-button>
      </div>
    </div>

    <el-table v-loading="loading" :data="tasks" stripe border>
      <el-table-column prop="name" label="名称" min-width="160" show-overflow-tooltip />
      <el-table-column label="类型" width="100" align="center">
        <template #default="{ row }">
          {{ taskTypeText[(row.parameters?.task_type as string) || 'detect'] }}
        </template>
      </el-table-column>
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag size="small" :type="statusType[row.status] || 'info'">
            {{ statusText[row.status] || row.status }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="迭代" width="70" align="center">
        <template #default="{ row }">{{ row.iteration || 1 }}</template>
      </el-table-column>
      <el-table-column label="开始时间" width="160">
        <template #default="{ row }">
          {{ row.start_time ? String(row.start_time).slice(0, 16).replace('T', ' ') : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="320" align="center" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status === 'pending'" link type="success" @click="onStart(row)">开始</el-button>
          <el-button
            v-if="['running', 'training', 'downloading_model'].includes(row.status)"
            link
            type="warning"
            @click="onStop(row)"
          >
            停止
          </el-button>
          <el-button v-if="['cancelled', 'failed'].includes(row.status)" link type="success" @click="onResume(row)">
            继续
          </el-button>
          <el-button link type="primary" @click="onOpenDetail(row)">详情</el-button>
          <el-button
            v-if="['running', 'training', 'downloading_model', 'completed', 'failed', 'cancelled'].includes(row.status)"
            link
            type="info"
            @click="openLogs(row)"
          >
            日志
          </el-button>
          <el-button
            v-if="['running', 'training', 'completed'].includes(row.status)"
            link
            @click="openTensorBoard(row)"
          >
            TensorBoard
          </el-button>
          <el-button v-if="row.status === 'completed'" link type="warning" @click="onOpenIterate(row)">
            迭代训练
          </el-button>
          <el-button v-if="row.status !== 'running' && row.status !== 'training'" link type="danger" @click="onDelete(row)">
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 训练详情对话框 -->
    <el-dialog v-model="detailVisible" :title="`训练详情 - ${detailTask?.name ?? ''}`" width="760px" top="4vh">
      <div v-if="detailTask" v-loading="metricsLoading">
        <el-descriptions :column="3" border size="small">
          <el-descriptions-item label="状态">
            <el-tag size="small" :type="statusType[detailTask.status] || 'info'">
              {{ statusText[detailTask.status] || detailTask.status }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="迭代次数">{{ detailTask.iteration || 1 }}</el-descriptions-item>
          <el-descriptions-item label="开始时间">
            {{ detailTask.start_time ? String(detailTask.start_time).slice(0, 16).replace('T', ' ') : '-' }}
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

    <!-- 迭代训练对话框 -->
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

    <!-- 创建训练对话框 -->
    <el-dialog v-model="createVisible" title="创建训练任务" width="520px" :close-on-click-modal="false">
      <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-width="110px">
        <el-form-item label="任务名称" prop="name">
          <el-input v-model="createForm.name" placeholder="训练任务名称" />
        </el-form-item>
        <el-form-item label="数据集" prop="dataset_id">
          <el-select v-model="createForm.dataset_id" placeholder="选择数据集" style="width: 100%">
            <el-option v-for="d in datasets" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="基础模型" prop="model_id">
          <el-select v-model="createForm.model_id" placeholder="选择基础模型" style="width: 100%">
            <el-option v-for="m in models" :key="m.id" :label="m.name" :value="m.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="createForm.task_type" style="width: 100%">
            <el-option label="目标检测" value="detect" />
            <el-option label="实例分割" value="segment" />
            <el-option label="图像分类" value="classify" />
            <el-option label="姿态估计" value="pose" />
          </el-select>
        </el-form-item>
        <el-form-item label="轮次">
          <el-input-number v-model="createForm.epochs" :min="1" :max="10000" />
        </el-form-item>
        <el-form-item label="Batch Size">
          <el-input-number v-model="createForm.batch_size" :min="1" :max="512" />
        </el-form-item>
        <el-form-item label="输入尺寸">
          <el-input-number v-model="createForm.imgsz" :min="32" :max="2048" :step="32" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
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
</style>
