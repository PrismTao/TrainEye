import axios, { AxiosError } from 'axios'
import { ElMessage } from 'element-plus'

export interface ApiErrorBody {
  detail?: string | { msg?: string }[]
  message?: string
  error?: string
}

const http = axios.create({
  baseURL: '/api',
  timeout: 120000,
})

// 请求拦截:注入 Bearer token
http.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  const tokenType = localStorage.getItem('token_type') || 'bearer'
  if (token) {
    config.headers.Authorization = `${tokenType} ${token}`
  }
  return config
})

// 响应拦截:统一错误处理 + 401 登出
http.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorBody>) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token')
      localStorage.removeItem('token_type')
      if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  },
)

/** 从错误对象提取可读信息,用于 ElMessage 展示 */
export function getErrorMessage(error: unknown, fallback: string): string {
  if (axios.isAxiosError<ApiErrorBody>(error)) {
    const data = error.response?.data
    if (data) {
      if (typeof data.detail === 'string') return data.detail
      if (typeof data.message === 'string') return data.message
      if (typeof data.error === 'string') return data.error
      if (Array.isArray(data.detail)) {
        const first = data.detail[0]
        if (first?.msg) return first.msg
      }
    }
    if (error.code === 'ECONNABORTED') return '请求超时,请稍后重试'
    if (!error.response) return '网络错误,请检查服务是否可用'
  }
  if (error instanceof Error && error.message) return error.message
  return fallback
}

export function showApiError(error: unknown, fallback: string): void {
  ElMessage.error(getErrorMessage(error, fallback))
}

export default http
