<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules, type UploadFile } from 'element-plus'
import {
  createProjectFromExisting,
  createProjectWithUpload,
  deleteProject,
  expandProjectData,
  exportToDataset,
  getProjectStats,
  listProjects,
  mergeProjects,
  scanProjectImages,
  type AnnotationProject,
  type ProjectStats,
} from '@/api/modules/annotation'
import http, { getErrorMessage } from '@/api/http'
import { triggerBlobDownload } from '@/utils/model-format'

const router = useRouter()
const loading = ref(false)
const projects = ref<AnnotationProject[]>([])
const statsMap = ref<Record<string, ProjectStats>>({})

// ===== 展示层:类型视觉元数据(不影响业务) =====
interface TypeMeta {
  label: string
  icon: string
  gradient: string
  color: string
  soft: string
}

const TYPE_META: Record<string, TypeMeta> = {
  detection: {
    label: '目标检测',
    icon: 'Aim',
    gradient: 'linear-gradient(135deg, #2f54eb 0%, #40a9ff 100%)',
    color: '#2f54eb',
    soft: 'rgba(47, 84, 235, 0.10)',
  },
  segmentation: {
    label: '实例分割',
    icon: 'Stamp',
    gradient: 'linear-gradient(135deg, #722ed1 0%, #b37feb 100%)',
    color: '#722ed1',
    soft: 'rgba(114, 46, 209, 0.10)',
  },
  obb: {
    label: '旋转框',
    icon: 'Crop',
    gradient: 'linear-gradient(135deg, #d46b08 0%, #ffa940 100%)',
    color: '#d46b08',
    soft: 'rgba(212, 107, 8, 0.10)',
  },
  pose: {
    label: '关键点·姿态估计',
    icon: 'Position',
    gradient: 'linear-gradient(135deg, #08979c 0%, #36cfc9 100%)',
    color: '#08979c',
    soft: 'rgba(8, 121, 156, 0.10)',
  },
}

const DEFAULT_META: TypeMeta = {
  label: '标注项目',
  icon: 'Picture',
  gradient: 'linear-gradient(135deg, #5b8ff9 0%, #61a0a8 100%)',
  color: '#5b8ff9',
  soft: 'rgba(91, 143, 249, 0.10)',
}

function typeMeta(t: string): TypeMeta {
  return TYPE_META[t] ?? DEFAULT_META
}

async function loadProjects() {
  loading.value = true
  try {
    projects.value = await listProjects()
    const map: Record<string, ProjectStats> = {}
    await Promise.all(
      projects.value.map(async (p) => {
        try {
          map[p.id] = await getProjectStats(p.id)
        } catch {
          // 单个统计失败不影响列表
        }
      }),
    )
    statsMap.value = map
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载标注项目失败'))
  } finally {
    loading.value = false
  }
}

function statsOf(project: AnnotationProject): ProjectStats {
  return statsMap.value[project.id] ?? { total_images: 0, completed_images: 0, in_progress: 0 }
}

/** 状态文本(与原版一致:按 stats 计算,而非 project.status) */
function statusOf(project: AnnotationProject): { text: string; type: 'success' | 'warning' | 'info' } {
  const stats = statsOf(project)
  if (stats.completed_images === stats.total_images && stats.total_images > 0) {
    return { text: '已完成', type: 'success' }
  }
  if (stats.completed_images > 0) {
    return { text: '进行中', type: 'warning' }
  }
  return { text: '未开始', type: 'info' }
}

function progressOf(project: AnnotationProject): number {
  return Math.round(statsOf(project).progress_percentage ?? 0)
}

// ===== 操作(对齐原版) =====

/** 开始标注:打开标注工作区(原版为新窗口打开 annotation.html) */
function onStartAnnotate(project: AnnotationProject) {
  const route = router.resolve(`/annotation/${project.id}`)
  window.open(route.href, '_blank')
}

/** 扫描图片(带确认框,对齐原版) */
async function onScan(project: AnnotationProject) {
  try {
    await ElMessageBox.confirm(
      '确定要扫描项目图片吗？这将重新扫描图片目录并更新图片列表。',
      '扫描项目图片',
      { confirmButtonText: '扫描', cancelButtonText: '取消', type: 'info' },
    )
  } catch {
    return
  }
  try {
    const res = await scanProjectImages(project.id)
    ElMessage.success(res.message || '图片扫描完成')
    void loadProjects()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '扫描项目图片失败'))
  }
}

/** 导出标注:响应为 zip 则直接下载(对齐原版参数) */
async function onExport(project: AnnotationProject) {
  try {
    const res = await http.post<Blob>(
      `/annotation/projects/${project.id}/export`,
      { format: 'yolo', include_images: true, split_data: false },
      { responseType: 'blob' },
    )
    const contentType = String(res.headers['content-type'] || '')
    if (contentType.includes('application/zip') || res.data instanceof Blob) {
      triggerBlobDownload(res.data, `annotations_project_${project.id}.zip`)
      ElMessage.success('标注数据导出成功，文件已下载')
    } else {
      ElMessage.success('标注数据导出成功')
    }
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '导出标注失败'))
  }
}

/** 导出为数据集 */
const exportDsVisible = ref(false)
const exportDsTarget = ref<AnnotationProject | null>(null)
const exportingDs = ref(false)
const exportDsForm = reactive({ dataset_name: '', dataset_description: '' })

function onOpenExportToDataset(project: AnnotationProject) {
  exportDsTarget.value = project
  exportDsForm.dataset_name = `${project.name}_dataset`
  exportDsForm.dataset_description = ''
  exportDsVisible.value = true
}

async function onExportToDataset() {
  if (!exportDsTarget.value) return
  if (!exportDsForm.dataset_name.trim()) {
    ElMessage.warning('请输入数据集名称')
    return
  }
  exportingDs.value = true
  try {
    const res = await exportToDataset(exportDsTarget.value.id, {
      dataset_name: exportDsForm.dataset_name.trim(),
      dataset_description: exportDsForm.dataset_description.trim(),
    })
    ElMessage.success(res.message || '导出为数据集成功')
    exportDsVisible.value = false
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '导出为数据集失败'))
  } finally {
    exportingDs.value = false
  }
}

/** 扩充数据 */
const expandVisible = ref(false)
const expandTarget = ref<AnnotationProject | null>(null)
const expanding = ref(false)
const expandProgress = ref(0)
const expandForm = reactive({
  zip_file: undefined as File | undefined,
  import_original_annotations: false,
})

function onOpenExpand(project: AnnotationProject) {
  expandTarget.value = project
  expandForm.zip_file = undefined
  expandForm.import_original_annotations = false
  expandProgress.value = 0
  expandVisible.value = true
}

function onExpandFileChange(uploadFile: UploadFile) {
  expandForm.zip_file = uploadFile.raw
}

async function onExpand() {
  if (!expandTarget.value) return
  if (!expandForm.zip_file) {
    ElMessage.warning('请选择ZIP文件')
    return
  }
  if (!expandForm.zip_file.name.toLowerCase().endsWith('.zip')) {
    ElMessage.warning('请选择ZIP格式的文件')
    return
  }
  expanding.value = true
  try {
    const res = await expandProjectData(
      expandTarget.value.id,
      expandForm.zip_file,
      expandForm.import_original_annotations,
      (p) => {
        expandProgress.value = p
      },
    )
    ElMessage.success(res.message || '项目数据扩充成功')
    expandVisible.value = false
    void loadProjects()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '扩充失败'))
  } finally {
    expanding.value = false
  }
}

/** 删除 */
async function onDelete(project: AnnotationProject) {
  try {
    await ElMessageBox.confirm(
      '确定要删除这个标注项目吗？这将删除所有相关的标注数据。',
      '删除标注项目',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await deleteProject(project.id)
    ElMessage.success('标注项目删除成功')
    void loadProjects()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '删除标注项目失败'))
  }
}

// ===== 创建项目(对齐原版:3种图片来源 + 导入原标注 + pose 关键点) =====
const createVisible = ref(false)
const createFormRef = ref<FormInstance>()
const creating = ref(false)
const createUploadProgress = ref(0)
const createUploadStatus = ref('')
const createImportResult = ref<Record<string, unknown> | null>(null)
const availableDatasets = ref<{ id: string; name: string; classes?: string[]; status?: string }[]>([])

const createForm = reactive({
  name: '',
  description: '',
  project_type: 'detection',
  image_source: 'upload',
  zip_file: undefined as File | undefined,
  dataset_id: '',
  image_directory: '',
  import_original_annotations: false,
  classesText: '',
  global_keypoints_count: 1,
})

interface ClassKeypointItem {
  class_name: string
  keypoints: string[]
}

const classKeypointItems = ref<ClassKeypointItem[]>([{ class_name: '', keypoints: [''] }])

const createRules: FormRules = {
  name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
}

/** 是否为上传ZIP + 导入原标注(类别可空) */
function classesCanBeEmpty(): boolean {
  return createForm.image_source === 'upload' && createForm.import_original_annotations
}

async function loadDatasetsForCreate() {
  try {
    const res = await http.get<{ id: string; name: string; classes?: string[]; status?: string }[]>('/datasets/')
    availableDatasets.value = (Array.isArray(res.data) ? res.data : []).filter(
      (d) => !d.status || d.status === 'available',
    )
  } catch {
    availableDatasets.value = []
  }
}

/** 选择数据集后自动填充类别与图片目录(对齐原版) */
function onDatasetSelected() {
  const ds = availableDatasets.value.find((d) => d.id === createForm.dataset_id)
  if (ds) {
    if (ds.classes?.length) {
      createForm.classesText = ds.classes.join('\n')
    }
    createForm.image_directory = `datasets/${ds.name}/train/images`
  }
}

function onOpenCreate() {
  createVisible.value = true
  createForm.name = ''
  createForm.description = ''
  createForm.project_type = 'detection'
  createForm.image_source = 'upload'
  createForm.zip_file = undefined
  createForm.dataset_id = ''
  createForm.image_directory = ''
  createForm.import_original_annotations = false
  createForm.classesText = ''
  createForm.global_keypoints_count = 1
  createImportResult.value = null
  createUploadProgress.value = 0
  createUploadStatus.value = ''
  classKeypointItems.value = [{ class_name: '', keypoints: [''] }]
  void loadDatasetsForCreate()
}

function onCreateFileChange(uploadFile: UploadFile) {
  createForm.zip_file = uploadFile.raw
}

function addKeypointClass() {
  classKeypointItems.value.push({ class_name: '', keypoints: Array(createForm.global_keypoints_count).fill('') })
}

function removeKeypointClass(index: number) {
  classKeypointItems.value.splice(index, 1)
}

function onKeypointCountChange(count: number) {
  classKeypointItems.value = classKeypointItems.value.map((item) => {
    const kps = item.keypoints.slice(0, count)
    while (kps.length < count) kps.push('')
    return { ...item, keypoints: kps }
  })
}

/** 校验并收集关键点配置(class_keypoints) */
function collectClassKeypoints(): { class_name: string; keypoints_count: number; keypoints: string[] }[] | null {
  const count = createForm.global_keypoints_count
  if (count <= 0) {
    ElMessage.warning('关键点数量必须大于0')
    return null
  }
  const data: { class_name: string; keypoints_count: number; keypoints: string[] }[] = []
  for (const item of classKeypointItems.value) {
    const className = item.class_name.trim()
    if (!className) continue
    if (item.keypoints.length !== count) {
      ElMessage.warning(`类别 "${className}" 设定的关键点数量为 ${count}，但实际输入了 ${item.keypoints.length} 个关键点，请调整数量！`)
      return null
    }
    const keypoints: string[] = []
    for (let i = 0; i < item.keypoints.length; i++) {
      const name = (item.keypoints[i] || '').trim()
      if (!name) {
        ElMessage.warning(`类别 "${className}" 的第 ${i + 1} 个关键点不能为空！`)
        return null
      }
      keypoints.push(name)
    }
    data.push({ class_name: className, keypoints_count: count, keypoints })
  }
  if (data.length === 0) {
    ElMessage.warning('请至少添加一个类别和关键点配置')
    return null
  }
  return data
}

function buildImportResultText(result: Record<string, unknown>): string {
  const lines: string[] = []
  lines.push(`- 发现图片: ${result.total_images ?? 0}`)
  lines.push(`- 成功匹配标注图片: ${result.matched_image_count ?? result.matched_annotations ?? 0}`)
  lines.push(`- 无标注图片: ${result.unannotated_images ?? 0}`)
  const parsed = result.parsed_classes
  if (Array.isArray(parsed) && parsed.length > 0) {
    lines.push(`- 解析类别: ${parsed.join(', ')}`)
  }
  if (Array.isArray(result.errors) && result.errors.length > 0) {
    lines.push(`- 导入错误: ${result.errors.length} 项`)
  }
  if (result.total_processed_annotations !== undefined) {
    lines.push(`- 总标注数: ${result.total_processed_annotations}`)
  }
  return lines.join('\n')
}

async function onCreate() {
  if (!createFormRef.value) return
  await createFormRef.value.validate()
  if (!createForm.name.trim()) {
    ElMessage.warning('请输入项目名称')
    return
  }

  // 收集类别与关键点配置
  let classes: string[] = []
  let classKeypoints: { class_name: string; keypoints_count: number; keypoints: string[] }[] | null = null

  if (createForm.project_type === 'pose') {
    classKeypoints = collectClassKeypoints()
    if (!classKeypoints) return
    classes = classKeypoints.map((item) => item.class_name)
  } else if (!classesCanBeEmpty()) {
    classes = createForm.classesText
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean)
    if (classes.length === 0) {
      ElMessage.warning('请至少输入一个类别')
      return
    }
  }

  creating.value = true
  createImportResult.value = null
  try {
    if (createForm.image_source === 'upload') {
      if (!createForm.zip_file) {
        ElMessage.warning('请选择图片ZIP文件')
        return
      }
      createUploadStatus.value = '创建中...'
      const payload: Record<string, unknown> = {
        name: createForm.name,
        description: createForm.description,
        project_type: createForm.project_type,
        import_original_annotations: createForm.import_original_annotations,
        images_zip: createForm.zip_file,
      }
      if (!createForm.import_original_annotations) {
        payload.classes = classes
      }
      if (classKeypoints) payload.class_keypoints = classKeypoints
      const data = await createProjectWithUpload(payload, (p) => {
        createUploadProgress.value = p
      })
      createUploadStatus.value = '创建成功'
      const importResult = (data as unknown as { import_result?: Record<string, unknown> }).import_result
      if (importResult) {
        createImportResult.value = importResult
        ElMessageBox.alert(`标注项目创建成功！\n\n导入结果：\n${buildImportResultText(importResult)}`, '创建成功', {
          type: 'info',
          confirmButtonText: '确定',
        }).catch(() => {})
      } else {
        ElMessage.success('标注项目创建成功')
      }
    } else {
      const payload: {
        name: string
        description?: string
        project_type: string
        classes: string[]
        class_keypoints?: unknown
        dataset_id?: string
        image_directory?: string
        import_original_annotations?: boolean
      } = {
        name: createForm.name,
        description: createForm.description,
        project_type: createForm.project_type,
        classes,
        import_original_annotations: createForm.import_original_annotations,
      }
      if (classKeypoints) payload.class_keypoints = classKeypoints
      if (createForm.image_source === 'dataset') {
        if (!createForm.dataset_id) {
          ElMessage.warning('请选择数据集')
          return
        }
        payload.dataset_id = createForm.dataset_id
      } else {
        if (!createForm.image_directory.trim()) {
          ElMessage.warning('请填写图片目录')
          return
        }
        payload.image_directory = createForm.image_directory
      }
      const data = await createProjectFromExisting(payload)
      const importResult = (data as unknown as { import_result?: Record<string, unknown> }).import_result
      if (importResult) {
        ElMessageBox.alert(`标注项目创建成功！\n\n导入结果：\n${buildImportResultText(importResult)}`, '创建成功', {
          type: 'info',
          confirmButtonText: '确定',
        }).catch(() => {})
      } else {
        ElMessage.success('标注项目创建成功')
      }
    }
    createVisible.value = false
    void loadProjects()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '创建标注项目失败'))
  } finally {
    creating.value = false
  }
}

// ===== 合并项目(对齐原版:类型过滤 + 同类型多选 + 删除源项目 + 重名处理) =====
const mergeVisible = ref(false)
const merging = ref(false)
const mergeProjectsList = ref<AnnotationProject[]>([])
const mergeStatsMap = ref<Record<string, ProjectStats>>({})
const mergeForm = reactive({
  target_project_name: '',
  filter_type: '',
  source_ids: [] as string[],
  delete_source_projects: false,
  duplicate_handling: 'rename',
})

const mergeTypeOptions = [
  { label: '全部类型', value: '' },
  { label: '目标检测', value: 'detection' },
  { label: '实例分割', value: 'segmentation' },
  { label: '旋转框', value: 'obb' },
  { label: '关键点·姿态估计', value: 'pose' },
]

function onOpenMerge() {
  mergeVisible.value = true
  mergeForm.target_project_name = ''
  mergeForm.filter_type = ''
  mergeForm.source_ids = []
  mergeForm.delete_source_projects = false
  mergeForm.duplicate_handling = 'rename'
  void loadProjectsForMerge()
}

async function loadProjectsForMerge() {
  try {
    const all = await listProjects()
    const filtered = mergeForm.filter_type ? all.filter((p) => p.project_type === mergeForm.filter_type) : all
    mergeProjectsList.value = filtered
    const map: Record<string, ProjectStats> = {}
    await Promise.all(
      filtered.map(async (p) => {
        try {
          map[p.id] = await getProjectStats(p.id)
        } catch {
          map[p.id] = { total_images: 0, completed_images: 0, in_progress: 0 }
        }
      }),
    )
    mergeStatsMap.value = map
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载项目列表失败'))
  }
}

function mergeStatsOf(p: AnnotationProject): ProjectStats {
  return mergeStatsMap.value[p.id] ?? { total_images: 0, completed_images: 0, in_progress: 0 }
}

async function onMerge() {
  if (!mergeForm.target_project_name.trim()) {
    ElMessage.warning('请输入新项目名称')
    return
  }
  if (mergeForm.source_ids.length === 0) {
    ElMessage.warning('请选择要合并的项目')
    return
  }
  // 校验所选项目类型一致
  const selected = mergeProjectsList.value.filter((p) => mergeForm.source_ids.includes(p.id))
  const types = new Set(selected.map((p) => p.project_type))
  if (types.size > 1) {
    ElMessage.error('错误：所选项目类型不一致，无法合并')
    return
  }
  merging.value = true
  try {
    const result = await mergeProjects({
      target_project_name: mergeForm.target_project_name.trim(),
      source_project_ids: mergeForm.source_ids,
      delete_source_projects: mergeForm.delete_source_projects,
      duplicate_handling: mergeForm.duplicate_handling as 'rename' | 'overwrite' | 'skip',
    })
    let message = '合并完成！\n'
    message += `- 创建新项目: ${result.new_project_name ?? '-'}\n`
    message += `- 合并了 ${result.merged_projects_count ?? 0} 个项目\n`
    message += `- 总计 ${result.total_images_count ?? 0} 张图片\n`
    if (result.conflicts && result.conflicts.length > 0) {
      message += `\n警告：发现 ${result.conflicts.length} 个文件名冲突，已自动重命名解决冲突。`
    }
    message += `\n${mergeForm.delete_source_projects ? '已删除原始项目。' : '保留了原始项目。'}`
    ElMessageBox.alert(message, '合并完成', { type: 'info', confirmButtonText: '确定' }).catch(() => {})
    mergeVisible.value = false
    void loadProjects()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '合并标注项目失败'))
  } finally {
    merging.value = false
  }
}

// ===== SAM3 配置(对齐原版:模型下拉列表) =====
const sam3Visible = ref(false)
const sam3Saving = ref(false)
const sam3Validating = ref(false)
const sam3Models = ref<{ path: string; name: string; type: string }[]>([])
const sam3Form = reactive({
  model_path: '',
  imgsz: 1024,
  half_precision: true,
})

async function loadSam3Models() {
  try {
    const res = await http.get<{ path: string; name: string; type: string }[]>('/models/type/sam3')
    sam3Models.value = Array.isArray(res.data) ? res.data : []
  } catch {
    sam3Models.value = []
  }
}

async function onOpenSam3Config() {
  sam3Visible.value = true
  void loadSam3Models()
  try {
    const res = await http.get<{ config?: { model_path: string; imgsz: number; half_precision: boolean } }>(
      '/sam3/check_config',
    )
    const cfg = res.data.config
    if (cfg) {
      sam3Form.model_path = cfg.model_path
      sam3Form.imgsz = cfg.imgsz
      sam3Form.half_precision = cfg.half_precision
    }
  } catch {
    // 保持默认配置
  }
}

async function onSam3Save() {
  sam3Saving.value = true
  try {
    await http.post('/sam3/save_config', {
      model_path: sam3Form.model_path,
      imgsz: sam3Form.imgsz,
      half_precision: sam3Form.half_precision,
    })
    ElMessage.success('SAM3 配置已保存')
    sam3Visible.value = false
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '保存失败'))
  } finally {
    sam3Saving.value = false
  }
}

async function onSam3Validate() {
  sam3Validating.value = true
  try {
    const res = await http.post<{ success?: boolean; message?: string }>('/sam3/validate', {
      model_path: sam3Form.model_path,
      imgsz: sam3Form.imgsz,
      half_precision: sam3Form.half_precision,
    })
    if (res.data.success) {
      ElMessage.success(res.data.message || 'SAM3 配置验证通过')
    } else {
      ElMessage.warning(res.data.message || '验证未通过')
    }
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '验证失败'))
  } finally {
    sam3Validating.value = false
  }
}

onMounted(loadProjects)
</script>

<template>
  <div class="annotation-page">
    <!-- 页头 -->
    <div class="page-header">
      <div class="header-left">
        <h2 class="page-title">
          在线标注
          <span class="title-accent" />
        </h2>
        <p class="page-subtitle">创建和管理标注项目，进行图像标注</p>
      </div>
      <div class="header-actions">
        <el-button class="btn-secondary" @click="onOpenSam3Config">
          <el-icon><Operation /></el-icon>&nbsp;SAM3配置
        </el-button>
        <el-button class="btn-secondary" @click="onOpenMerge">
          <el-icon><Intersect /></el-icon>&nbsp;合并标注项目
        </el-button>
        <el-button class="btn-primary-grad" @click="onOpenCreate">
          <el-icon><Plus /></el-icon>&nbsp;创建标注项目
        </el-button>
      </div>
    </div>

    <!-- 加载骨架 -->
    <div v-if="loading" class="card-grid">
      <div v-for="i in 6" :key="i" class="skeleton-card">
        <el-skeleton animated :rows="4" />
      </div>
    </div>

    <!-- 空状态 -->
    <div v-else-if="projects.length === 0" class="empty-state">
      <div class="empty-illustration">
        <el-icon size="64" color="#c0c4cc"><Picture /></el-icon>
      </div>
      <h3 class="empty-title">还没有标注项目</h3>
      <p class="empty-desc">创建一个标注项目，开始为你的数据集添加标注</p>
      <el-button type="primary" class="btn-primary-grad" @click="onOpenCreate">
        <el-icon><Plus /></el-icon>&nbsp;创建第一个标注项目
      </el-button>
    </div>

    <!-- 项目卡片网格 -->
    <div v-else class="card-grid">
      <div v-for="project in projects" :key="project.id" class="project-card">
        <!-- 渐变封面 -->
        <div class="card-cover" :style="{ background: typeMeta(project.project_type).gradient }">
          <div class="cover-noise" />
          <div class="cover-top">
            <span class="type-badge">
              <el-icon :size="13"><component :is="typeMeta(project.project_type).icon" /></el-icon>
              {{ typeMeta(project.project_type).label }}
            </span>
            <el-tag size="small" :type="statusOf(project).type" effect="dark" class="status-tag">
              {{ statusOf(project).text }}
            </el-tag>
          </div>
          <div class="cover-icon">
            <el-icon :size="42" color="rgba(255,255,255,0.85)">
              <component :is="typeMeta(project.project_type).icon" />
            </el-icon>
          </div>
        </div>

        <!-- 卡片主体 -->
        <div class="card-body">
          <h3 class="project-name" :title="project.name">{{ project.name }}</h3>
          <p class="project-desc" :title="project.description || '暂无描述'">
            {{ project.description || '暂无描述' }}
          </p>

          <!-- 类别标签 -->
          <div class="class-tags">
            <span
              v-for="(cls, idx) in (project.classes || []).slice(0, 4)"
              :key="idx"
              class="class-chip"
              :style="{ background: typeMeta(project.project_type).soft, color: typeMeta(project.project_type).color }"
            >
              {{ cls }}
            </span>
            <span v-if="(project.classes || []).length > 4" class="class-chip more">
              +{{ project.classes.length - 4 }}
            </span>
            <span v-if="(project.classes || []).length === 0" class="class-chip muted">无类别</span>
          </div>

          <!-- 统计 + 进度 -->
          <div class="meta-row">
            <div class="stat-group">
              <div class="stat-item">
                <el-icon color="#909399"><Picture /></el-icon>
                <span>{{ statsOf(project).total_images || 0 }}</span>
                <em>图片</em>
              </div>
              <div class="stat-item">
                <el-icon color="#67c23a"><CircleCheck /></el-icon>
                <span>{{ statsOf(project).completed_images || 0 }}</span>
                <em>已完成</em>
              </div>
              <div class="stat-item">
                <el-icon color="#409eff"><Collection /></el-icon>
                <span>{{ (project.classes || []).length }}</span>
                <em>类别</em>
              </div>
            </div>
            <div class="progress-wrap">
              <div class="progress-text">
                <span class="progress-num">{{ progressOf(project) }}%</span>
                <span class="progress-label">完成率</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 操作 -->
        <div class="card-actions">
          <el-button class="start-btn" :style="{ background: typeMeta(project.project_type).gradient, border: 'none' }" @click="onStartAnnotate(project)">
            <el-icon><EditPen /></el-icon>&nbsp;开始标注
          </el-button>
          <div class="icon-actions">
            <el-tooltip content="扫描图片" placement="top">
              <el-button circle class="icon-btn" @click="onScan(project)">
                <el-icon><Refresh /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="导出标注" placement="top">
              <el-button circle class="icon-btn" @click="onExport(project)">
                <el-icon><Download /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="导出为数据集" placement="top">
              <el-button circle class="icon-btn" @click="onOpenExportToDataset(project)">
                <el-icon><FolderAdd /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="扩充数据" placement="top">
              <el-button circle class="icon-btn" @click="onOpenExpand(project)">
                <el-icon><Expand /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip content="删除" placement="top">
              <el-button circle class="icon-btn danger" @click="onDelete(project)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </el-tooltip>
          </div>
        </div>
      </div>
    </div>

    <!-- 功能说明 -->
    <div class="help-panel">
      <div class="help-header">
        <el-icon :size="18" color="#409eff"><InfoFilled /></el-icon>
        <span>功能说明</span>
      </div>
      <div class="help-body">
        <div class="help-row">
          <div class="help-col">
            <h4 class="help-title">基本操作说明</h4>
            <ul>
              <li><kbd>A</kbd> / <kbd>D</kbd> - 切换图片</li>
              <li><kbd>W</kbd> / <kbd>S</kbd> - 切换类别</li>
              <li><kbd>1-9</kbd> - 选择类别</li>
              <li><kbd>鼠标滚轮</kbd> - 放大缩小图片</li>
            </ul>
          </div>
          <div class="help-col">
            <h4 class="help-title">其他操作</h4>
            <ul>
              <li><kbd>G</kbd> - 辅助线开关</li>
              <li><kbd>空格</kbd> - 切换到抓手</li>
              <li><kbd>Ctrl+鼠标点击</kbd> - 选中标注</li>
              <li><kbd>Delete</kbd> - 删除选中标注</li>
            </ul>
          </div>
        </div>

        <el-divider content-position="center"><span class="divider-text">标注模式说明</span></el-divider>

        <div class="help-section">
          <h4 class="help-title">实例分割标注说明</h4>
          <p><strong>标注流程：</strong>选择类别后点击画布开始进行多边形标注，双击最后一点或按回车键完成多边形闭合。</p>
          <p><strong>编辑已有标注：</strong>按住键盘 ctrl+点击选中已标注的多边形后，可移动、删除当前标注或移动顶点，编辑过程 ctrl 键不能松开。</p>
          <p><strong>注意事项：</strong>保存前确保所有多边形已正确闭合，未闭合的多边形将无法保存。</p>
        </div>

        <div class="help-section">
          <h4 class="help-title">SAM3功能说明</h4>
          <p><strong>配置：</strong>第一次配置建议验证一次，如果首次验证通过，后期修改模型地址（文件没变只是更改地址）分辨率、半精度可以不用验证直接保存。</p>
          <p><strong>使用：</strong>实例分割标注界面点击启用SAM3、选择工具后点击或者框选需要分割的位置，点击执行分割，点击关闭SAM3后可以切换回手动实例分割工具。</p>
          <p><strong>快捷键：</strong>启用SAM3后，键盘 <kbd>F</kbd> 可以快速打开文本提示框。</p>
        </div>

        <div class="help-section">
          <h4 class="help-title">旋转框OBB标注说明</h4>
          <p><strong>注意事项：</strong>完成标注后，在矩形框的两侧有旋转按钮，点击拖动可以进行旋转操作。</p>
          <p><strong>快捷键：</strong>选中标注后，<kbd>Q</kbd>、<kbd>E</kbd> 可以分别进行逆时针和顺时针 5° 的旋转。</p>
        </div>

        <div class="help-section">
          <h4 class="help-title">关键点Pose标注说明</h4>
          <p><strong>标注流程：</strong>矩形框模式（快捷键 <kbd>Q</kbd>）、关键点模式（快捷键 <kbd>E</kbd>），先切换为矩形框模式进行矩形框标注，在框内添加关键点。</p>
          <p><strong>关键点约束：</strong>关键点必须位于矩形框内部，拖拽时会自动限制在框内范围。重叠的框内进行关键点标注会提示用户选择需要标注的准确矩形框。</p>
          <p><strong>可见性控制：</strong>在列表中对关键点进行可见性选项控制，标注关键点不足设置的数量时，导出的标注文件会自动补0并且可见性也补0。</p>
          <p><strong>注意事项：</strong>每个类别有预定义的关键点数量限制，请按照配置顺序添加关键点。</p>
        </div>
      </div>
    </div>

    <!-- 创建项目(对齐原版:图片来源 + 导入原标注 + pose 关键点) -->
    <el-dialog v-model="createVisible" title="创建标注项目" width="600px" :close-on-click-modal="false">
      <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-width="120px">
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="createForm.name" placeholder="标注项目名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="createForm.description" type="textarea" :rows="2" placeholder="可选" />
        </el-form-item>
        <el-form-item label="项目类型">
          <el-select v-model="createForm.project_type" style="width: 100%">
            <el-option label="目标检测 (Detection)" value="detection" />
            <el-option label="实例分割 (Segmentation)" value="segmentation" />
            <el-option label="旋转框 (OBB)" value="obb" />
            <el-option label="关键点·姿态估计 (Pose)" value="pose" />
          </el-select>
        </el-form-item>

        <!-- 图片来源 -->
        <el-form-item label="图片来源">
          <el-radio-group v-model="createForm.image_source">
            <el-radio-button value="upload">上传ZIP</el-radio-button>
            <el-radio-button value="dataset">已有数据集</el-radio-button>
            <el-radio-button value="directory">服务器目录</el-radio-button>
          </el-radio-group>
        </el-form-item>

        <template v-if="createForm.image_source === 'upload'">
          <el-form-item label="图片ZIP文件">
            <el-upload :auto-upload="false" :limit="1" accept=".zip" :on-change="onCreateFileChange">
              <el-button><el-icon><Folder /></el-icon>&nbsp;选择 ZIP 文件</el-button>
            </el-upload>
            <div class="form-tip">ZIP 内包含图片及可选的标注文件（labels/ 目录）</div>
          </el-form-item>
        </template>

        <template v-else-if="createForm.image_source === 'dataset'">
          <el-form-item label="选择数据集">
            <el-select v-model="createForm.dataset_id" placeholder="请选择数据集" style="width: 100%" @change="onDatasetSelected">
              <el-option v-for="d in availableDatasets" :key="d.id" :label="d.name" :value="d.id" />
            </el-select>
            <div class="form-tip">选择后自动填充类别与图片目录</div>
          </el-form-item>
        </template>

        <template v-else>
          <el-form-item label="图片目录">
            <el-input v-model="createForm.image_directory" placeholder="如: datasets/xxx/train/images" />
          </el-form-item>
        </template>

        <!-- 导入原标注 -->
        <el-form-item label="导入原标注">
          <el-switch v-model="createForm.import_original_annotations" />
          <span class="form-tip">勾选后从 ZIP/目录中导入已有标注，类别列表可留空（由后端解析）</span>
        </el-form-item>

        <!-- 类别:pose 类型走关键点配置,其他走类别列表 -->
        <template v-if="createForm.project_type !== 'pose'">
          <el-form-item v-if="!classesCanBeEmpty()" label="类别列表">
            <el-input
              v-model="createForm.classesText"
              type="textarea"
              :rows="4"
              placeholder="每行一个类别，如:&#10;person&#10;car"
            />
          </el-form-item>
          <el-alert v-else type="info" :closable="false" class="form-alert">
            已勾选导入原标注，类别将在导入时从标注文件自动解析。
          </el-alert>
        </template>

        <!-- pose 关键点配置 -->
        <template v-else>
          <el-form-item label="关键点数量">
            <el-input-number v-model="createForm.global_keypoints_count" :min="1" :max="50" @change="onKeypointCountChange" />
            <span class="form-tip">所有类别的关键点数量需保持一致</span>
          </el-form-item>
          <el-form-item label="类别关键点">
            <div class="kp-config-list">
              <div v-for="(item, idx) in classKeypointItems" :key="idx" class="kp-config-item">
                <div class="kp-config-header">
                  <el-input v-model="item.class_name" placeholder="类别名称" class="kp-class-input" />
                  <el-button link type="danger" :disabled="classKeypointItems.length <= 1" @click="removeKeypointClass(idx)">
                    <el-icon><Delete /></el-icon>
                  </el-button>
                </div>
                <div class="kp-name-list">
                  <el-input
                    v-for="(_, kpi) in item.keypoints"
                    :key="kpi"
                    v-model="item.keypoints[kpi]"
                    size="small"
                    :placeholder="`关键点 ${kpi + 1}`"
                    class="kp-name-input"
                  />
                </div>
              </div>
              <el-button size="small" type="primary" plain @click="addKeypointClass">
                <el-icon><Plus /></el-icon>&nbsp;添加类别
              </el-button>
            </div>
          </el-form-item>
        </template>

        <el-form-item v-if="creating && createForm.image_source === 'upload'">
          <el-progress :percentage="createUploadProgress" style="width: 100%" />
          <div class="form-tip" style="text-align: center; width: 100%">{{ createUploadStatus }}</div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="creating" @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="onCreate">创建</el-button>
      </template>
    </el-dialog>

    <!-- 导出为数据集 -->
    <el-dialog v-model="exportDsVisible" :title="`导出为数据集 - ${exportDsTarget?.name ?? ''}`" width="480px">
      <el-form label-width="100px">
        <el-form-item label="数据集名称" required>
          <el-input v-model="exportDsForm.dataset_name" placeholder="请输入数据集名称" />
        </el-form-item>
        <el-form-item label="数据集描述">
          <el-input v-model="exportDsForm.dataset_description" type="textarea" :rows="3" placeholder="可选" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="exportDsVisible = false">取消</el-button>
        <el-button type="primary" :loading="exportingDs" @click="onExportToDataset">导出</el-button>
      </template>
    </el-dialog>

    <!-- 扩充数据 -->
    <el-dialog v-model="expandVisible" :title="`扩充数据 - ${expandTarget?.name ?? ''}`" width="520px">
      <el-form label-width="140px">
        <el-form-item label="上传ZIP文件">
          <el-upload :auto-upload="false" :limit="1" accept=".zip" :on-change="onExpandFileChange">
            <el-button><el-icon><Folder /></el-icon>&nbsp;选择 ZIP 文件</el-button>
          </el-upload>
        </el-form-item>
        <el-form-item label="导入原标注">
          <el-switch v-model="expandForm.import_original_annotations" />
        </el-form-item>
        <el-form-item v-if="expanding">
          <el-progress :percentage="expandProgress" style="width: 100%" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="expanding" @click="expandVisible = false">取消</el-button>
        <el-button type="primary" :loading="expanding" @click="onExpand">开始扩充</el-button>
      </template>
    </el-dialog>

    <!-- 合并项目(对齐原版) -->
    <el-dialog v-model="mergeVisible" title="合并标注项目" width="560px">
      <el-form label-width="100px">
        <el-form-item label="新项目名称" required>
          <el-input v-model="mergeForm.target_project_name" placeholder="请输入合并后新项目名称" />
        </el-form-item>
        <el-form-item label="项目类型过滤">
          <div class="merge-filter-row">
            <el-select v-model="mergeForm.filter_type" style="width: 100%" @change="loadProjectsForMerge">
              <el-option v-for="opt in mergeTypeOptions" :key="opt.value" :label="opt.label" :value="opt.value" />
            </el-select>
            <el-button :disabled="merging" @click="loadProjectsForMerge">
              <el-icon><Refresh /></el-icon>&nbsp;刷新
            </el-button>
          </div>
        </el-form-item>
        <el-form-item label="选择项目">
          <div class="merge-hint">必须选择相同类型的项目进行合并</div>
          <div class="merge-project-list">
            <el-checkbox-group v-model="mergeForm.source_ids" class="merge-checkbox-group">
              <el-checkbox v-for="p in mergeProjectsList" :key="p.id" :value="p.id" class="merge-checkbox">
                <span class="merge-project-name">{{ p.name }}</span>
                <el-tag size="small" type="primary" effect="plain">{{ typeMeta(p.project_type).label }}</el-tag>
                <span class="merge-project-stats">
                  {{ (p.classes || []).length }} 类别, {{ mergeStatsOf(p).total_images }} 图片 ({{ mergeStatsOf(p).completed_images }} 已标注)
                </span>
              </el-checkbox>
            </el-checkbox-group>
            <el-empty v-if="mergeProjectsList.length === 0" description="该类型下暂无项目" :image-size="50" />
          </div>
        </el-form-item>
        <el-form-item label="剪切模式">
          <el-switch v-model="mergeForm.delete_source_projects" />
          <span class="form-tip">勾选则合并后删除被合并的原始项目；不勾选则保留（复制模式）</span>
        </el-form-item>
        <el-form-item label="重名处理">
          <el-select v-model="mergeForm.duplicate_handling" style="width: 100%">
            <el-option label="改名（自动添加数字后缀）" value="rename" />
            <el-option label="覆盖（替换已有文件）" value="overwrite" />
            <el-option label="跳过（不合并重名文件）" value="skip" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="merging" @click="mergeVisible = false">取消</el-button>
        <el-button type="primary" :loading="merging" @click="onMerge">开始合并</el-button>
      </template>
    </el-dialog>

    <!-- SAM3 配置(对齐原版:模型下拉列表) -->
    <el-dialog v-model="sam3Visible" title="SAM3 配置" width="520px">
      <el-form label-width="120px">
        <el-form-item label="选择模型">
          <el-select v-model="sam3Form.model_path" placeholder="从已注册模型中选择" clearable filterable style="width: 100%">
            <el-option v-for="m in sam3Models" :key="m.path" :label="`${m.name} (${m.type})`" :value="m.path" />
          </el-select>
          <div class="form-tip">选择后自动填充模型路径；也可手动输入路径</div>
        </el-form-item>
        <el-form-item label="模型路径">
          <el-input v-model="sam3Form.model_path" placeholder="SAM3 模型文件路径" />
        </el-form-item>
        <el-form-item label="分辨率 (imgsz)">
          <el-input-number v-model="sam3Form.imgsz" :min="256" :step="128" />
        </el-form-item>
        <el-form-item label="半精度">
          <el-switch v-model="sam3Form.half_precision" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button :disabled="sam3Saving" @click="sam3Visible = false">取消</el-button>
        <el-button :loading="sam3Validating" @click="onSam3Validate">验证</el-button>
        <el-button type="primary" :loading="sam3Saving" @click="onSam3Save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.annotation-page {
  padding: 20px;
}

/* ===== 页头 ===== */
.page-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  margin-bottom: 20px;
  gap: 16px;
  flex-wrap: wrap;
}

.page-title {
  margin: 0;
  font-size: 22px;
  font-weight: 700;
  color: #1f2d3d;
  display: flex;
  align-items: center;
  gap: 10px;
  letter-spacing: 0.5px;
}

.title-accent {
  display: inline-block;
  width: 32px;
  height: 5px;
  border-radius: 3px;
  background: linear-gradient(90deg, #2f54eb, #40a9ff);
}

.page-subtitle {
  margin: 6px 0 0;
  color: #909399;
  font-size: 13px;
}

.header-actions {
  display: flex;
  gap: 10px;
}

.btn-primary-grad {
  background: linear-gradient(135deg, #2f54eb, #40a9ff);
  border: none;
  color: #fff;
  font-weight: 500;
  box-shadow: 0 4px 12px rgba(47, 84, 235, 0.3);
  transition: all 0.2s;
}

.btn-primary-grad:hover {
  transform: translateY(-1px);
  box-shadow: 0 6px 16px rgba(47, 84, 235, 0.4);
  color: #fff;
}

.btn-secondary {
  border-color: #dcdfe6;
  color: #606266;
  background: #fff;
}

.btn-secondary:hover {
  color: #2f54eb;
  border-color: #2f54eb;
  background: rgba(47, 84, 235, 0.04);
}

/* ===== 卡片网格 ===== */
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(330px, 1fr));
  gap: 20px;
}

.project-card {
  background: #fff;
  border-radius: 14px;
  border: 1px solid #ebeef5;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition:
    transform 0.25s ease,
    box-shadow 0.25s ease,
    border-color 0.25s ease;
}

.project-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 28px rgba(31, 45, 61, 0.12);
  border-color: #e4e7ed;
}

/* 封面 */
.card-cover {
  position: relative;
  height: 96px;
  padding: 12px 16px;
  overflow: hidden;
}

.cover-noise {
  position: absolute;
  inset: 0;
  background-image: radial-gradient(circle at 20% 30%, rgba(255, 255, 255, 0.18) 0, transparent 45%),
    radial-gradient(circle at 85% 70%, rgba(255, 255, 255, 0.12) 0, transparent 40%);
  pointer-events: none;
}

.cover-top {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.type-badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  background: rgba(255, 255, 255, 0.22);
  backdrop-filter: blur(4px);
  color: #fff;
  font-size: 12px;
  font-weight: 500;
  padding: 3px 10px;
  border-radius: 999px;
}

.status-tag {
  border: none;
}

.cover-icon {
  position: absolute;
  right: 18px;
  bottom: 10px;
  opacity: 0.9;
}

/* 主体 */
.card-body {
  padding: 14px 16px 0;
  flex: 1;
}

.project-name {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
  color: #1f2d3d;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.project-desc {
  margin: 4px 0 0;
  font-size: 12.5px;
  color: #909399;
  line-height: 1.5;
  max-height: 38px;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}

.class-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

.class-chip {
  font-size: 11.5px;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 500;
}

.class-chip.more {
  background: #f0f2f5;
  color: #909399;
}

.class-chip.muted {
  background: #f0f2f5;
  color: #c0c4cc;
}

/* 统计 + 进度 */
.meta-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 14px;
  padding-top: 12px;
  border-top: 1px dashed #ebeef5;
  gap: 12px;
}

.stat-group {
  display: flex;
  gap: 10px;
  min-width: 0;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 3px;
  font-size: 13px;
  color: #303133;
  font-weight: 500;
  white-space: nowrap;
}

.stat-item em {
  font-style: normal;
  font-size: 11px;
  color: #909399;
  font-weight: 400;
}

.progress-wrap {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}

.progress-text {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
}

.progress-num {
  font-size: 15px;
  font-weight: 700;
  color: #1f2d3d;
  line-height: 1.2;
}

.progress-label {
  font-size: 10.5px;
  color: #909399;
}

/* 操作 */
.card-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px 14px;
}

.start-btn {
  flex: 1;
  color: #fff;
  font-weight: 500;
  box-shadow: 0 3px 10px rgba(0, 0, 0, 0.12);
  transition: transform 0.2s, box-shadow 0.2s;
}

.start-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 5px 14px rgba(0, 0, 0, 0.18);
  color: #fff;
}

.icon-actions {
  display: flex;
  gap: 4px;
  flex-shrink: 0;
}

/* 覆盖 Element Plus 相邻按钮默认 margin-left */
.icon-actions .el-button + .el-button {
  margin-left: 4px;
}

.icon-btn {
  border-color: #e4e7ed;
  color: #606266;
  transition: all 0.15s;
  width: 32px;
  height: 32px;
  padding: 0;
}

.icon-btn:hover {
  border-color: #2f54eb;
  color: #2f54eb;
  background: rgba(47, 84, 235, 0.04);
}

.icon-btn.danger:hover {
  border-color: #f56c6c;
  color: #f56c6c;
  background: rgba(245, 108, 108, 0.04);
}

/* ===== 骨架 ===== */
.skeleton-card {
  background: #fff;
  border-radius: 14px;
  border: 1px solid #ebeef5;
  padding: 20px;
}

/* ===== 空状态 ===== */
.empty-state {
  background: #fff;
  border-radius: 14px;
  border: 1px dashed #dcdfe6;
  padding: 64px 24px;
  text-align: center;
}

.empty-illustration {
  width: 96px;
  height: 96px;
  margin: 0 auto 16px;
  border-radius: 50%;
  background: linear-gradient(135deg, #f0f2f5, #fafafa);
  display: flex;
  align-items: center;
  justify-content: center;
}

.empty-title {
  margin: 0 0 6px;
  font-size: 17px;
  color: #1f2d3d;
}

.empty-desc {
  margin: 0 0 20px;
  color: #909399;
  font-size: 13px;
}

/* ===== 功能说明 ===== */
.help-panel {
  margin-top: 24px;
  background: #fff;
  border-radius: 14px;
  border: 1px solid #ebeef5;
  overflow: hidden;
}

.help-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 13px 20px;
  font-weight: 600;
  color: #1f2d3d;
  font-size: 14px;
  background: linear-gradient(90deg, rgba(47, 84, 235, 0.05), transparent);
  border-bottom: 1px solid #ebeef5;
}

.help-body {
  padding: 16px 20px 20px;
}

.help-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 24px;
}

.help-title {
  margin: 6px 0;
  font-size: 13.5px;
  color: #1f2d3d;
  font-weight: 600;
}

.help-section p {
  margin: 4px 0;
  line-height: 1.8;
  color: #606266;
  font-size: 13px;
}

.help-body ul {
  margin: 0;
  padding-left: 18px;
  line-height: 2;
  color: #606266;
  font-size: 13px;
}

.divider-text {
  color: #909399;
  font-size: 12.5px;
  letter-spacing: 1px;
}

kbd {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 4px;
  background: #f0f2f5;
  border: 1px solid #dcdfe6;
  border-bottom-width: 2px;
  font-size: 11.5px;
  font-family: inherit;
  color: #303133;
}

/* ===== 响应式 ===== */
@media (max-width: 768px) {
  .annotation-page {
    padding: 14px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .header-actions {
    width: 100%;
    flex-wrap: wrap;
  }

  .help-row {
    grid-template-columns: 1fr;
    gap: 0;
  }
}

/* ===== 表单辅助样式 ===== */
.form-tip {
  width: 100%;
  color: #909399;
  font-size: 12px;
  line-height: 1.5;
  margin-top: 4px;
}

.form-alert {
  width: 100%;
}

/* 关键点配置 */
.kp-config-list {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.kp-config-item {
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 10px;
  background: #fafbfc;
}

.kp-config-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}

.kp-class-input {
  flex: 1;
}

.kp-name-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(120px, 1fr));
  gap: 6px;
}

/* 合并项目 */
.merge-filter-row {
  display: flex;
  gap: 8px;
  width: 100%;
}

.merge-hint {
  width: 100%;
  color: #909399;
  font-size: 12px;
  margin-bottom: 6px;
}

.merge-project-list {
  width: 100%;
  max-height: 280px;
  overflow-y: auto;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 8px;
}

.merge-checkbox-group {
  display: flex;
  flex-direction: column;
  width: 100%;
}

.merge-checkbox {
  height: auto;
  padding: 6px 8px;
  margin-right: 0;
  border-radius: 6px;
  display: flex;
  align-items: center;
}

.merge-checkbox:hover {
  background: #f5f7fa;
}

.merge-checkbox :deep(.el-checkbox__label) {
  display: flex;
  align-items: center;
  gap: 8px;
  white-space: normal;
  line-height: 1.4;
}

.merge-project-name {
  font-weight: 500;
  color: #303133;
}

.merge-project-stats {
  color: #909399;
  font-size: 12px;
}
</style>
