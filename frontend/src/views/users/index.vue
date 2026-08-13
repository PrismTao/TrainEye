<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import http, { getErrorMessage } from '@/api/http'

interface UserItem {
  id: number
  username: string
  email?: string | null
  role: string
  is_active?: boolean
}

const loading = ref(false)
const users = ref<UserItem[]>([])

const roleText: Record<string, string> = {
  admin: '管理员',
  user: '普通用户',
}

async function loadUsers() {
  loading.value = true
  try {
    const res = await http.get<UserItem[]>('/auth/users')
    users.value = Array.isArray(res.data) ? res.data : []
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '获取用户列表失败'))
  } finally {
    loading.value = false
  }
}

async function onDelete(user: UserItem) {
  try {
    await ElMessageBox.confirm(`确定要删除用户「${user.username}」吗？`, '删除用户', { type: 'warning' })
  } catch {
    return
  }
  try {
    await http.delete(`/auth/users/${user.id}`)
    ElMessage.success('用户已删除')
    void loadUsers()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '删除失败'))
  }
}

// ===== 创建/编辑用户 =====
const dialogVisible = ref(false)
const editingId = ref<number | null>(null)
const formRef = ref<FormInstance>()
const submitting = ref(false)

const form = reactive({
  username: '',
  email: '',
  role: 'user',
  password: '',
})

const rules: FormRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

function onOpenCreate() {
  editingId.value = null
  form.username = ''
  form.email = ''
  form.role = 'user'
  form.password = ''
  dialogVisible.value = true
}

function onOpenEdit(user: UserItem) {
  editingId.value = user.id
  form.username = user.username
  form.email = user.email || ''
  form.role = user.role
  form.password = ''
  dialogVisible.value = true
}

async function onSubmit() {
  if (!formRef.value) return
  await formRef.value.validate()
  submitting.value = true
  try {
    if (editingId.value == null) {
      await http.post('/auth/users', form)
      ElMessage.success('用户创建成功')
    } else {
      const payload: Record<string, unknown> = {
        username: form.username,
        email: form.email || null,
        role: form.role,
      }
      if (form.password) payload.password = form.password
      await http.put(`/auth/users/${editingId.value}`, payload)
      ElMessage.success('用户已更新')
    }
    dialogVisible.value = false
    void loadUsers()
  } catch (error) {
    ElMessage.error(getErrorMessage(error, '保存失败'))
  } finally {
    submitting.value = false
  }
}

onMounted(loadUsers)
</script>

<template>
  <div class="users-page">
    <div class="page-header">
      <div>
        <h2 class="page-title">用户管理</h2>
        <p class="page-subtitle">管理系统用户与角色权限</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" @click="onOpenCreate">
          <el-icon><Plus /></el-icon>&nbsp;新建用户
        </el-button>
      </div>
    </div>

    <el-table v-loading="loading" :data="users" stripe border>
      <el-table-column prop="username" label="用户名" min-width="140" />
      <el-table-column prop="email" label="邮箱" min-width="180">
        <template #default="{ row }">{{ row.email || '-' }}</template>
      </el-table-column>
      <el-table-column label="角色" width="110" align="center">
        <template #default="{ row }">
          <el-tag size="small" :type="row.role === 'admin' ? 'danger' : 'info'">
            {{ roleText[row.role] || row.role }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="160" align="center" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="onOpenEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="onDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog
      v-model="dialogVisible"
      :title="editingId == null ? '新建用户' : '编辑用户'"
      width="460px"
      :close-on-click-modal="false"
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" :disabled="editingId != null" />
        </el-form-item>
        <el-form-item label="邮箱">
          <el-input v-model="form.email" placeholder="可选" />
        </el-form-item>
        <el-form-item label="角色">
          <el-select v-model="form.role" style="width: 100%">
            <el-option label="普通用户" value="user" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
        <el-form-item :label="editingId == null ? '密码' : '新密码'" prop="password">
          <el-input v-model="form.password" type="password" show-password :placeholder="editingId == null ? '' : '留空则不修改'" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="onSubmit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.users-page {
  padding: 16px;
}
</style>
