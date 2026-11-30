import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import { loginApi, logoutApi, meApi } from '../api/auth'
import type { AuthUser } from '../types'

const TOKEN_KEY = 'perdb_access_token'
const USER_KEY = 'perdb_auth_user'

function savedUser(): AuthUser | null {
  try { return JSON.parse(localStorage.getItem(USER_KEY) || 'null') }
  catch { return null }
}

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem(TOKEN_KEY) || '')
  const user = ref<AuthUser | null>(savedUser())
  const roles = computed(() => user.value?.roles || [])
  const permissions = computed(() => user.value?.permissions || [])
  const isLoggedIn = computed(() => Boolean(token.value && user.value))

  function persist(nextToken: string, nextUser: AuthUser | null) {
    token.value = nextToken
    user.value = nextUser
    if (nextToken) localStorage.setItem(TOKEN_KEY, nextToken)
    else localStorage.removeItem(TOKEN_KEY)
    if (nextUser) localStorage.setItem(USER_KEY, JSON.stringify(nextUser))
    else localStorage.removeItem(USER_KEY)
  }

  async function login(username: string, password: string) {
    const { data } = await loginApi(username, password)
    persist(data.access_token, data.user)
    return data.user as AuthUser
  }

  function clearSession() { persist('', null) }

  async function logout() {
    try { if (token.value) await logoutApi() } catch { /* 本地会话仍需清除 */ } finally { clearSession() }
  }

  async function fetchCurrentUser() {
    if (!token.value) return null
    try {
      const { data } = await meApi()
      persist(token.value, data)
      return data as AuthUser
    } catch (error) {
      persist('', null)
      throw error
    }
  }

  function hasRole(roleCodes: string | string[]) {
    const expected = Array.isArray(roleCodes) ? roleCodes : [roleCodes]
    return expected.some(code => roles.value.includes(code))
  }
  function hasPermission(code: string) { return permissions.value.includes('*') || permissions.value.includes(code) }
  function isAdmin() { return hasRole(['admin', 'super_admin']) }
  function isSuperAdmin() { return hasRole('super_admin') }

  return { token, user, roles, permissions, isLoggedIn, login, logout, clearSession, fetchCurrentUser, hasRole, hasPermission, isAdmin, isSuperAdmin }
})
