import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/login',
      name: 'login',
      component: () => import('@/views/login/index.vue'),
      meta: { public: true },
    },
    {
      path: '/',
      component: () => import('@/layout/MainLayout.vue'),
      children: [
        { path: '', name: 'home', component: () => import('@/views/home/index.vue'), meta: { title: '首页', icon: 'HomeFilled', menu: true } },
        { path: 'annotation', name: 'annotation', component: () => import('@/views/annotation/index.vue'), meta: { title: '在线标注', icon: 'EditPen', menu: true } },
        { path: 'datasets', name: 'datasets', component: () => import('@/views/datasets/index.vue'), meta: { title: '数据集管理', icon: 'FolderOpened', menu: true } },
        { path: 'models', name: 'models', component: () => import('@/views/models/index.vue'), meta: { title: '模型管理', icon: 'Cpu', menu: true } },
        { path: 'training', name: 'training', component: () => import('@/views/training/index.vue'), meta: { title: '训练管理', icon: 'VideoPlay', menu: true } },
        { path: 'detection', name: 'detection', component: () => import('@/views/detection/index.vue'), meta: { title: '模型测试', icon: 'Search', menu: true } },
        { path: 'compare', name: 'compare', component: () => import('@/views/compare/index.vue'), meta: { title: '对比', icon: 'Switch', menu: true } },
        { path: 'annotation/:projectId', name: 'annotation-workspace', component: () => import('@/views/annotation/workspace.vue'), meta: { title: '标注工作区' } },
        { path: 'settings', name: 'settings', component: () => import('@/views/settings/index.vue'), meta: { title: '设置', icon: 'Setting', menu: true } },
        { path: 'users', name: 'users', component: () => import('@/views/users/index.vue'), meta: { title: '用户管理', icon: 'User', adminOnly: true, menu: true } },
      ],
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()
  if (to.meta.public) return true

  if (!auth.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  // 首次进入时拉取用户信息(用于角色判断)
  if (!auth.user) {
    try {
      await auth.fetchCurrentUser()
    } catch {
      auth.clearToken()
      return { name: 'login' }
    }
  }

  if (to.meta.adminOnly && !auth.isAdmin) {
    return { name: 'home' }
  }
  return true
})

export default router
