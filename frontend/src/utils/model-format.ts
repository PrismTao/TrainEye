/** 模型类型显示文本 */
export function getModelTypeDisplay(type: string, name?: string, path?: string): string {
  if (type && type !== 'custom') return type
  const source = name || path || ''
  const lower = source.toLowerCase()
  if (lower.includes('yoloe')) return 'yoloe'
  for (const n of ['8n', '8s', '8m', '8l', '8x']) {
    if (lower.includes(`yolo${n}`)) return `yolov${n}`
  }
  for (const n of ['11n', '11s', '11m', '11l', '11x']) {
    if (lower.includes(`yolo${n}`)) return `yolov${n}`
  }
  return '自定义'
}

/** 模型来源显示文本 */
export function modelSourceText(source: string): string {
  switch (source) {
    case 'training':
      return '训练产出'
    case 'pruned':
      return '剪枝产出'
    case 'default':
      return '预置'
    case 'external':
      return '外部导入'
    case 'upload':
      return '上传'
    default:
      return source || '未知'
  }
}

/** 任务类型显示文本 */
export function modelTaskText(task: string): string {
  switch (task) {
    case 'detect':
      return '目标检测'
    case 'segment':
      return '实例分割'
    case 'classify':
      return '图像分类'
    case 'pose':
      return '姿态估计'
    case 'obb':
      return '旋转框'
    default:
      return task || '未知'
  }
}

/** 触发浏览器下载 Blob */
export function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

/** 格式化参数量(如 11545040 -> 11.5M) */
export function formatParams(params?: number): string {
  if (params == null || Number.isNaN(params)) return '-'
  if (params >= 1e9) return `${(params / 1e9).toFixed(2)}B`
  if (params >= 1e6) return `${(params / 1e6).toFixed(2)}M`
  if (params >= 1e3) return `${(params / 1e3).toFixed(1)}K`
  return String(params)
}
