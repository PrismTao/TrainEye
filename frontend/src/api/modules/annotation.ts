import http from '@/api/http'

/** YOLO 归一化标注 */
export interface YoloAnnotation {
  class_id: number
  x_center: number
  y_center: number
  width: number
  height: number
}

export interface AnnotationProject {
  id: string
  name: string
  description?: string | null
  dataset_id?: string | null
  classes: string[]
  class_keypoints?: Record<string, unknown> | null
  image_directory?: string | null
  project_type: string
  status: string
  created_at?: string | null
  updated_at?: string | null
}

export interface ImageAnnotation {
  id: string
  project_id: string
  image_path: string
  image_name: string
  annotations: YoloAnnotation[]
  is_completed: boolean
  created_at?: string | null
  updated_at?: string | null
}

export interface ProjectStats {
  total_images: number
  completed_images: number
  in_progress: number
}

export interface CreateProjectPayload {
  name: string
  description?: string
  project_type: string
  classes: string[]
  image_directory?: string
  import_original_annotations?: boolean
}

/** 项目列表 */
export async function listProjects(): Promise<AnnotationProject[]> {
  const res = await http.get<AnnotationProject[]>('/annotation/projects/')
  return res.data
}

/** 项目详情 */
export async function getProject(id: string): Promise<AnnotationProject> {
  const res = await http.get<AnnotationProject>(`/annotation/projects/${id}`)
  return res.data
}

/** 创建项目(JSON) */
export async function createProject(payload: CreateProjectPayload): Promise<AnnotationProject> {
  const res = await http.post<AnnotationProject>('/annotation/projects/', payload)
  return res.data
}

/** 创建项目(上传 ZIP) */
export async function createProjectWithUpload(
  payload: Record<string, unknown>,
  onProgress?: (percent: number) => void,
): Promise<AnnotationProject> {
  const formData = new FormData()
  for (const [key, value] of Object.entries(payload)) {
    if (value == null) continue
    if (Array.isArray(value)) formData.append(key, JSON.stringify(value))
    else formData.append(key, value as string | Blob)
  }
  const res = await http.post<AnnotationProject>('/annotation/projects/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (e) => {
      if (onProgress && e.total) onProgress(Math.round((e.loaded / e.total) * 100))
    },
  })
  return res.data
}

/** 删除项目 */
export async function deleteProject(id: string): Promise<void> {
  await http.delete(`/annotation/projects/${id}`)
}

/** 项目统计 */
export async function getProjectStats(id: string): Promise<ProjectStats> {
  const res = await http.get<ProjectStats>(`/annotation/projects/${id}/stats`)
  return res.data
}

/** 项目图片列表 */
export async function getProjectImages(id: string, skip = 0, limit = 200): Promise<ImageAnnotation[]> {
  const res = await http.get<ImageAnnotation[]>(`/annotation/projects/${id}/images`, {
    params: { skip, limit },
  })
  return res.data
}

/** 单张图片标注 */
export async function getImageAnnotation(imageId: string): Promise<ImageAnnotation> {
  const res = await http.get<ImageAnnotation>(`/annotation/images/${imageId}`)
  return res.data
}

/** 保存图片标注 */
export async function updateImageAnnotation(
  imageId: string,
  payload: { annotations: YoloAnnotation[]; is_completed?: boolean },
): Promise<ImageAnnotation> {
  const res = await http.put<ImageAnnotation>(`/annotation/images/${imageId}`, payload)
  return res.data
}

/** 图片文件 URL */
export function imageFileUrl(projectId: string, imageId: string): string {
  return `/api/annotation/projects/${projectId}/images/${imageId}/file`
}

/** 自动标注 */
export async function autoAnnotateImage(
  imageId: string,
  payload: Record<string, unknown>,
): Promise<ImageAnnotation> {
  const res = await http.post<ImageAnnotation>(`/annotation/images/${imageId}/auto-annotate`, payload)
  return res.data
}

/** 扫描目录图片 */
export async function scanProjectImages(projectId: string): Promise<{ message?: string }> {
  const res = await http.post<{ message?: string }>(`/annotation/projects/${projectId}/scan`)
  return res.data
}

/** 导出标注 */
export async function exportProject(
  projectId: string,
  payload: Record<string, unknown>,
): Promise<{ message?: string }> {
  const res = await http.post<{ message?: string }>(`/annotation/projects/${projectId}/export`, payload)
  return res.data
}

/** 标记全部完成 */
export async function markAllCompleted(projectId: string): Promise<{ message?: string }> {
  const res = await http.post<{ message?: string }>(`/annotation/projects/${projectId}/mark-all-completed`)
  return res.data
}

/** 合并项目 */
export async function mergeProjects(
  targetId: string,
  sourceIds: string[],
): Promise<{ message?: string }> {
  const res = await http.post<{ message?: string }>('/annotation/merge-projects', {
    target_project_id: targetId,
    source_project_ids: sourceIds,
  })
  return res.data
}
