<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const activeMenu = computed(() => {
  const path = route.path
  if (path === '/') return '/'
  return path
})

const menus = [
  { path: '/', title: '首页', icon: 'HomeFilled' },
  { path: '/datasets', title: '数据集', icon: 'FolderOpened' },
  { path: '/models', title: '模型管理', icon: 'Cpu' },
  { path: '/training', title: '训练任务', icon: 'VideoPlay' },
  { path: '/detection', title: '检测', icon: 'Search' },
  { path: '/compare', title: '对比', icon: 'Switch' },
  { path: '/annotation', title: '在线标注', icon: 'EditPen' },
  { path: '/settings', title: '设置', icon: 'Setting' },
  { path: '/users', title: '用户管理', icon: 'User', adminOnly: true },
]

const visibleMenus = computed(() => menus.filter((m) => !m.adminOnly || auth.isAdmin))

const currentTitle = computed(() => String(route.meta.title || ''))

async function onLogout() {
  try {
    await ElMessageBox.confirm('确定要退出登录吗？', '退出登录', {
      confirmButtonText: '退出',
      cancelButtonText: '取消',
      type: 'warning',
    })
  } catch {
    return
  }
  auth.logout()
}

function onMenuSelect(path: string) {
  router.push(path)
}
</script>

<template>
  <el-container class="layout">
    <el-aside width="220px" class="aside">
      <div class="logo">
        <span class="logo-text">TrainEye</span>
      </div>
      <el-menu :default-active="activeMenu" class="menu" @select="onMenuSelect">
        <el-menu-item v-for="m in visibleMenus" :key="m.path" :index="m.path">
          <el-icon><component :is="m.icon" /></el-icon>
          <span>{{ m.title }}</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-title">{{ currentTitle }}</div>
        <div class="header-right">
          <span class="username">
            <el-icon><UserFilled /></el-icon>
            {{ auth.user?.username || '未登录' }}
          </span>
          <el-tag v-if="auth.isAdmin" size="small" type="danger">管理员</el-tag>
          <el-button link type="danger" @click="onLogout">
            <el-icon><SwitchButton /></el-icon>&nbsp;退出
          </el-button>
        </div>
      </el-header>

      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.layout {
  height: 100%;
}

.aside {
  background: #001529;
  display: flex;
  flex-direction: column;
}

.logo {
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}

.logo-text {
  font-size: 18px;
  font-weight: 600;
  letter-spacing: 1px;
}

.menu {
  border-right: none;
  background: transparent;
  flex: 1;
  --el-menu-text-color: rgba(255, 255, 255, 0.65);
  --el-menu-hover-text-color: #fff;
  --el-menu-active-color: #fff;
  --el-menu-bg-color: #001529;
  --el-menu-hover-bg-color: #001529;
}

.menu :deep(.el-menu-item.is-active) {
  background: var(--el-color-primary);
}

.header {
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #e4e7ed;
}

.header-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.username {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: #606266;
  font-size: 14px;
}

.main {
  padding: 16px;
  overflow: auto;
}
</style>
