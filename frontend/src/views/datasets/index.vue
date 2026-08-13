<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import http, { getErrorMessage } from '@/api/http'

interface DatasetItem {
  id: string
  name: string
  description?: string | null
  task: string
  classes: string[]
  train_count?: number
  val_count?: number
  test_count?: number
  is_external?: boolean
  valid_structure?: boolean
  created_at?: string | null
}

const loading = ref(false)
const datasets = ref<DatasetItem[]>([])

const taskText: Record<string, string> = {
  detect: '目标检测',
  segment: '实例分割',
  classify: '图像分类',
  pose: '姿态估计',
  obb: '旋转框',
}

async function loadDatasets() {
  loading.value = true
  try {
    const res = await http.get<DatasetItem[]>('/datasets/')
    datasets.value = Array.isArray(res.data) ? res.data : []
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取数据集列表失败'))
  } finally {
    loading.value = false
  }
}

async function onDelete(row: DatasetItem) {
  try {
    await ElMessageBox.confirm(`确定要删除数据集「${row.name}」吗？此操作不可恢复。`, '删除数据集', {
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

// ===== 拆分 =====
const splitVisible = ref(false)
const splitTarget = ref<DatasetItem | null>(null)
const splitFormRef = ref<FormInstance>()
const splitting = ref(false)
const splitForm = reactive({
  train_ratio: 0.7,
  val_ratio: 0.15,
  test_ratio: 0.15,
})

const splitRules: FormRules = {
  train_ratio: [{ required: true, message: '请输入训练集比例' }],
  val_ratio: [{ required: true, message: '请输入验证集比例' }],
  test_ratio: [{ required: true, message: '请输入测试集比例' }],
}

function onOpenSplit(row: DatasetItem) {
  splitTarget.value = row
  splitVisible.value = true
}

async function onSubmitSplit() {
  if (!splitFormRef.value || !splitTarget.value) return
  await splitFormRef.value.validate()
  const sum = splitForm.train_ratio + splitForm.val_ratio + splitForm.test_ratio
  if (Math.abs(sum - 1) > 0.001) {
    ElMessage.warning('三个比例之和必须等于 1')
    return
  }
  splitting.value = true
  try {
    await http.post(`/datasets/${splitTarget.value.id}/split`, splitForm)
    ElMessage.success('数据集拆分完成')
    splitVisible.value = false
    void loadDatasets()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '拆分失败'))
  } finally {
    splitting.value = false
  }
}

// ===== 导入本地 =====
const importVisible = ref(false)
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
})

const importRules: FormRules = {
  name: [{ required: true, message: '请输入数据集名称', trigger: 'blur' }],
  directory_name: [{ required: true, message: '请输入本地目录名', trigger: 'blur' }],
}

async function onSubmitImport() {
  if (!importFormRef.value) return
  await importFormRef.value.validate()
  importing.value = true
  try {
    await http.post('/datasets/import-local', importForm)
    ElMessage.success('数据集导入成功')
    importVisible.value = false
    importForm.name = ''
    importForm.directory_name = ''
    void loadDatasets()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '导入失败'))
  } finally {
    importing.value = false
  }
}

// ===== COCO 导入 =====
const cocoVisible = ref(false)
const cocoFormRef = ref<FormInstance>()
const importingCoco = ref(false)
const cocoForm = reactive({
  name: '',
  file: undefined as File | undefined,
  split_dataset_enabled: false,
})

const cocoRules: FormRules = {
  name: [{ required: true, message: '请输入数据集名称', trigger: 'blur' }],
}

function onCocoFileChange(files: File[]) {
  cocoForm.file = files[0]
}

async function onSubmitCoco() {
  if (!cocoFormRef.value) return
  await cocoFormRef.value.validate()
  if (!cocoForm.file) {
    ElMessage.warning('请选择 COCO JSON 文件')
    return
  }
  importingCoco.value = true
  try {
    const fd = new FormData()
    fd.append('name', cocoForm.name)
    fd.append('file', cocoForm.file)
    fd.append('split_dataset_enabled', String(cocoForm.split_dataset_enabled))
    fd.append('train_ratio', '0.7')
    fd.append('val_ratio', '0.15')
    fd.append('test_ratio', '0.15')
    await http.post('/datasets/import-coco', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
    ElMessage.success('COCO 数据集导入成功')
    cocoVisible.value = false
    cocoForm.name = ''
    cocoForm.file = undefined
    void loadDatasets()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, 'COCO 导入失败'))
  } finally {
    importingCoco.value = false
  }
}

// ===== 数据增强 =====
const augmentVisible = ref(false)
const augmentTarget = ref<DatasetItem | null>(null)
const augmenting = ref(false)
const augmentForm = reactive({
  multiplier: 2,
  flip: true,
  rotate: false,
  noise: false,
  brightness_contrast: false,
})

function onOpenAugment(row: DatasetItem) {
  augmentTarget.value = row
  augmentVisible.value = true
}

async function onSubmitAugment() {
  if (!augmentTarget.value) return
  augmenting.value = true
  try {
    const options: Record<string, unknown> = {}
    if (augmentForm.flip) options.flip = true
    if (augmentForm.rotate) options.rotate = { angles: [90, 180, 270] }
    if (augmentForm.noise) options.noise = { types: ['gaussian'], amount: 0.05 }
    if (augmentForm.brightness_contrast) options.brightness_contrast = { brightness: [-20, 20], contrast: [0.8, 1.2] }
    const fd = new FormData()
    fd.append('dataset_path', augmentTarget.value.name)
    fd.append('augmentation_options', JSON.stringify(options))
    fd.append('multiplier', String(augmentForm.multiplier))
    const res = await http.post<{ message?: string }>('/opencv/augment-dataset', fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    ElMessage.success(res.data.message || '数据增强完成')
    augmentVisible.value = false
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '增强失败'))
  } finally {
    augmenting.value = false
  }
}

onMounted(loadDatasets)
</script>

<template>
  <div class="datasets-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">数据集管理</h2>
        <p class="page-subtitle">导入、拆分与管理训练数据集</p>
      </div>
      <div class="header-actions">
        <el-button type="success" @click="cocoVisible = true">
          <el-icon><Document /></el-icon>&nbsp;导入 COCO
        </el-button>
        <el-button type="primary" @click="importVisible = true">
          <el-icon><FolderAdd /></el-icon>&nbsp;导入本地数据集
        </el-button>
      </div>
    </div>

    <el-table v-loading="loading" :data="datasets" stripe border>
      <el-table-column prop="name" label="名称" min-width="160" show-overflow-tooltip />
      <el-table-column label="任务" width="110" align="center">
        <template #default="{ row }">
          <el-tag size="small">{{ taskText[row.task] || row.task }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="类别数" width="90" align="center">
        <template #default="{ row }">
          {{ Array.isArray(row.classes) ? row.classes.length : 0 }}
        </template>
      </el-table-column>
      <el-table-column prop="train_count" label="训练集" width="90" align="center">
        <template #default="{ row }">{{ row.train_count ?? '-' }}</template>
      </el-table-column>
      <el-table-column prop="val_count" label="验证集" width="90" align="center">
        <template #default="{ row }">{{ row.val_count ?? '-' }}</template>
      </el-table-column>
      <el-table-column prop="test_count" label="测试集" width="90" align="center">
        <template #default="{ row }">{{ row.test_count ?? '-' }}</template>
      </el-table-column>
      <el-table-column label="创建时间" width="160">
        <template #default="{ row }">
          {{ row.created_at?.slice(0, 16).replace('T', ' ') ?? '-' }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" align="center" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="onOpenSplit(row)">拆分</el-button>
          <el-button link type="warning" @click="onOpenAugment(row)">增强</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 拆分对话框 -->
    <el-dialog v-model="splitVisible" :title="`拆分数据集 - ${splitTarget?.name ?? ''}`" width="440px">
      <el-form ref="splitFormRef" :model="splitForm" :rules="splitRules" label-width="110px">
        <el-form-item label="训练集比例" prop="train_ratio">
          <el-input-number v-model="splitForm.train_ratio" :min="0" :max="1" :step="0.05" :precision="2" />
        </el-form-item>
        <el-form-item label="验证集比例" prop="val_ratio">
          <el-input-number v-model="splitForm.val_ratio" :min="0" :max="1" :step="0.05" :precision="2" />
        </el-form-item>
        <el-form-item label="测试集比例" prop="test_ratio">
          <el-input-number v-model="splitForm.test_ratio" :min="0" :max="1" :step="0.05" :precision="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="splitVisible = false">取消</el-button>
        <el-button type="primary" :loading="splitting" @click="onSubmitSplit">执行拆分</el-button>
      </template>
    </el-dialog>

    <!-- 导入本地对话框 -->
    <el-dialog v-model="importVisible" title="导入本地数据集" width="520px" :close-on-click-modal="false">
      <el-form ref="importFormRef" :model="importForm" :rules="importRules" label-width="110px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="importForm.name" placeholder="数据集名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="importForm.description" type="textarea" :rows="2" placeholder="可选" />
        </el-form-item>
        <el-form-item label="本地目录" prop="directory_name">
          <el-input v-model="importForm.directory_name" placeholder="如: app/static/datasets/coco128" />
        </el-form-item>
        <el-form-item label="任务类型">
          <el-select v-model="importForm.task" style="width: 100%">
            <el-option label="目标检测" value="detect" />
            <el-option label="实例分割" value="segment" />
            <el-option label="图像分类" value="classify" />
            <el-option label="姿态估计" value="pose" />
          </el-select>
        </el-form-item>
        <el-form-item label="自动拆分">
          <el-switch v-model="importForm.split_dataset_enabled" />
        </el-form-item>
        <template v-if="importForm.split_dataset_enabled">
          <el-form-item label="训练/验证/测试">
            <div class="split-inputs">
              <el-input-number v-model="importForm.train_ratio" :min="0" :max="1" :step="0.05" :precision="2" />
              <el-input-number v-model="importForm.val_ratio" :min="0" :max="1" :step="0.05" :precision="2" />
              <el-input-number v-model="importForm.test_ratio" :min="0" :max="1" :step="0.05" :precision="2" />
            </div>
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="importVisible = false">取消</el-button>
        <el-button type="primary" :loading="importing" @click="onSubmitImport">导入</el-button>
      </template>
    </el-dialog>
    <!-- COCO 导入对话框 -->
    <el-dialog v-model="cocoVisible" title="导入 COCO 数据集" width="480px" :close-on-click-modal="false">
      <el-form ref="cocoFormRef" :model="cocoForm" :rules="cocoRules" label-width="110px">
        <el-form-item label="数据集名称" prop="name">
          <el-input v-model="cocoForm.name" placeholder="数据集名称" />
        </el-form-item>
        <el-form-item label="COCO 文件">
          <el-upload :auto-upload="false" :limit="1" accept=".json" :on-change="onCocoFileChange">
            <el-button><el-icon><Upload /></el-icon>&nbsp;选择 JSON 文件</el-button>
          </el-upload>
          <div class="form-tip">支持 COCO 格式的 JSON 标注文件</div>
        </el-form-item>
        <el-form-item label="自动拆分">
          <el-switch v-model="cocoForm.split_dataset_enabled" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="cocoVisible = false">取消</el-button>
        <el-button type="success" :loading="importingCoco" @click="onSubmitCoco">导入</el-button>
      </template>
    </el-dialog>

    <!-- 数据增强对话框 -->
    <el-dialog v-model="augmentVisible" :title="`数据增强 - ${augmentTarget?.name ?? ''}`" width="460px">
      <el-form label-width="120px">
        <el-form-item label="增强倍数">
          <el-input-number v-model="augmentForm.multiplier" :min="1" :max="10" />
        </el-form-item>
        <el-form-item label="水平翻转">
          <el-switch v-model="augmentForm.flip" />
        </el-form-item>
        <el-form-item label="旋转(90/180/270)">
          <el-switch v-model="augmentForm.rotate" />
        </el-form-item>
        <el-form-item label="高斯噪声">
          <el-switch v-model="augmentForm.noise" />
        </el-form-item>
        <el-form-item label="亮度对比度">
          <el-switch v-model="augmentForm.brightness_contrast" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="augmentVisible = false">取消</el-button>
        <el-button type="warning" :loading="augmenting" @click="onSubmitAugment">执行增强</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.datasets-page {
  padding: 16px;
}

.split-inputs {
  display: flex;
  gap: 8px;
}

.form-tip {
  margin-top: 4px;
  font-size: 12px;
  color: #909399;
}
</style>
