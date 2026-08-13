import http from '@/api/http'
import { triggerBlobDownload } from '@/utils/model-format'

export interface ModelItem {
  id: string
  name: string
  description?: string | null
  path: string
  type: string
  task: string
  source: string
  created_at?: string | null
}

export interface PrunableModule {
  name: string
  type: string
  prunable: boolean
  params?: number
  submodules?: PrunableModule[]
}

export interface ModelStructure {
  model_type?: string
  structure?: {
    total_params?: number
    total_modules?: number
    prunable_modules?: PrunableModule[]
    modules?: PrunableModule[]
  }
}

export interface ImportDefaultResult {
  success: boolean
  total: number
  imported: number
  skipped: number
}

export interface PrunePayload {
  modules_to_prune: string[]
  prune_type: 'unstructured' | 'structured'
  prune_method: string
  prune_ratio: number
  new_model_name: string
}

export interface PruneResult {
  success: boolean
  message?: string
  pruning_details?: {
    summary?: {
      successfully_pruned?: number
      failed_attempts?: number
      skipped_modules?: number
    }
  }
}

export interface OnnxDownloadResult {
  blob: Blob
  originalMb: number | null
  slimmedMb: number | null
  reductionPercent: number | null
}

export async function listModels(): Promise<ModelItem[]> {
  const res = await http.get<ModelItem[]>('/models/')
  return res.data
}

export async function deleteModel(id: string, deleteFile: boolean): Promise<void> {
  await http.delete(`/models/${id}`, { params: { delete_file: deleteFile } })
}

export async function releaseModel(id: string): Promise<void> {
  await http.post(`/models/${id}/release`)
}

export async function importDefaultModels(): Promise<ImportDefaultResult> {
  const res = await http.post<ImportDefaultResult>('/models/import-default')
  return res.data
}

export async function getModelStructure(id: string): Promise<ModelStructure> {
  const res = await http.get<ModelStructure>(`/models/${id}/structure`)
  return res.data
}

export async function pruneModel(id: string, payload: PrunePayload): Promise<PruneResult> {
  const res = await http.post<PruneResult>(`/models/${id}/prune`, payload)
  return res.data
}

/** ONNX 下载:返回 blob 与文件大小信息 */
export async function downloadOnnx(id: string): Promise<OnnxDownloadResult> {
  const res = await http.get<Blob>(`/models/${id}/download/onnx`, {
    responseType: 'blob',
    headers: { Accept: 'application/octet-stream' },
  })
  const blob = res.data
  // 尝试从响应头解析大小信息(后端可能携带)
  const headers = res.headers
  let originalMb: number | null = null
  let slimmedMb: number | null = null
  let reductionPercent: number | null = null
  if (headers['x-original-mb'] != null) originalMb = Number(headers['x-original-mb'])
  if (headers['x-slimmed-mb'] != null) slimmedMb = Number(headers['x-slimmed-mb'])
  if (headers['x-reduction-percent'] != null) reductionPercent = Number(headers['x-reduction-percent'])
  return { blob, originalMb, slimmedMb, reductionPercent }
}

export { triggerBlobDownload }
