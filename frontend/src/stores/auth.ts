import { defineStore } from 'pinia'
import http from '@/api/http'

export interface CurrentUser {
  id: number
  username: string
  role: string
  email?: string | null
}

interface LoginResult {
  access_token: string
  token_type: string
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null as CurrentUser | null,
    token: localStorage.getItem('access_token') || '',
  }),
  getters: {
    isLoggedIn: (state) => !!state.token,
    isAdmin: (state) => state.user?.role?.toLowerCase() === 'admin',
  },
  actions: {
    setToken(token: string, tokenType = 'bearer') {
      this.token = token
      localStorage.setItem('access_token', token)
      localStorage.setItem('token_type', tokenType)
    },
    clearToken() {
      this.token = ''
      this.user = null
      localStorage.removeItem('access_token')
      localStorage.removeItem('token_type')
    },
    async login(username: string, password: string): Promise<void> {
      const form = new URLSearchParams()
      form.append('username', username)
      form.append('password', password)
      const res = await http.post<LoginResult>('/auth/token', form, {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      })
      this.setToken(res.data.access_token, res.data.token_type)
      await this.fetchCurrentUser()
    },
    async fetchCurrentUser(): Promise<void> {
      if (!this.token) return
      const res = await http.get<CurrentUser>('/auth/users/me')
      this.user = res.data
    },
    logout() {
      this.clearToken()
      window.location.href = '/login'
    },
  },
})
