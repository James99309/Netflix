<!--
  SetupProject.vue — 系统初始化向导 (本地单项目)
  当 /api/projects 返空时, 路由守卫强制跳这里。admin 填入项目基本信息后创建,
  完成后跳回 /my-project/overview。
-->
<template>
  <div class="setup-page">
    <div class="card">
      <div class="card-header">
        <Building2 :size="40" class="icon" />
        <h1>欢迎使用 NetFlex</h1>
        <p class="sub">系统尚未完成项目初始化, 请先创建一个项目。本地部署只维护一个项目。</p>
      </div>

      <form class="card-body" @submit.prevent="submit">
        <div class="form-row">
          <label>项目名称 <span class="req">*</span></label>
          <input v-model="form.name" class="ctrl ctrl-input" placeholder="例: 上海虹桥国家会展中心" autofocus />
        </div>
        <div class="form-row">
          <label>项目类型</label>
          <NfSelect v-model="form.type" :options="typeOptions" placeholder="请选择" />
        </div>
        <div class="form-row">
          <label>概况描述</label>
          <textarea v-model="form.description" class="ctrl ctrl-textarea" rows="3"
                    placeholder="可选, 后续也可以在项目信息里补充"></textarea>
        </div>
        <div class="form-row">
          <label>项目地址</label>
          <input v-model="form.address" class="ctrl ctrl-input" placeholder="详细地址" />
        </div>

        <div class="hint-row muted sm">
          初始化只填必要字段。建设/工程/运营单位、组织架构、人员等内容, 创建后进入<strong>系统管理 → 基础信息 → 项目信息</strong>补充。
        </div>

        <div v-if="error" class="error-box">{{ error }}</div>

        <div class="actions">
          <button type="button" class="ctrl ctrl-ghost" @click="logout">退出登录</button>
          <button type="submit" class="ctrl ctrl-primary" :disabled="submitting">
            {{ submitting ? '创建中…' : '创建项目并进入系统' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Building2 } from 'lucide-vue-next'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import NfSelect from '../components/NfSelect.vue'

const router = useRouter()
const auth = useAuthStore()

const typeOptions = [
  { value: 0, label: '未分类' },
  { value: 1, label: '会展中心' },
  { value: 2, label: '交通枢纽' },
  { value: 3, label: '酒店 / 商业' },
  { value: 4, label: '文化 / 展览' },
  { value: 5, label: '工业 / 园区' },
  { value: 6, label: '市政 / 民用' },
]

const form = reactive({ name: '', type: 0, description: '', address: '' })
const submitting = ref(false)
const error = ref('')

async function submit() {
  error.value = ''
  if (!form.name.trim()) { error.value = '项目名称不能为空'; return }
  if (!auth.isAdmin) { error.value = '仅管理员可初始化项目'; return }
  submitting.value = true
  try {
    await api.post('/api/projects', {
      name: form.name.trim(),
      type: form.type,
      description: form.description,
      address: form.address,
    })
    router.push('/my-project/overview')
  } catch (e) {
    error.value = e.message || '创建失败'
  } finally { submitting.value = false }
}

function logout() {
  auth.logout()
  router.push('/login')
}

// 如果已存在项目, 别停留, 直接跳走
onMounted(async () => {
  try {
    const res = await api.get('/api/projects')
    const list = Array.isArray(res) ? res : (res.items || [])
    if (list.length > 0) router.replace('/my-project/overview')
  } catch { /* 加载失败也让用户看到表单 */ }
})
</script>

<style scoped>
.setup-page {
  min-height: 100vh;
  display: flex; align-items: center; justify-content: center;
  background: var(--surface);
  padding: 40px 20px;
}
.card {
  width: 100%; max-width: 480px;
  background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  overflow: hidden;
}
.card-header {
  padding: 32px 32px 18px; text-align: center;
  border-bottom: 1px solid var(--border-light);
}
.card-header .icon { color: var(--accent); margin-bottom: 10px; }
.card-header h1 { font-size: 22px; font-weight: 600; margin-bottom: 6px; color: var(--text); }
.card-header .sub { font-size: 13px; color: var(--text-3); line-height: 1.5; }

.card-body { padding: 22px 32px 28px; }
.form-row { display: flex; flex-direction: column; gap: 5px; margin-bottom: 14px; }
.form-row label { font-size: 12px; font-weight: 500; color: var(--text-2); }
.ctrl-input { width: 100%; }
.ctrl-textarea { height: auto; padding: 8px 10px; resize: vertical; width: 100%; min-height: 72px; }
:deep(.nf-select .nf-select-trigger) { height: 32px; }
.req { color: var(--danger); }

.hint-row {
  padding: 10px 12px; background: var(--accent-bg); color: var(--accent);
  border-radius: var(--radius-sm); margin: 10px 0 14px; line-height: 1.6;
}
.error-box {
  padding: 9px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 12px; border-radius: var(--radius-sm); margin-bottom: 12px;
}
.actions { display: flex; gap: 10px; }
.actions .ctrl { flex: 1; justify-content: center; }

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
</style>
