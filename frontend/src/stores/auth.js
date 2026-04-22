import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '../api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(JSON.parse(localStorage.getItem('netflex_user') || 'null'))
  const token = ref(localStorage.getItem('netflex_token') || '')

  const isLoggedIn = computed(() => !!token.value)
  // admin 判定: 新系统走 roles 数组,老 JWT 兜底看 user.role
  const roles = computed(() => user.value?.roles || [])
  const permissions = computed(() => user.value?.permissions || [])
  const isAdmin = computed(() =>
    roles.value.includes('admin') || user.value?.role === 'admin'
  )

  function hasPermission(code) {
    if (!code) return true
    if (isAdmin.value) return true
    return permissions.value.includes(code)
  }

  function hasAnyPermission(...codes) {
    if (isAdmin.value) return true
    return codes.some(c => permissions.value.includes(c))
  }

  async function login(account, password) {
    const data = await api.post('/api/auth/login', { account, password })
    token.value = data.token
    user.value = data.user
    localStorage.setItem('netflex_token', data.token)
    localStorage.setItem('netflex_user', JSON.stringify(data.user))
    return data
  }

  function logout() {
    token.value = ''
    user.value = null
    localStorage.removeItem('netflex_token')
    localStorage.removeItem('netflex_user')
    localStorage.removeItem('netflex_project_id')
  }

  async function fetchMe() {
    try {
      // 优先用新 /api/me (带 permissions/roles), 回退到老 /api/auth/me
      const data = await api.get('/api/me').catch(() => api.get('/api/auth/me'))
      user.value = data
      localStorage.setItem('netflex_user', JSON.stringify(data))
    } catch {
      logout()
    }
  }

  return {
    user, token, isLoggedIn, isAdmin, roles, permissions,
    hasPermission, hasAnyPermission,
    login, logout, fetchMe,
  }
})
