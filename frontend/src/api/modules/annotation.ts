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
  progress_percentage?: number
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

/** 从已有图片(数据集/服务器目录)创建项目 */
export async function createProjectFromExisting(
  payload: {
    name: string
    description?: string
    project_type: string
    classes: string[]
    class_keypoints?: unknown
    dataset_id?: string
    image_directory?: string
    import_original_annotations?: boolean
  },
): Promise<AnnotationProject & { import_result?: Record<string, unknown> }> {
  const res = await http.post<AnnotationProject & { import_result?: Record<string, unknown> }>(
    payload.image_directory ? '/annotation/projects/from-directory' : '/annotation/projects/',
    payload,
  )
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
  const res = await http.post<{ message?: string }>(`/annotation/projects/${projectId}/export`, payload, {
    responseType: 'json',
  })
  return res.data
}

/** 标记全部完成 */
export async function markAllCompleted(projectId: string): Promise<{ message?: string }> {
  const res = await http.post<{ message?: string }>(`/annotation/projects/${projectId}/mark-all-completed`)
  return res.data
}

/** 导出为数据集 */
export async function exportToDataset(
  projectId: string,
  payload: { dataset_name: string; dataset_description?: string },
): Promise<{ message?: string; dataset_id?: string }> {
  const formData = new FormData()
  formData.append('dataset_name', payload.dataset_name)
  formData.append('dataset_description', payload.dataset_description ?? '')
  const res = await http.post<{ message?: string; dataset_id?: string }>(
    `/annotation/projects/${projectId}/export-to-dataset`,
    formData,
    { headers: { 'Content-Type': 'multipart/form-data' } },
  )
  return res.data
}

/** 扩充数据(上传 ZIP) */
export async function expandProjectData(
  projectId: string,
  zipFile: File,
  importOriginalAnnotations: boolean,
  onProgress?: (percent: number) => void,
): Promise<{ message?: string }> {
  const formData = new FormData()
  formData.append('zip_file', zipFile)
  formData.append('import_original_annotations', String(importOriginalAnnotations))
  const res = await http.post<{ message?: string }>(`/annotation/projects/${projectId}/expand-data`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (e) => {
      if (onProgress && e.total) onProgress(Math.round((e.loaded / e.total) * 100))
    },
  })
  return res.data
}

/** 合并项目(与原版契约一致) */
export async function mergeProjects(
  payload: {
    target_project_name: string
    source_project_ids: string[]
    delete_source_projects?: boolean
    duplicate_handling?: 'rename' | 'overwrite' | 'skip'
  },
): Promise<{
  message?: string
  new_project_name?: string
  merged_projects_count?: number
  total_images_count?: number
  conflicts?: unknown[]
}> {
  const res = await http.post<{
    message?: string
    new_project_name?: string
    merged_projects_count?: number
    total_images_count?: number
    conflicts?: unknown[]
  }>('/annotation/merge-projects', payload)
  return res.data
}
