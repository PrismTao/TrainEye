import http from '@/api/http'

/**
 * 通用 multipart 上传。
 * @param url 接口路径(以 / 开头,自动拼接到 /api 下)
 * @param data 表单字段;File/Blob 值会被追加到 FormData
 * @param onProgress 上传进度回调(0-100)
 */
export async function uploadMultipart(
  url: string,
  data: Record<string, unknown>,
  onProgress?: (percent: number) => void,
): Promise<unknown> {
  const formData = new FormData()
  for (const [key, value] of Object.entries(data)) {
    if (value == null) continue
    formData.append(key, value as string | Blob)
  }
  const res = await http.post(url, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (e) => {
      if (onProgress && e.total) {
        onProgress(Math.round((e.loaded / e.total) * 100))
      }
    },
  })
  return res.data
}
