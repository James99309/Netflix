import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '../api'

export const useAuthStore = defineStore('auth', () => {
  const user = ref(JSON.parse(localStorage.getItem('netflex_user') || 'null'))
  const token = ref(localStorage.getItem('netflex_token') || '')

  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')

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
      const data = await api.get('/api/auth/me')
      user.value = data
      localStorage.setItem('netflex_user', JSON.stringify(data))
    } catch {
      logout()
    }
  }

  return { user, token, isLoggedIn, isAdmin, login, logout, fetchMe }
})
