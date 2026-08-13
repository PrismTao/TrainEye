<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import http from '@/api/http'

const router = useRouter()

const stats = ref<{ datasets: number; models: number; training: number; users: number }>({
  datasets: 0,
  models: 0,
  training: 0,
  users: 0,
})

const quickLinks = [
  { path: '/datasets', title: '数据集管理', desc: '导入、创建与拆分数据集', icon: 'FolderOpened' },
  { path: '/models', title: '模型管理', desc: '上传、剪枝与结构分析', icon: 'Cpu' },
  { path: '/training', title: '训练任务', desc: '启动与监控训练', icon: 'VideoPlay' },
  { path: '/detection', title: '模型检测', desc: '图片检测与批量处理', icon: 'Search' },
]

async function loadStats() {
  try {
    const [dss, mds, trs] = await Promise.all([
      http.get('/datasets/'),
      http.get('/models/'),
      http.get('/training/tasks'),
    ])
    stats.value.datasets = Array.isArray(dss.data) ? dss.data.length : 0
    stats.value.models = Array.isArray(mds.data) ? mds.data.length : 0
    stats.value.training = Array.isArray(trs.data) ? trs.data.length : 0
  } catch {
    // 首页统计失败不阻塞页面
  }
}

onMounted(loadStats)
</script>

<template>
  <div class="home-page">
    <div class="welcome-card">
      <h2 class="welcome-title">欢迎使用 TrainEye 智能检测平台</h2>
      <p class="welcome-sub">一站式完成数据集管理、模型训练、推理检测与结果对比</p>
    </div>

    <div class="stat-cards">
      <div class="stat-card">
        <div class="stat-value">{{ stats.datasets }}</div>
        <div class="stat-label">数据集</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ stats.models }}</div>
        <div class="stat-label">模型</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ stats.training }}</div>
        <div class="stat-label">训练任务</div>
      </div>
    </div>

    <el-row :gutter="16" class="quick-row">
      <el-col v-for="link in quickLinks" :key="link.path" :span="6">
        <el-card class="quick-card" shadow="hover" @click="router.push(link.path)">
          <el-icon size="28" color="#409eff"><component :is="link.icon" /></el-icon>
          <div class="quick-title">{{ link.title }}</div>
          <div class="quick-desc">{{ link.desc }}</div>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.home-page {
  padding: 8px;
}

.welcome-card {
  background: linear-gradient(135deg, #2f54eb, #409eff);
  border-radius: 8px;
  padding: 32px;
  color: #fff;
  margin-bottom: 20px;
}

.welcome-title {
  margin: 0;
  font-size: 22px;
}

.welcome-sub {
  margin: 8px 0 0;
  opacity: 0.85;
  font-size: 14px;
}

.stat-cards {
  display: flex;
  gap: 16px;
  margin-bottom: 20px;
}

.stat-card {
  flex: 1;
  background: #fff;
  border-radius: 8px;
  padding: 20px;
  text-align: center;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: #303133;
}

.stat-label {
  margin-top: 4px;
  color: #909399;
  font-size: 13px;
}

.quick-card {
  cursor: pointer;
  text-align: center;
}

.quick-title {
  margin-top: 12px;
  font-weight: 600;
  color: #303133;
}

.quick-desc {
  margin-top: 6px;
  color: #909399;
  font-size: 13px;
}
</style>
