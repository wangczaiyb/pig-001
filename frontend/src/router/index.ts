import { createRouter, createWebHistory } from 'vue-router'
import MainLayout from '../layouts/MainLayout.vue'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '../stores/auth'
import pinia from '../stores/pinia'

const router = createRouter({
  history: createWebHistory(),
  scrollBehavior: () => ({ top: 0 }),
  routes: [
  { path: '/login', name: 'login', component: () => import('../views/Login.vue') },
  {
    path: '/', component: MainLayout, children: [
      { path: '', name: 'home', component: () => import('../views/Home.vue') },
      { path: 'enhancers', name: 'enhancers', component: () => import('../views/EnhancerSearch.vue') },
      { path: 'genes', name: 'genes', component: () => import('../views/GeneTranscript.vue') },
      { path: 'multiomics', name: 'multiomics', component: () => import('../views/MultiOmics.vue') },
      { path: 'network', name: 'network', component: () => import('../views/NetworkVisualization.vue') },
      { path: 'genome-browser', name: 'GenomeBrowser', component: () => import('../views/GenomeBrowser.vue') },
      { path: 'downloads', name: 'downloads', component: () => import('../views/Download.vue') },
      { path: 'help', name: 'help', component: () => import('../views/Help.vue') },
      { path: 'detail', name: 'detail', component: () => import('../views/Detail.vue') },
      { path: 'profile', name: 'profile', component: () => import('../views/Profile.vue'), meta: { requiresAuth: true } },
      { path: 'admin/users', name: 'admin-users', component: () => import('../views/UserManagement.vue'), meta: { requiresAuth: true, adminOnly: true } },
      { path: 'admin/data', name: 'DataManagement', component: () => import('../views/admin/data/DataManagement.vue'), meta: { requiresAuth: true, roles: ['super_admin', 'admin', 'teacher'] } },
      { path: 'admin/login-logs', name: 'login-logs', component: () => import('../views/LoginLogs.vue'), meta: { requiresAuth: true, adminOnly: true } },
      { path: 'admin/operation-logs', name: 'operation-logs', component: () => import('../views/OperationLogs.vue'), meta: { requiresAuth: true, adminOnly: true } }
    ]
  }]
})

router.beforeEach(async to => {
  const auth = useAuthStore(pinia)
  if (auth.token && !auth.user) {
    try { await auth.fetchCurrentUser() } catch { /* 拦截器会清理无效会话 */ }
  }
  if (to.name === 'login' && auth.isLoggedIn) return '/'
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.meta.adminOnly && !auth.isAdmin()) {
    ElMessage.warning('You do not have permission to access this administration page.')
    return '/'
  }
  const allowedRoles = to.meta.roles as string[] | undefined
  if (allowedRoles?.length && !auth.hasRole(allowedRoles)) {
    ElMessage.warning('Your account role does not permit access to this page.')
    return '/'
  }
  return true
})

export default router
