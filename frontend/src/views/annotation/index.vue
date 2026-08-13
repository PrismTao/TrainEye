<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import {
  createProject,
  deleteProject,
  exportProject,
  listProjects,
  markAllCompleted,
  scanProjectImages,
  type AnnotationProject,
} from '@/api/modules/annotation'
import { getErrorMessage } from '@/api/http'

const router = useRouter()
const loading = ref(false)
const projects = ref<AnnotationProject[]>([])

const projectTypeText: Record<string, string> = {
  detection: '目标检测',
  segmentation: '实例分割',
  obb: '旋转框',
  keypoints: '关键点',
}

const statusText: Record<string, string> = {
  active: '进行中',
  completed: '已完成',
  archived: '已归档',
}

async function loadProjects() {
  loading.value = true
  try {
    projects.value = await listProjects()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取项目列表失败'))
  } finally {
    loading.value = false
  }
}

function onOpen(project: AnnotationProject) {
  router.push(`/annotation/${project.id}`)
}

async function onDelete(project: AnnotationProject) {
  try {
    await ElMessageBox.confirm(`确定要删除标注项目「${project.name}」吗？所有标注数据将一并删除。`, '删除项目', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await deleteProject(project.id)
    ElMessage.success('项目已删除')
    void loadProjects()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '删除失败'))
  }
}

async function onScan(project: AnnotationProject) {
  try {
    const res = await scanProjectImages(project.id)
    ElMessage.success(res.message || '扫描完成')
    void loadProjects()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '扫描失败'))
  }
}

async function onExport(project: AnnotationProject) {
  try {
    await ElMessageBox.confirm(
      '确定要导出该项目的标注吗？将以 YOLO 格式打包下载。',
      '导出标注',
      { confirmButtonText: '导出', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await exportProject(project.id, { format: 'yolo' })
    ElMessage.success('导出任务已创建，可在下载目录查看')
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '导出失败'))
  }
}

async function onMarkAllCompleted(project: AnnotationProject) {
  try {
    await ElMessageBox.confirm(`确定将「${project.name}」所有图片标记为已完成吗？`, '标记全部完成', {
      type: 'warning',
      confirmButtonText: '确定',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await markAllCompleted(project.id)
    ElMessage.success('已全部标记为完成')
    void loadProjects()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '操作失败'))
  }
}

// ===== 创建项目 =====
const createVisible = ref(false)
const createFormRef = ref<FormInstance>()
const creating = ref(false)
const createForm = reactive({
  name: '',
  description: '',
  project_type: 'detection',
  classesText: '',
})

const createRules: FormRules = {
  name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  classesText: [{ required: true, message: '请输入类别(逗号分隔)', trigger: 'blur' }],
}

async function onCreate() {
  if (!createFormRef.value) return
  await createFormRef.value.validate()
  creating.value = true
  try {
    const classes = createForm.classesText
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
    await createProject({
      name: createForm.name,
      description: createForm.description || undefined,
      project_type: createForm.project_type,
      classes,
      image_directory: '',
    })
    ElMessage.success('项目创建成功，请在项目中扫描或上传图片')
    createVisible.value = false
    createForm.name = ''
    createForm.description = ''
    createForm.classesText = ''
    void loadProjects()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '创建失败'))
  } finally {
    creating.value = false
  }
}

onMounted(loadProjects)
</script>

<template>
  <div class="annotation-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">在线标注</h2>
        <p class="page-subtitle">创建标注项目，进行目标检测/分割/关键点标注</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="createVisible = true">
          <el-icon><Plus /></el-icon>&nbsp;创建标注项目
        </el-button>
      </div>
    </div>

    <el-table v-loading="loading" :data="projects" stripe border>
      <el-table-column prop="name" label="项目名称" min-width="160" show-overflow-tooltip />
      <el-table-column label="类型" width="110" align="center">
        <template #default="{ row }">
          <el-tag size="small">{{ projectTypeText[row.project_type] || row.project_type }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="类别" min-width="160">
        <template #default="{ row }">
          <el-tag v-for="(c, i) in (row.classes || []).slice(0, 4)" :key="i" size="small" class="class-tag">
            {{ c }}
          </el-tag>
          <span v-if="(row.classes || []).length > 4" class="more-classes">+{{ row.classes.length - 4 }}</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90" align="center">
        <template #default="{ row }">
          <el-tag size="small" :type="row.status === 'active' ? 'primary' : row.status === 'completed' ? 'success' : 'info'">
            {{ statusText[row.status] || row.status }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="创建时间" width="160">
        <template #default="{ row }">
          {{ row.created_at?.slice(0, 16).replace('T', ' ') ?? '-' }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="280" align="center" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="onOpen(row)">进入标注</el-button>
          <el-button link @click="onScan(row)">扫描</el-button>
          <el-button link type="info" @click="onExport(row)">导出</el-button>
          <el-button link type="success" @click="onMarkAllCompleted(row)">全部完成</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 创建项目对话框 -->
    <el-dialog v-model="createVisible" title="创建标注项目" width="520px" :close-on-click-modal="false">
      <el-form ref="createFormRef" :model="createForm" :rules="createRules" label-width="110px">
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="createForm.name" placeholder="标注项目名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="createForm.description" type="textarea" :rows="2" placeholder="可选" />
        </el-form-item>
        <el-form-item label="项目类型">
          <el-select v-model="createForm.project_type" style="width: 100%">
            <el-option label="目标检测" value="detection" />
            <el-option label="实例分割" value="segmentation" />
            <el-option label="旋转框" value="obb" />
            <el-option label="关键点" value="keypoints" />
          </el-select>
        </el-form-item>
        <el-form-item label="类别" prop="classesText">
          <el-input v-model="createForm.classesText" placeholder="逗号分隔，如: person, car, dog" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="onCreate">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.annotation-page {
  padding: 16px;
}

.class-tag {
  margin-right: 4px;
}

.more-classes {
  color: #909399;
  font-size: 12px;
}
</style>
