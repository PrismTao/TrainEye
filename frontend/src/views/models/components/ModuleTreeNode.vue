<script setup lang="ts">
import { computed } from 'vue'
import { ElCheckbox } from 'element-plus'
import type { PrunableModule } from '@/api/modules/models'
import { formatParams } from '@/utils/model-format'

const props = defineProps<{
  node: PrunableModule
  pathPrefix: string
  selected: Set<string>
  disableControl: boolean
}>()
const emit = defineEmits<{
  (e: 'toggle', payload: { path: string; checked: boolean }): void
}>()

function fullPath(name: string) {
  return props.pathPrefix ? `${props.pathPrefix}.${name}` : name
}

function isChecked(node: PrunableModule) {
  return props.selected.has(fullPath(node.name))
}

function onToggle(node: PrunableModule, checked: boolean | string | number) {
  emit('toggle', { path: fullPath(node.name), checked: Boolean(checked) })
}

const children = computed(() => props.node.submodules || [])
</script>

<template>
  <div class="tree-node">
    <div class="tree-row">
      <el-checkbox
        :model-value="isChecked(node)"
        :disabled="disableControl || !node.prunable"
        @change="onToggle(node, $event)"
      >
        <span class="node-name">{{ node.name }}</span>
        <span class="node-type">({{ node.type }})</span>
      </el-checkbox>
      <span class="node-meta">- 参数: {{ formatParams(node.params) }}</span>
      <el-tag size="small" :type="node.prunable ? 'warning' : 'info'">
        {{ node.prunable ? '可剪枝' : '不可剪枝' }}
      </el-tag>
    </div>
    <div v-if="children.length" class="tree-children">
      <ModuleTreeNode
        v-for="child in children"
        :key="child.name"
        :node="child"
        :path-prefix="fullPath(child.name)"
        :selected="selected"
        :disable-control="disableControl"
        @toggle="$emit('toggle', $event)"
      />
    </div>
  </div>
</template>

<style scoped>
.tree-node {
  padding-left: 8px;
}

.tree-row {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 2px 0;
  white-space: nowrap;
}

.node-name {
  font-weight: 500;
  color: #303133;
}

.node-type {
  color: #909399;
  font-size: 12px;
}

.node-meta {
  color: #606266;
  font-size: 12px;
}

.tree-children {
  border-left: 1px dashed #dcdfe6;
  margin-left: 12px;
}
</style>