<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import http, { getErrorMessage } from '@/api/http'

const debugMode = ref(false)
const saving = ref(false)
const loaded = ref(false)

async function loadDebugMode() {
  try {
    const res = await http.get<{ debug_mode: boolean }>('/settings/debug-mode')
    debugMode.value = res.data.debug_mode
    loaded.value = true
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取 DEBUG 模式状态失败'))
  }
}

async function onSave() {
  saving.value = true
  try {
    const res = await http.post<{ message: string }>('/settings/debug-mode', { debug_mode: debugMode.value })
    ElMessage.success(res.data.message || '设置已保存')
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '保存失败'))
  } finally {
    saving.value = false
  }
}

onMounted(loadDebugMode)
</script>

<template>
  <div class="settings-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">系统设置</h2>
        <p class="page-subtitle">调试模式等运行参数配置</p>
      </div>
    </div>

    <el-card class="settings-card" v-loading="!loaded">
      <div class="setting-row">
        <div class="setting-info">
          <div class="setting-name">DEBUG 模式</div>
          <div class="setting-desc">开启后前后端输出调试日志,便于排查问题</div>
        </div>
        <el-switch v-model="debugMode" />
      </div>
      <el-divider />
      <div class="setting-actions">
        <el-button type="primary" :loading="saving" @click="onSave">保存设置</el-button>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.settings-page {
  padding: 16px;
}

.settings-card {
  max-width: 640px;
}

.setting-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.setting-name {
  font-weight: 500;
  color: #303133;
}

.setting-desc {
  margin-top: 4px;
  color: #909399;
  font-size: 13px;
}
</style>
