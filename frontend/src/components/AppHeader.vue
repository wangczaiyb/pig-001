<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowDown, User } from '@element-plus/icons-vue'
import { useAuthStore } from '../stores/auth'
const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const open = ref(false)
const displayName = computed(() => auth.user?.real_name || auth.user?.username || 'User')
const nav = computed(() => {
  const items = [
    { to: '/', label: 'Home' }, { to: '/enhancers', label: 'Enhancers' },
    { to: '/genes', label: 'Genes & Transcripts' }, { to: '/multiomics', label: 'Multi-omics' },
    { to: '/network', label: 'Networks' }, { to: '/genome-browser', label: 'Genome Browser' }
  ]
  if (auth.hasRole(['super_admin', 'admin', 'teacher'])) items.push({ to: '/admin/data', label: 'Data Management' })
  items.push({ to: '/downloads', label: 'Downloads' }, { to: '/help', label: 'Help' })
  return items
})
function isActive(path: string) {
  return path === '/' ? route.path === '/' : route.path.startsWith(path)
}
async function logout() {
  await auth.logout()
  ElMessage.success('You have been signed out.')
  router.push('/login')
}
</script>

<template>
  <header class="header">
    <div class="header-inner">
      <router-link class="brand" to="/">
        <span class="brand-mark"><b>NEAU</b><i>1948</i></span>
        <span class="brand-copy">
          <small>NORTHEAST AGRICULTURAL UNIVERSITY</small>
          <strong>Pig Enhancer Regulatory Database</strong>
        </span>
      </router-link>
      <button class="mobile-toggle" aria-label="Toggle navigation" @click="open = !open">Menu</button>
      <nav :class="{ open }" aria-label="Primary navigation">
        <router-link v-for="item in nav" :key="item.to" :to="item.to" :class="{ active: isActive(item.to) }" @click="open = false">{{ item.label }}</router-link>
      </nav>
      <div class="account-area">
        <router-link v-if="!auth.isLoggedIn" class="login-link" to="/login"><span class="status-dot"></span>Sign in</router-link>
        <el-dropdown v-else trigger="click" @command="(path:string) => path === 'logout' ? logout() : router.push(path)">
          <button class="user-button"><el-icon><User /></el-icon><span>{{ displayName }}</span><el-icon><ArrowDown /></el-icon></button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="/profile">Profile</el-dropdown-item>
              <template v-if="auth.isAdmin()">
                <el-dropdown-item divided command="/admin/users">User Management</el-dropdown-item>
                <el-dropdown-item command="/admin/login-logs">Sign-in Logs</el-dropdown-item>
                <el-dropdown-item command="/admin/operation-logs">Audit Logs</el-dropdown-item>
              </template>
              <el-dropdown-item divided command="logout">Sign out</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>
  </header>
</template>

<style scoped lang="scss">
.header {
  position: fixed;
  z-index: 100;
  inset: 0 0 auto;
  height: 78px;
  color: #fff;
  background: rgba(5, 47, 35, .97);
  border-top: 3px solid #c8a45a;
  border-bottom: 1px solid rgba(255, 255, 255, .12);
  box-shadow: 0 8px 24px rgba(3, 37, 27, .14);
  backdrop-filter: blur(16px);
}
.header-inner { width: min(1480px, calc(100% - 40px)); height: 75px; margin: auto; display: flex; align-items: center; }
.brand { height: 100%; display: flex; align-items: center; gap: 12px; margin-right: 26px; white-space: nowrap; }
.brand-mark {
  position: relative;
  width: 46px;
  height: 46px;
  display: grid;
  place-content: center;
  border: 1px solid rgba(238, 221, 174, .72);
  border-radius: 50%;
  color: #f7f0dc;
  font-family: Georgia, serif;
  line-height: .9;
  text-align: center;
}
.brand-mark::after { content: ""; position: absolute; inset: 4px; border: 1px solid rgba(238, 221, 174, .24); border-radius: 50%; }
.brand-mark b { font-size: 10px; letter-spacing: .05em; }
.brand-mark i { margin-top: 3px; color: #d5bc78; font-size: 7px; font-style: normal; letter-spacing: .11em; }
.brand-copy { display: grid; gap: 4px; }
.brand strong { font-family: "Noto Serif SC", "Songti SC", serif; font-size: 16px; letter-spacing: .06em; }
.brand small { order: -1; color: #a9c5b6; font-size: 9px; letter-spacing: .1em; }
nav { align-self: stretch; display: flex; align-items: center; gap: 2px; }
nav a {
  position: relative;
  display: flex;
  align-items: center;
  height: 40px;
  padding: 0 11px;
  color: #bdd1c6;
  border-radius: 7px;
  font-size: 12px;
  transition: color .18s, background .18s;
}
nav a::after { content: ""; position: absolute; left: 50%; right: 50%; bottom: 2px; height: 2px; border-radius: 2px; background: #d8b967; transition: left .18s, right .18s; }
nav a:hover { color: #fff; background: rgba(255, 255, 255, .06); }
nav a.active { color: #fff; background: rgba(255, 255, 255, .09); }
nav a.active::after { left: 12px; right: 12px; }
.account-area { margin-left: auto; padding-left: 12px; white-space: nowrap; }
.login-link {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  height: 38px;
  padding: 0 14px;
  color: #f7f1df;
  border: 1px solid rgba(216, 185, 103, .52);
  border-radius: 8px;
  font-size: 12px;
  font-weight: 600;
}
.login-link:hover { background: rgba(216, 185, 103, .12); }
.status-dot { width: 6px; height: 6px; border-radius: 50%; background: #d8b967; box-shadow: 0 0 0 3px rgba(216, 185, 103, .14); }
.user-button { display: flex; align-items: center; gap: 7px; height: 38px; padding: 0 11px; color: #f2f7f4; background: rgba(255, 255, 255, .07); border: 1px solid rgba(255, 255, 255, .18); border-radius: 8px; cursor: pointer; }
.user-button .el-icon:last-child { color: #99b8a8; font-size: 10px; }
.mobile-toggle { display: none; }
@media (max-width: 1320px) {
  .brand { margin-right: 10px; }
  nav a { padding: 0 7px; font-size: 11px; }
  .brand small { display: none; }
}
@media (max-width: 1050px) {
  .header-inner { width: calc(100% - 28px); }
  .mobile-toggle { display: block; margin-left: auto; color: #fff; background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.25); border-radius: 7px; padding: 8px 11px; }
  nav { display: none; position: absolute; top: 75px; left: 0; right: 0; height: auto; padding: 10px 14px 14px; flex-direction: column; align-items: stretch; background: #073d2c; box-shadow: 0 16px 28px rgba(4,38,27,.2); }
  nav.open { display: flex; }
  nav a { min-height: 42px; padding: 0 16px; }
  nav a.active::after { display: none; }
  .account-area { margin-left: 10px; }
}
@media (max-width: 520px) {
  .brand-copy small { display: none; }
  .brand strong { font-size: 14px; }
  .brand-mark { width: 40px; height: 40px; }
  .login-link { padding: 0 10px; }
  .user-button span { display: none; }
}
</style>
