<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import { getErrorMessage } from '@/api/http'
import { uploadMultipart } from '@/api/modules/datasets'

const props = defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{
  (e: 'update:modelValue', v: boolean): void
  (e: 'success'): void
}>()

const dialogVisible = computed({
  get: () => props.modelValue,
  set: (v) => emit('update:modelValue', v),
})

const formRef = ref<FormInstance>()
const submitting = ref(false)
const progress = ref(0)
const uploadVisible = ref(false)

const form = reactive({
  name: '',
  description: '',
  type: 'yolov8n',
  task: 'detect',
  file: undefined as File | undefined,
})

const rules: FormRules = {
  name: [{ required: true, message: '请输入模型名称', trigger: 'blur' }],
  type: [{ required: true, message: '请选择模型类型', trigger: 'change' }],
  task: [{ required: true, message: '请选择任务类型', trigger: 'change' }],
  file: [{ required: true, message: '请选择 .pt 模型文件', trigger: 'change' }],
}

const fileList = ref<File[]>([])

function onFileChange(files: File[]) {
  form.file = files[0]
}

function onFileRemove() {
  form.file = undefined
}

function reset() {
  form.name = ''
  form.description = ''
  form.type = 'yolov8n'
  form.task = 'detect'
  form.file = undefined
  progress.value = 0
  fileList.value = []
}

async function onSubmit() {
  if (!formRef.value) return
  await formRef.value.validate()
  if (!form.file) return
  submitting.value = true
  uploadVisible.value = true
  try {
    await uploadMultipart(
      '/models/',
      {
        name: form.name,
        description: form.description || undefined,
        type: form.type,
        task: form.task,
        file: form.file,
      },
      (p) => {
        progress.value = p
      },
    )
    progress.value = 100
    ElMessage.success('模型上传成功')
    dialogVisible.value = false
    uploadVisible.value = false
    reset()
    emit('success')
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '模型上传失败'))
    uploadVisible.value = false
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <el-dialog
    v-model="dialogVisible"
    title="添加模型"
    width="520px"
    :close-on-click-modal="false"
    @closed="reset"
  >
    <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
      <el-form-item label="名称" prop="name">
        <el-input v-model="form.name" placeholder="请输入模型名称" />
      </el-form-item>
      <el-form-item label="描述" prop="description">
        <el-input v-model="form.description" type="textarea" :rows="2" placeholder="可选" />
      </el-form-item>
      <el-form-item label="类型" prop="type">
        <el-select v-model="form.type" style="width: 100%">
          <el-option v-for="t in ['yolov8n', 'yolov8s', 'yolov8m', 'yolov8l', 'yolov8x']" :key="t" :label="t" :value="t" />
        </el-select>
      </el-form-item>
      <el-form-item label="任务" prop="task">
        <el-select v-model="form.task" style="width: 100%">
          <el-option label="目标检测 (Detection)" value="detect" />
          <el-option label="实例分割 (Segmentation)" value="segment" />
          <el-option label="关键点/姿态估计 (Pose)" value="pose" />
          <el-option label="旋转框 (OBB)" value="obb" />
        </el-select>
      </el-form-item>
      <el-form-item label="模型文件" prop="file">
        <el-upload
          v-model:file-list="fileList"
          drag
          :auto-upload="false"
          :limit="1"
          accept=".pt"
          :on-change="onFileChange"
          :on-remove="onFileRemove"
        >
          <el-icon size="48"><UploadFilled /></el-icon>
          <div>将 .pt 模型文件拖到此处，或点击选择</div>
        </el-upload>
      </el-form-item>
      <el-progress
        v-if="uploadVisible && progress > 0"
        :percentage="progress"
        :status="progress >= 100 ? 'success' : undefined"
        style="margin-top: 8px"
      />
    </el-form>
    <template #footer>
      <el-button @click="dialogVisible = false">取消</el-button>
      <el-button type="primary" :loading="submitting" @click="onSubmit">上传</el-button>
    </template>
  </el-dialog>
</template>