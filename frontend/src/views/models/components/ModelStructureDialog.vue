<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { getErrorMessage } from '@/api/http'
import { getModelStructure, pruneModel, type ModelStructure, type PrunableModule } from '@/api/modules/models'
import { formatParams } from '@/utils/model-format'
import ModuleTreeNode from './ModuleTreeNode.vue'

const props = defineProps<{
  modelValue: boolean
  modelId: string
  modelName: string
}>()
const emit = defineEmits<{
  (e: 'update:modelValue', v: boolean): void
  (e: 'success'): void
}>()

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

watch(
  () => props.modelValue,
  (visible) => {
    if (visible) void open()
  },
)

const loading = ref(false)
const structure = ref<ModelStructure | null>(null)
const selectedModules = ref(new Set<string>())
const disableControl = ref(false)
const pruneType = ref<'unstructured' | 'structured'>('unstructured')
const pruneMethod = ref('l1_unstructured')
const pruneRatio = ref(0.5)
const newModelName = ref('')
const pruning = ref(false)
const pruneResult = ref<string | null>(null)

const pruneMethodOptions = computed(() => {
  if (pruneType.value === 'structured') {
    return [
      { label: '依赖图', value: 'dependency' },
      { label: 'L1 结构化', value: 'l1' },
    ]
  }
  return [{ label: 'L1 范数', value: 'l1_unstructured' }]
})

function onPruneTypeChange(type: 'unstructured' | 'structured') {
  pruneMethod.value = type === 'structured' ? 'dependency' : 'l1_unstructured'
}

async function open() {
  loading.value = true
  pruneResult.value = null
  disableControl.value = false
  pruneRatio.value = 0.5
  newModelName.value = `${props.modelName}_pruned`
  try {
    structure.value = await getModelStructure(props.modelId)
    if (!structure.value?.structure?.prunable_modules?.length) {
      ElMessage.info('该模型没有可剪枝模块')
    }
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取模型结构失败'))
  } finally {
    loading.value = false
  }
}

function onToggle(payload: { path: string; checked: boolean }) {
  if (payload.checked) selectedModules.value.add(payload.path)
  else selectedModules.value.delete(payload.path)
}

function selectAllPrunable() {
  const next = new Set<string>()
  const walk = (node: PrunableModule, prefix: string) => {
    const path = prefix ? `${prefix}.${node.name}` : node.name
    if (node.prunable && (node.params ?? 0) > 0) next.add(path)
    for (const child of node.submodules || []) walk(child, path)
  }
  for (const root of structure.value?.structure?.modules || []) walk(root, '')
  selectedModules.value = next
}

async function onSubmit() {
  const modules = [...selectedModules.value]
  if (!disableControl.value && modules.length === 0) {
    ElMessage.warning('请至少选择一个模块')
    return
  }
  if (pruneRatio.value < 0.1 || pruneRatio.value > 0.9) {
    ElMessage.warning('剪枝比例需在 10% ~ 90% 之间')
    return
  }
  if (!newModelName.value.trim()) {
    ElMessage.warning('请输入新模型名称')
    return
  }
  pruning.value = true
  try {
    const res = await pruneModel(props.modelId, {
      modules_to_prune: modules,
      prune_type: pruneType.value,
      prune_method: pruneMethod.value,
      prune_ratio: pruneRatio.value,
      new_model_name: newModelName.value.trim(),
    })
    if (res.success) {
      const summary = res.pruning_details?.summary
      let text = `剪枝完成：成功 ${summary?.successfully_pruned ?? 0} 个模块`
      if (summary?.failed_attempts) text += `，失败 ${summary.failed_attempts} 个`
      if (summary?.skipped_modules) text += `，跳过 ${summary.skipped_modules} 个`
      pruneResult.value = text
      ElMessage.success('剪枝成功')
      emit('success')
    } else {
      pruneResult.value = `剪枝失败：${res.message || '未知原因'}`
      ElMessage.error(res.message || '剪枝失败')
    }
  } catch (error) {
    pruneResult.value = getErrorMessage(error, '剪枝失败')
    ElMessage.error(pruneResult.value)
  } finally {
    pruning.value = false
  }
}
</script>

<template>
  <el-dialog
    v-model="dialogVisible"
    :title="`模型结构 - ${modelName || ''}`"
    width="860px"
    top="4vh"
  >
    <div v-loading="loading">
      <template v-if="structure && !loading">
        <div class="model-overview">
          <div class="overview-card">
            <span class="overview-label">模型类型</span>
            <span class="overview-value">{{ structure.model_type || '-' }}</span>
          </div>
          <div class="overview-card">
            <span class="overview-label">总参数量</span>
            <span class="overview-value">{{ formatParams(structure.structure?.total_params) }}</span>
          </div>
          <div class="overview-card">
            <span class="overview-label">可剪枝模块</span>
            <span class="overview-value">{{ structure.structure?.prunable_modules?.length ?? 0 }}</span>
          </div>
          <div class="overview-card">
            <span class="overview-label">总模块数</span>
            <span class="overview-value">{{ structure.structure?.total_modules ?? 0 }}</span>
          </div>
        </div>

        <el-divider content-position="left">剪枝操作</el-divider>
        <div class="prune-box">
          <div class="prune-tools">
            <el-checkbox v-model="disableControl">关闭剪枝控制</el-checkbox>
            <el-button size="small" :disabled="disableControl" @click="selectAllPrunable">
              全选可剪枝模块
            </el-button>
          </div>
          <el-form label-width="90px" size="small">
            <div class="prune-fields">
              <el-form-item label="新模型名称">
                <el-input v-model="newModelName" placeholder="剪枝后模型名称" />
              </el-form-item>
              <el-form-item label="剪枝比例">
                <div class="ratio-slider-wrap">
                  <el-slider v-model="pruneRatio" :min="0.1" :max="0.9" :step="0.05" />
                  <span class="ratio-text">{{ Math.round(pruneRatio * 100) }}%</span>
                </div>
              </el-form-item>
            </div>
            <div class="prune-fields">
              <el-form-item label="剪枝类型">
                <el-select v-model="pruneType" @change="onPruneTypeChange($event)">
                  <el-option label="非结构化剪枝" value="unstructured" />
                  <el-option label="结构化剪枝" value="structured" />
                </el-select>
              </el-form-item>
              <el-form-item label="剪枝方法">
                <el-select v-model="pruneMethod">
                  <el-option
                    v-for="opt in pruneMethodOptions"
                    :key="opt.value"
                    :label="opt.label"
                    :value="opt.value"
                  />
                </el-select>
              </el-form-item>
            </div>
          </el-form>
          <div class="prune-actions">
            <el-button type="warning" :loading="pruning" @click="onSubmit">执行剪枝并保存</el-button>
          </div>
        </div>
        <el-alert v-if="pruneResult" :title="pruneResult" :type="pruneResult.startsWith('剪枝失败') ? 'error' : 'success'" :closable="false" style="margin-top: 8px" />

        <el-divider content-position="left">模型结构（共 {{ structure.structure?.total_modules ?? 0 }} 层）</el-divider>
        <el-scrollbar max-height="320px">
          <ModuleTreeNode
            v-for="root in structure.structure?.modules || []"
            :key="root.name"
            :node="root"
            :path-prefix="root.name"
            :selected="selectedModules"
            :disable-control="disableControl"
            @toggle="onToggle"
          />
        </el-scrollbar>
      </template>
    </div>

    <template #footer>
      <el-button @click="dialogVisible = false">关闭</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.structure-overview {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.overview-card {
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  min-width: 140px;
}

.overview-label {
  font-size: 12px;
  color: #909399;
}

.overview-value {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.prune-box {
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 12px;
}

.prune-tools {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.prune-fields {
  display: flex;
  gap: 16px;
}

.prune-fields :deep(.el-form-item) {
  flex: 1;
}

.ratio-slider-wrap {
  display: flex;
  align-items: center;
  gap: 12px;
  width: 100%;
}

.ratio-slider-wrap .el-slider {
  flex: 1;
}

.ratio-text {
  min-width: 40px;
  text-align: right;
  color: #409eff;
  font-weight: 500;
}

.prune-actions {
  display: flex;
  justify-content: flex-end;
}
</style>