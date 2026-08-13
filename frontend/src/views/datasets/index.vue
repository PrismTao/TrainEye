<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import http, { getErrorMessage } from '@/api/http'
import { triggerBlobDownload } from '@/utils/model-format'

interface DatasetItem {
  id: string
  name: string
  description?: string | null
  task: string
  classes: string[]
  train_count?: number
  val_count?: number
  test_count?: number
  status?: string
  created_at?: string | null
}

const loading = ref(false)
const datasets = ref<DatasetItem[]>([])

/** 状态文本(与原版 getStatusText 一致) */
function statusText(status: string | undefined): string {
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
    default: return status || '未知'
  }
}

/** 状态徽章类型(与原版 getStatusBadgeClass 一致) */
function statusType(status: string | undefined): 'success' | 'warning' | 'danger' | 'primary' | 'info' {
  switch (status) {
    case 'processing':
    case 'pending': return 'warning'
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

/** 任务类型文本(与原版 getTaskTypeText 一致) */
function taskTypeText(task: string | undefined): string {
  switch (task) {
    case 'detection':
    case 'detect': return '目标检测'
    case 'segmentation':
    case 'segment': return '实例分割'
    case 'pose':
    case 'keypoints': return '关键点·姿态估计'
    case 'obb': return '旋转框检测'
    default: return task || '目标检测'
  }
}

async function loadDatasets() {
  loading.value = true
  try {
    const res = await http.get<DatasetItem[]>('/datasets/')
    datasets.value = Array.isArray(res.data) ? res.data : []
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载数据集失败'))
  } finally {
    loading.value = false
  }
}

async function onDelete(row: DatasetItem) {
  try {
    await ElMessageBox.confirm(`确定要删除数据集「${row.name}」吗？`, '删除数据集', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await http.delete(`/datasets/${row.id}`)
    ElMessage.success('数据集已删除')
    void loadDatasets()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '删除失败'))
  }
}

// ===== 上传 ZIP 数据集 =====
const uploadVisible = ref(false)
const uploadFormRef = ref<FormInstance>()
const uploading = ref(false)
const uploadProgress = ref(0)
const uploadStatus = ref('')
const uploadForm = reactive({
  name: '',
  description: '',
  task: 'detect',
  file: undefined as File | undefined,
  split_dataset_enabled: false,
  train_ratio: 0.7,
  val_ratio: 0.15,
  test_ratio: 0.15,
  random_seed: 42,
})

const uploadRules: FormRules = {
  name: [{ required: true, message: '请输入数据集名称', trigger: 'blur' }],
}

function onUploadFileChange(files: File[]) {
  uploadForm.file = files[0]
}

async function onSubmitUpload() {
  if (!uploadFormRef.value) return
  await uploadFormRef.value.validate()
  if (!uploadForm.file) {
    ElMessage.warning('请选择 ZIP 文件')
    return
  }
  uploading.value = true
  uploadProgress.value = 0
  uploadStatus.value = '初始化上传...'
  try {
    // 第 1 步:初始化上传
    const initFd = new FormData()
    initFd.append('name', uploadForm.name)
    initFd.append('file', uploadForm.file)
    const initRes = await http.post<{ file_id: string }>('/datasets/upload-init', initFd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    const fileId = initRes.data.file_id

    // 第 2 步:上传文件
    uploadStatus.value = '上传中...'
    const fd = new FormData()
    fd.append('name', uploadForm.name)
    fd.append('description', uploadForm.description || '')
    fd.append('task', uploadForm.task)
    fd.append('file', uploadForm.file)
    fd.append('file_id', fileId)
    fd.append('split_dataset_enabled', String(uploadForm.split_dataset_enabled))
    if (uploadForm.split_dataset_enabled) {
      fd.append('train_ratio', String(uploadForm.train_ratio))
      fd.append('val_ratio', String(uploadForm.val_ratio))
      fd.append('test_ratio', String(uploadForm.test_ratio))
      fd.append('random_seed', String(uploadForm.random_seed))
    }
    await http.post('/datasets/', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => {
        if (e.total) uploadProgress.value = Math.round((e.loaded / e.total) * 100)
      },
    })

    // 第 3 步:轮询处理状态
    uploadStatus.value = '处理中...'
    await pollUploadStatus(fileId)
    ElMessage.success('数据集上传成功')
    uploadVisible.value = false
    uploadForm.name = ''
    uploadForm.file = undefined
    void loadDatasets()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '上传失败'))
  } finally {
    uploading.value = false
  }
}

async function pollUploadStatus(fileId: string): Promise<void> {
  for (let i = 0; i < 120; i++) {
    const res = await http.get<{ progress: number; message: string; status: string }>(
      `/datasets/upload-status/${fileId}`,
    )
    const data = res.data
    uploadProgress.value = data.progress ?? uploadProgress.value
    uploadStatus.value = data.message || '处理中...'
    if (data.status === 'completed' || data.status === 'success') return
    if (data.status === 'failed' || data.status === 'error') throw new Error(data.message || '处理失败')
    await new Promise((r) => setTimeout(r, 1000))
  }
  throw new Error('处理超时')
}

// ===== 服务器数据集(导入本地) =====
const importVisible = ref(false)
const importDirList = ref<string[]>([])
const importDirLoading = ref(false)
const importFormRef = ref<FormInstance>()
const importing = ref(false)
const importForm = reactive({
  name: '',
  description: '',
  directory_name: '',
  task: 'detect',
  split_dataset_enabled: false,
  train_ratio: 0.7,
  val_ratio: 0.15,
  test_ratio: 0.15,
  random_seed: 42,
})

const importRules: FormRules = {
  name: [{ required: true, message: '请输入数据集名称', trigger: 'blur' }],
}

async function loadLocalDirectories() {
  importDirLoading.value = true
  try {
    const res = await http.get<{ directories: string[] } | string[]>('/datasets/local-available')
    const data = res.data
    importDirList.value = Array.isArray(data)
      ? data.map((d) => (typeof d === 'string' ? d : String((d as { name?: string }).name ?? d)))
      : (data.directories ?? [])
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载目录列表失败'))
  } finally {
    importDirLoading.value = false
  }
}

function onOpenImport() {
  importVisible.value = true
  importForm.directory_name = ''
  void loadLocalDirectories()
}

async function onSubmitImport() {
  if (!importFormRef.value) return
  await importFormRef.value.validate()
  if (!importForm.directory_name) {
    ElMessage.warning('请选择服务器数据集目录')
    return
  }
  importing.value = true
  try {
    await http.post('/datasets/import-local', importForm)
    ElMessage.success('数据集导入成功')
    importVisible.value = false
    void loadDatasets()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '导入失败'))
  } finally {
    importing.value = false
  }
}

// ===== COCO 格式 JSON 转换 =====
const cocoVisible = ref(false)
const converting = ref(false)
const cocoProgress = ref(0)
const cocoStatus = ref('')
const cocoOutputPath = ref('')
const cocoForm = reactive({
  file: undefined as File | undefined,
  split_enabled: true,
  train_ratio: 0.7,
  val_ratio: 0.15,
  test_ratio: 0.15,
  random_seed: 42,
})

function onCocoFileChange(files: File[]) {
  cocoForm.file = files[0]
}

async function onSubmitCoco() {
  if (!cocoForm.file) {
    ElMessage.warning('请选择 COCO 格式的 JSON 文件')
    return
  }
  if (!cocoForm.file.name.endsWith('.json')) {
    ElMessage.warning('请选择 JSON 格式的 COCO 数据集文件')
    return
  }
  converting.value = true
  cocoProgress.value = 0
  cocoStatus.value = '正在转换...'
  cocoOutputPath.value = ''
  try {
    const fd = new FormData()
    fd.append('file', cocoForm.file)
    fd.append('split_enabled', String(cocoForm.split_enabled))
    fd.append('train_ratio', String(cocoForm.train_ratio))
    fd.append('val_ratio', String(cocoForm.val_ratio))
    fd.append('test_ratio', String(cocoForm.test_ratio))
    fd.append('random_seed', String(cocoForm.random_seed))
    const res = await http.post<{ output_path?: string; message?: string }>('/datasets/convert-coco', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (e) => {
        if (e.total) cocoProgress.value = Math.round((e.loaded / e.total) * 100)
      },
    })
    cocoOutputPath.value = res.data.output_path || ''
    cocoStatus.value = res.data.message || '转换完成'
    ElMessage.success('COCO 转换完成')
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '转换失败'))
  } finally {
    converting.value = false
  }
}

async function onOpenFolder() {
  if (!cocoOutputPath.value) return
  try {
    await http.post('/datasets/open-folder', { path: cocoOutputPath.value })
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '打开文件夹失败'))
  }
}

function onDownloadLabelsZip() {
  if (!cocoOutputPath.value) return
  const token = localStorage.getItem('access_token') || ''
  const url = `/api/datasets/download-labels-zip?path=${encodeURIComponent(cocoOutputPath.value)}&token=${encodeURIComponent(token)}`
  triggerBlobDownloadFromUrl(url, 'yolo_labels.zip')
}

async function triggerBlobDownloadFromUrl(url: string, filename: string) {
  try {
    const res = await http.get<Blob>(url.replace('/api', ''), { responseType: 'blob' })
    triggerBlobDownload(res.data, filename)
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '下载失败'))
  }
}

// ===== 分割数据集 =====
const splitVisible = ref(false)
const splitTarget = ref<DatasetItem | null>(null)
const splitting = ref(false)
const splitForm = reactive({
  mode: 'from_train',
  train_ratio: 0.7,
  val_ratio: 0.15,
  test_ratio: 0.15,
  random_seed: 42,
})

function onOpenSplit(row: DatasetItem) {
  splitTarget.value = row
  splitForm.mode = 'from_train'
  splitForm.train_ratio = 0.7
  splitForm.val_ratio = 0.15
  splitForm.test_ratio = 0.15
  splitForm.random_seed = 42
  splitVisible.value = true
}

async function onSubmitSplit() {
  if (!splitTarget.value) return
  const sum = splitForm.train_ratio + splitForm.val_ratio + splitForm.test_ratio
  if (Math.abs(sum - 1) > 0.001) {
    ElMessage.warning('三个比例的总和必须等于 100%')
    return
  }
  splitting.value = true
  try {
    await http.post(`/datasets/${splitTarget.value.id}/split`, splitForm)
    ElMessage.success('数据集分割完成')
    splitVisible.value = false
    void loadDatasets()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '分割失败'))
  } finally {
    splitting.value = false
  }
}

onMounted(loadDatasets)
</script>

<template>
  <div class="datasets-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">数据集管理</h2>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="uploadVisible = true">
          <el-icon><Upload /></el-icon>&nbsp;上传ZIP数据集
        </el-button>
        <el-button type="success" @click="onOpenImport">
          <el-icon><FolderOpened /></el-icon>&nbsp;服务器数据集
        </el-button>
        <el-button @click="cocoVisible = true">
          <el-icon><Document /></el-icon>&nbsp;COCO格式JSON转换
        </el-button>
      </div>
    </div>

    <el-alert type="info" :closable="true" class="tip-alert">
      <template #title>
        <strong>提示：</strong> 对于大型数据集（超过500MB），建议先解压到服务器中的
        <code>datasets_import</code> 目录，然后使用"服务器数据集"功能。这样可以避免网页上传大文件导致的长时间等待。
      </template>
    </el-alert>

    <el-table v-loading="loading" :data="datasets" stripe border>
      <el-table-column prop="name" label="名称" min-width="140" show-overflow-tooltip />
      <el-table-column label="描述" min-width="140" show-overflow-tooltip>
        <template #default="{ row }">{{ row.description || '-' }}</template>
      </el-table-column>
      <el-table-column label="类别数" min-width="140">
        <template #default="{ row }">
          <template v-if="Array.isArray(row.classes)">
            <span>{{ row.classes.slice(0, 5).join(', ') }}</span>
            <span v-if="row.classes.length > 5">... (共{{ row.classes.length }}类)</span>
            <small v-else-if="row.classes.length === 0" class="text-muted">({{ row.classes.length }}类)</small>
          </template>
        </template>
      </el-table-column>
      <el-table-column label="任务类型" width="130" align="center">
        <template #default="{ row }">{{ taskTypeText(row.task) }}</template>
      </el-table-column>
      <el-table-column label="训练图像" width="90" align="center">
        <template #default="{ row }">{{ row.train_count ?? '-' }}</template>
      </el-table-column>
      <el-table-column label="验证图像" width="90" align="center">
        <template #default="{ row }">{{ row.val_count ?? '-' }}</template>
      </el-table-column>
      <el-table-column label="测试图像" width="90" align="center">
        <template #default="{ row }">{{ row.test_count ?? '-' }}</template>
      </el-table-column>
      <el-table-column label="状态" width="90" align="center">
        <template #default="{ row }">
          <el-tag size="small" :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="160">
        <template #default="{ row }">
          {{ row.created_at ? new Date(row.created_at).toLocaleString() : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="170" align="center" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="onOpenSplit(row)">分割数据集</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 上传 ZIP 数据集 -->
    <el-dialog v-model="uploadVisible" title="上传ZIP数据集" width="560px" :close-on-click-modal="false">
      <el-form ref="uploadFormRef" :model="uploadForm" :rules="uploadRules" label-width="110px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="uploadForm.name" placeholder="数据集名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="uploadForm.description" type="textarea" :rows="2" placeholder="可选" />
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="uploadForm.task" style="width: 100%">
            <el-option label="目标检测" value="detect" />
            <el-option label="实例分割" value="segment" />
            <el-option label="关键点·姿态估计" value="pose" />
            <el-option label="旋转框检测" value="obb" />
          </el-select>
        </el-form-item>
        <el-form-item label="ZIP 文件">
          <el-upload :auto-upload="false" :limit="1" accept=".zip" :on-change="onUploadFileChange">
            <el-button><el-icon><Folder /></el-icon>&nbsp;选择 ZIP 文件</el-button>
          </el-upload>
        </el-form-item>
        <el-form-item label="自动分割">
          <el-switch v-model="uploadForm.split_dataset_enabled" />
        </el-form-item>
        <template v-if="uploadForm.split_dataset_enabled">
          <el-form-item label="训练/验证/测试">
            <div class="ratio-inputs">
              <el-input-number v-model="uploadForm.train_ratio" :min="0.5" :max="0.9" :step="0.05" :precision="2" />
              <el-input-number v-model="uploadForm.val_ratio" :min="0.05" :max="0.3" :step="0.05" :precision="2" />
              <el-input-number v-model="uploadForm.test_ratio" :min="0.05" :max="0.3" :step="0.05" :precision="2" />
            </div>
          </el-form-item>
          <el-form-item label="随机种子">
            <el-input-number v-model="uploadForm.random_seed" :min="0" />
          </el-form-item>
        </template>
        <el-form-item v-if="uploading">
          <el-progress :percentage="uploadProgress" style="width: 100%" />
          <div class="upload-status">{{ uploadStatus }}</div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="uploading" @click="uploadVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="onSubmitUpload">上传</el-button>
      </template>
    </el-dialog>

    <!-- 服务器数据集 -->
    <el-dialog v-model="importVisible" title="选择服务器数据集文件夹" width="600px" :close-on-click-modal="false">
      <el-alert type="info" :closable="false">
        请选择 <code>datasets_import</code> 目录下的数据集文件夹。文件夹应包含：
        train/images/、val/images/、test/images/(可选)、classes.txt。
        如果缺少这些文件或目录，系统将尝试自动创建。
      </el-alert>
      <div v-loading="importDirLoading" class="dir-list">
        <div
          v-for="dir in importDirList"
          :key="dir"
          class="dir-item"
          :class="{ selected: importForm.directory_name === dir }"
          @click="importForm.directory_name = dir"
        >
          <el-icon><Folder /></el-icon>
          <span>{{ dir }}</span>
        </div>
        <el-empty v-if="!importDirLoading && importDirList.length === 0" description="没有找到可用的数据集目录，请将数据集放入 datasets_import 目录" :image-size="60" />
      </div>
      <el-divider />
      <el-form ref="importFormRef" :model="importForm" :rules="importRules" label-width="90px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="importForm.name" placeholder="数据集名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="importForm.description" type="textarea" :rows="2" placeholder="可选" />
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="importForm.task" style="width: 100%">
            <el-option label="目标检测" value="detect" />
            <el-option label="实例分割" value="segment" />
            <el-option label="关键点·姿态估计" value="pose" />
            <el-option label="旋转框检测" value="obb" />
          </el-select>
        </el-form-item>
        <el-form-item label="自动分割">
          <el-switch v-model="importForm.split_dataset_enabled" />
        </el-form-item>
        <template v-if="importForm.split_dataset_enabled">
          <el-form-item label="比例">
            <div class="ratio-inputs">
              <el-input-number v-model="importForm.train_ratio" :min="0.5" :max="0.9" :step="0.05" :precision="2" />
              <el-input-number v-model="importForm.val_ratio" :min="0.05" :max="0.3" :step="0.05" :precision="2" />
              <el-input-number v-model="importForm.test_ratio" :min="0.05" :max="0.3" :step="0.05" :precision="2" />
            </div>
          </el-form-item>
          <el-form-item label="随机种子">
            <el-input-number v-model="importForm.random_seed" :min="0" />
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button :disabled="importing" @click="importVisible = false">取消</el-button>
        <el-button type="success" :loading="importing" @click="onSubmitImport">导入</el-button>
      </template>
    </el-dialog>

    <!-- COCO 格式 JSON 转换 -->
    <el-dialog v-model="cocoVisible" title="COCO格式JSON转换" width="560px" :close-on-click-modal="false">
      <el-form label-width="110px">
        <el-form-item label="COCO JSON">
          <el-upload :auto-upload="false" :limit="1" accept=".json" :on-change="onCocoFileChange">
            <el-button><el-icon><Document /></el-icon>&nbsp;选择 JSON 文件</el-button>
          </el-upload>
        </el-form-item>
        <el-form-item label="自动分割">
          <el-switch v-model="cocoForm.split_enabled" />
        </el-form-item>
        <template v-if="cocoForm.split_enabled">
          <el-form-item label="比例">
            <div class="ratio-inputs">
              <el-input-number v-model="cocoForm.train_ratio" :min="0.5" :max="0.9" :step="0.05" :precision="2" />
              <el-input-number v-model="cocoForm.val_ratio" :min="0.05" :max="0.3" :step="0.05" :precision="2" />
              <el-input-number v-model="cocoForm.test_ratio" :min="0.05" :max="0.3" :step="0.05" :precision="2" />
            </div>
          </el-form-item>
          <el-form-item label="随机种子">
            <el-input-number v-model="cocoForm.random_seed" :min="0" />
          </el-form-item>
        </template>
        <el-form-item v-if="converting || cocoOutputPath">
          <el-progress :percentage="cocoProgress" style="width: 100%" />
          <div class="upload-status">{{ cocoStatus }}</div>
        </el-form-item>
        <el-form-item v-if="cocoOutputPath" label="输出路径">
          <div class="coco-result">
            <span class="coco-path">{{ cocoOutputPath }}</span>
            <el-button link type="primary" @click="onOpenFolder">打开文件夹</el-button>
            <el-button link type="success" @click="onDownloadLabelsZip">下载标签ZIP</el-button>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="converting" @click="cocoVisible = false">取消</el-button>
        <el-button type="primary" :loading="converting" @click="onSubmitCoco">转换</el-button>
      </template>
    </el-dialog>

    <!-- 分割数据集 -->
    <el-dialog v-model="splitVisible" :title="`分割数据集 - ${splitTarget?.name ?? ''}`" width="520px">
      <el-form label-width="110px">
        <el-form-item label="分割模式">
          <el-select v-model="splitForm.mode" style="width: 100%">
            <el-option label="从训练集分割" value="from_train" />
            <el-option label="重新分配所有图像" value="redistribute" />
          </el-select>
          <div class="form-tip">
            从训练集分割：从现有训练集中分割出测试集，保留验证集不变；重新分配所有图像：将所有图像重新分配。
          </div>
        </el-form-item>
        <el-form-item label="训练集比例">
          <el-slider v-model="splitForm.train_ratio" :min="0.5" :max="0.9" :step="0.05" show-input />
        </el-form-item>
        <el-form-item label="验证集比例">
          <el-slider v-model="splitForm.val_ratio" :min="0.05" :max="0.3" :step="0.05" show-input />
        </el-form-item>
        <el-form-item label="测试集比例">
          <el-slider v-model="splitForm.test_ratio" :min="0.05" :max="0.3" :step="0.05" show-input />
        </el-form-item>
        <el-form-item label="随机种子">
          <el-input-number v-model="splitForm.random_seed" :min="0" />
        </el-form-item>
      </el-form>
      <el-alert type="warning" :closable="false">
        注意：三个比例的总和必须等于 100%。当您调整一个比例时，其他比例将自动调整以保持总和为 100%。
      </el-alert>
      <template #footer>
        <el-button :disabled="splitting" @click="splitVisible = false">取消</el-button>
        <el-button type="primary" :loading="splitting" @click="onSubmitSplit">确认分割</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.datasets-page {
  padding: 16px;
}

.tip-alert {
  margin-bottom: 16px;
}

.ratio-inputs {
  display: flex;
  gap: 8px;
}

.upload-status {
  width: 100%;
  text-align: center;
  color: #909399;
  font-size: 12px;
  margin-top: 4px;
}

.dir-list {
  max-height: 240px;
  overflow-y: auto;
  margin-top: 12px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
}

.dir-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  cursor: pointer;
  font-size: 13px;
  color: #303133;
}

.dir-item:hover {
  background: #f5f7fa;
}

.dir-item.selected {
  background: #ecf5ff;
  color: #409eff;
}

.coco-result {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.coco-path {
  font-size: 12px;
  color: #606266;
  word-break: break-all;
}

.form-tip {
  margin-top: 4px;
  font-size: 12px;
  color: #909399;
  line-height: 1.5;
}
</style>
