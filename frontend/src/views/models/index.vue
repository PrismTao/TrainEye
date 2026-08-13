<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getErrorMessage } from '@/api/http'
import {
  deleteModel,
  downloadOnnx,
  importDefaultModels,
  listModels,
  releaseModel,
  type ModelItem,
} from '@/api/modules/models'
import { getModelTypeDisplay, modelSourceText, modelTaskText, triggerBlobDownload } from '@/utils/model-format'
import AddModelDialog from './components/AddModelDialog.vue'
import ModelStructureDialog from './components/ModelStructureDialog.vue'

const loading = ref(false)
const models = ref<ModelItem[]>([])
const addVisible = ref(false)
const importingDefault = ref(false)
const structureVisible = ref(false)
const structureTarget = ref<{ id: string; name: string } | null>(null)

async function loadModels() {
  loading.value = true
  try {
    const data = await listModels()
    models.value = Array.isArray(data) ? data : []
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取模型列表失败'))
  } finally {
    loading.value = false
  }
}

function onDownloadPt(item: ModelItem) {
  window.location.href = `/api/models/${item.id}/download/pt?filename=${encodeURIComponent(item.name)}`
}

async function onDownloadOnnx(item: ModelItem) {
  ElMessage.info('ONNX 转换中，请稍候...')
  try {
    const res = await downloadOnnx(item.id)
    if (res.blob.size === 0) {
      ElMessage.error('ONNX 转换失败')
      return
    }
    const name = item.name.replace(/\.pt$/i, '')
    triggerBlobDownload(res.blob, `model_${name || item.id}.onnx`)
    if (res.originalMb != null && res.slimmedMb != null) {
      const reduction = res.reductionPercent != null ? res.reductionPercent : 0
      ElMessage.success(`ONNX 导出成功！原始: ${res.originalMb}MB → 优化后: ${res.slimmedMb}MB (减少${reduction}%)`)
    } else {
      ElMessage.success('ONNX 导出成功')
    }
  } catch (error) {
    ElMessage.error(getErrorMessage(error, 'ONNX 转换失败'))
  }
}

function onStructure(item: ModelItem) {
  structureTarget.value = { id: item.id, name: item.name || `${item.type} (自定义模型)` }
  structureVisible.value = true
}

function onRelease(item: ModelItem) {
  ElMessageBox.confirm('确定要释放这个模型吗？将删除所有使用该模型的检测任务。', '释放模型', {
    type: 'warning',
    confirmButtonText: '释放',
    cancelButtonText: '取消',
  })
    .then(async () => {
      try {
        await releaseModel(item.id)
        ElMessage.success('模型已释放')
        void loadModels()
      } catch (error) {
        ElMessage.error(getErrorMessage(error, '释放失败'))
      }
    })
    .catch(() => {
    })
}

function onDelete(item: ModelItem) {
  ElMessageBox.confirm(
    `是否同时删除模型文件？选择「仅移除」将保留文件；选择「删除文件」将删除 ${item.name} 对应的 .pt 文件。`,
    '删除确认',
    {
      type: 'warning',
      confirmButtonText: '删除文件',
      cancelButtonText: '仅移除',
      closeOnClickModal: false,
    },
  )
    .then(async () => {
      await doDelete(item, true)
    })
    .catch(async (action: string | 'cancel') => {
      if (action === 'cancel') return
      await doDelete(item, false)
    })
}

async function doDelete(item: ModelItem, deleteFile: boolean) {
  try {
    await deleteModel(item.id, deleteFile)
    ElMessage.success('模型已删除')
    void loadModels()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '删除失败'))
  }
}

async function onImportDefault() {
  try {
    await ElMessageBox.confirm(
      '确定要加载预置模型吗？这将会导入 models 目录和项目根目录下的 .pt 模型文件到系统中。\n注意：已存在的模型将被跳过。',
      '加载预置模型',
      { type: 'info', confirmButtonText: '加载', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  importingDefault.value = true
  try {
    const data = await importDefaultModels()
    ElMessage.success(`共找到 ${data.total} 个模型文件，导入了 ${data.imported} 个新模型。`)
    void loadModels()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载预置模型失败'))
  } finally {
    importingDefault.value = false
  }
}

onMounted(loadModels)
</script>

<template>
  <div class="models-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">模型管理</h2>
        <p class="page-subtitle">管理 YOLO 模型，支持上传、下载、剪枝与结构分析</p>
      </div>
      <div class="header-actions">
        <el-button type="success" :loading="importingDefault" @click="onImportDefault">
          <el-icon><Box /></el-icon>&nbsp;加载预置模型
        </el-button>
        <el-button type="primary" @click="addVisible = true">
          <el-icon><Upload /></el-icon>&nbsp;添加模型
        </el-button>
      </div>
    </div>

    <el-table v-loading="loading" :data="models" stripe border>
      <el-table-column prop="name" label="名称" min-width="180" show-overflow-tooltip>
        <template #default="{ row }">
          <span class="model-name">{{ row.name || `${row.type} (自定义模型)` }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="180" show-overflow-tooltip>
        <template #default="{ row }">{{ row.description || '-' }}</template>
      </el-table-column>
      <el-table-column label="类型" width="120" align="center">
        <template #default="{ row }">
          <el-tag size="small" type="info">{{ getModelTypeDisplay(row.type, row.name, row.path) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="任务" width="130" align="center">
        <template #default="{ row }">
          <el-tag size="small">{{ modelTaskText(row.task) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="来源" width="90" align="center">
        <template #default="{ row }">
          <el-tag size="small" :type="row.source === 'training' ? 'success' : row.source === 'pruned' ? 'warning' : 'primary'">
            {{ modelSourceText(row.source) }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="160">
        <template #default="{ row }">
          <span class="create-time">{{ row.created_at?.slice(0, 16).replace('T', ' ') ?? '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="path" label="路径" min-width="180" show-overflow-tooltip>
        <template #default="{ row }">
          <span class="model-path">{{ row.path || '-' }}</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="270" align="center" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="onDownloadPt(row)">PT</el-button>
          <el-button link @click="onDownloadOnnx(row)">ONNX</el-button>
          <el-button link type="info" @click="onStructure(row)">结构</el-button>
          <el-button link type="warning" @click="onRelease(row)">释放</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <AddModelDialog v-model="addVisible" @success="loadModels" />
    <ModelStructureDialog
      v-model="structureVisible"
      :model-id="structureTarget?.id ?? ''"
      :model-name="structureTarget?.name ?? ''"
      @success="loadModels"
    />
  </div>
</template>

<style scoped>
.models-page {
  padding: 16px;
}

.page-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  margin-bottom: 16px;
}

.page-title {
  margin: 0;
  font-size: 18px;
  color: #303133;
}

.page-subtitle {
  margin: 4px 0 0;
  color: #909399;
  font-size: 13px;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.model-name {
  font-weight: 500;
  color: #303133;
}

.create-time {
  color: #909399;
  font-size: 12px;
}

.model-path {
  color: #909399;
  font-size: 12px;
}
</style>