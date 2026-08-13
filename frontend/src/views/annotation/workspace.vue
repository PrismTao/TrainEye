<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import AnnotationCanvas from '@/components/annotation/AnnotationCanvas.vue'
import {
  autoAnnotateImage,
  getProject,
  getProjectImages,
  imageFileUrl,
  updateImageAnnotation,
  type AnnotationProject,
  type ImageAnnotation,
  type YoloAnnotation,
} from '@/api/modules/annotation'
import { getErrorMessage } from '@/api/http'

const route = useRoute()
const router = useRouter()
const projectId = String(route.params.projectId)
const canvas = ref<InstanceType<typeof AnnotationCanvas>>()

const project = ref<AnnotationProject | null>(null)
const images = ref<ImageAnnotation[]>([])
const currentImage = ref<ImageAnnotation | null>(null)
const currentImageUrl = ref('')
const annotations = ref<YoloAnnotation[]>([])
const currentClassId = ref(0)
const loading = ref(false)
const saving = ref(false)
const dirty = ref(false)

const completedCount = computed(() => images.value.filter((i) => i.is_completed).length)

async function loadProject() {
  try {
    project.value = await getProject(projectId)
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载项目失败'))
  }
}

async function loadImages() {
  loading.value = true
  try {
    images.value = await getProjectImages(projectId)
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '加载图片列表失败'))
  } finally {
    loading.value = false
  }
}

async function selectImage(image: ImageAnnotation) {
  if (dirty.value && currentImage.value && currentImage.value.id !== image.id) {
    await saveCurrent()
  }
  currentImage.value = image
  currentImageUrl.value = imageFileUrl(projectId, image.id)
  annotations.value = Array.isArray(image.annotations) ? image.annotations : []
  dirty.value = false
}

function onAnnotationsChange(v: YoloAnnotation[]) {
  annotations.value = v
  dirty.value = true
  if (currentImage.value) {
    currentImage.value.annotations = v
  }
}

async function saveCurrent() {
  if (!currentImage.value) return
  saving.value = true
  try {
    const updated = await updateImageAnnotation(currentImage.value.id, {
      annotations: annotations.value,
      is_completed: currentImage.value.is_completed,
    })
    currentImage.value = updated
    dirty.value = false
    ElMessage.success('标注已保存')
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '保存失败'))
  } finally {
    saving.value = false
  }
}

async function onToggleCompleted() {
  if (!currentImage.value) return
  currentImage.value.is_completed = !currentImage.value.is_completed
  dirty.value = true
}

async function onAutoAnnotate() {
  if (!currentImage.value) return
  try {
    ElMessage.info('自动标注中，请稍候...')
    const updated = await autoAnnotateImage(currentImage.value.id, {})
    currentImage.value = updated
    annotations.value = Array.isArray(updated.annotations) ? updated.annotations : []
    dirty.value = false
    ElMessage.success(`自动标注完成，共 ${annotations.value.length} 个标注`)
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '自动标注失败'))
  }
}

onMounted(async () => {
  await loadProject()
  await loadImages()
  if (images.value.length > 0) {
    await selectImage(images.value[0])
  }
})
</script>

<template>
  <div class="workspace">
    <!-- 左:图片列表 -->
    <aside class="image-panel">
      <div class="panel-header">
        <span>图片列表</span>
        <el-tag size="small">{{ completedCount }}/{{ images.length }}</el-tag>
      </div>
      <div v-loading="loading" class="image-list">
        <div
          v-for="img in images"
          :key="img.id"
          class="image-item"
          :class="{ active: currentImage?.id === img.id }"
          @click="selectImage(img)"
        >
          <img :src="imageFileUrl(projectId, img.id)" class="thumb" alt="" />
          <div class="image-meta">
            <div class="image-name" :title="img.image_name">{{ img.image_name }}</div>
            <el-tag v-if="img.is_completed" size="small" type="success">完成</el-tag>
            <el-tag v-else size="small" type="info">{{ (img.annotations?.length ?? 0) }} 标注</el-tag>
          </div>
        </div>
        <el-empty v-if="!loading && images.length === 0" description="暂无图片" :image-size="60" />
      </div>
    </aside>

    <!-- 中:画布 -->
    <main class="canvas-panel">
      <div class="canvas-toolbar">
        <span class="project-name">{{ project?.name ?? '标注工作区' }}</span>
        <div class="toolbar-actions">
          <el-button size="small" :loading="saving" type="primary" :disabled="!dirty" @click="saveCurrent">
            保存标注
          </el-button>
          <el-button size="small" type="warning" @click="onAutoAnnotate">自动标注</el-button>
          <el-button size="small" @click="router.push('/annotation')">返回</el-button>
        </div>
      </div>
      <div class="canvas-body">
        <AnnotationCanvas
          v-if="currentImage"
          ref="canvas"
          v-model:annotations="annotations"
          :image-url="currentImageUrl"
          :classes="project?.classes ?? []"
          :current-class-id="currentClassId"
          @update:annotations="onAnnotationsChange"
        />
        <el-empty v-else description="请选择图片开始标注" />
      </div>
    </main>

    <!-- 右:类别/标注面板 -->
    <aside class="class-panel">
      <div class="panel-header">类别选择</div>
      <div class="class-list">
        <div
          v-for="(cls, idx) in project?.classes ?? []"
          :key="idx"
          class="class-item"
          :class="{ active: currentClassId === idx }"
          @click="currentClassId = idx"
        >
          <span class="class-dot" :style="{ background: ['#409eff', '#f56c6c', '#67c23a', '#e6a23c', '#909399', '#9c27b0'][idx % 6] }" />
          <span class="class-name">{{ cls }}</span>
          <el-tag size="small" type="info">{{ idx }}</el-tag>
        </div>
      </div>

      <el-divider />

      <div class="panel-header">
        <span>标注列表</span>
        <el-button link type="danger" size="small" @click="canvas?.deleteSelected?.()">删除选中</el-button>
      </div>
      <div class="annotation-list">
        <div v-for="(ann, idx) in annotations" :key="idx" class="annotation-item">
          <el-tag size="small">{{ project?.classes?.[ann.class_id] ?? ann.class_id }}</el-tag>
          <span class="annotation-size">{{ (ann.width * 100).toFixed(0) }}% × {{ (ann.height * 100).toFixed(0) }}%</span>
        </div>
        <el-empty v-if="annotations.length === 0" description="暂无标注，在画布上拖拽绘制" :image-size="60" />
      </div>

      <el-divider />
      <el-checkbox v-if="currentImage" :model-value="currentImage.is_completed" @change="onToggleCompleted">
        标记为已完成
      </el-checkbox>
    </aside>
  </div>
</template>

<style scoped>
.workspace {
  display: flex;
  height: calc(100vh - 120px);
  gap: 12px;
}

.image-panel {
  width: 220px;
  background: #fff;
  border-radius: 6px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-header {
  padding: 10px 12px;
  font-weight: 600;
  font-size: 13px;
  color: #303133;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.image-list {
  flex: 1;
  overflow-y: auto;
  padding: 8px;
}

.image-item {
  display: flex;
  gap: 8px;
  padding: 6px;
  border-radius: 4px;
  cursor: pointer;
  border: 1px solid transparent;
  margin-bottom: 4px;
}

.image-item:hover {
  background: #f5f7fa;
}

.image-item.active {
  border-color: #409eff;
  background: #ecf5ff;
}

.thumb {
  width: 48px;
  height: 48px;
  object-fit: cover;
  border-radius: 4px;
  background: #f0f2f5;
}

.image-meta {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 4px;
  min-width: 0;
}

.image-name {
  font-size: 12px;
  color: #606266;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.canvas-panel {
  flex: 1;
  background: #fff;
  border-radius: 6px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.canvas-toolbar {
  padding: 10px 14px;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.project-name {
  font-weight: 600;
  color: #303133;
}

.canvas-body {
  flex: 1;
  overflow: hidden;
}

.class-panel {
  width: 230px;
  background: #fff;
  border-radius: 6px;
  padding: 0 12px 12px;
  overflow-y: auto;
}

.class-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px;
  border-radius: 4px;
  cursor: pointer;
  border: 1px solid transparent;
}

.class-item:hover {
  background: #f5f7fa;
}

.class-item.active {
  border-color: #409eff;
  background: #ecf5ff;
}

.class-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

.class-name {
  flex: 1;
  font-size: 13px;
  color: #303133;
}

.annotation-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 4px 0;
}

.annotation-size {
  font-size: 12px;
  color: #909399;
}
</style>
