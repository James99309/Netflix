<template>
  <div class="change-pw-page">
    <div class="card">
      <div class="card-header">
        <KeyRound :size="36" class="icon" />
        <h1>{{ isFirstLogin ? '首次登录, 请修改初始密码' : '修改密码' }}</h1>
        <p class="sub">{{ isFirstLogin ? '为保障账户安全, 必须先设置新密码才能继续使用' : '修改你的登录密码' }}</p>
      </div>

      <form class="card-body" @submit.prevent="handleSubmit">
        <div v-if="!isFirstLogin" class="form-row">
          <label>当前密码</label>
          <input v-model="oldPassword" type="password" class="form-input" placeholder="请输入当前密码" autocomplete="current-password" />
        </div>

        <div class="form-row">
          <label>新密码</label>
          <input v-model="newPassword" type="password" class="form-input" placeholder="至少 6 位" autocomplete="new-password" />
        </div>

        <div class="form-row">
          <label>确认新密码</label>
          <input v-model="confirmPassword" type="password" class="form-input" placeholder="再次输入新密码" autocomplete="new-password" />
        </div>

        <div v-if="error" class="error-box">{{ error }}</div>

        <div class="actions">
          <button v-if="!isFirstLogin" type="button" class="btn-secondary" @click="goBack">取消</button>
          <button type="button" v-else class="btn-secondary" @click="doLogout">退出登录</button>
          <button type="submit" class="btn-primary" :disabled="submitting">
            {{ submitting ? '提交中...' : '确定修改' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { KeyRound } from 'lucide-vue-next'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const auth = useAuthStore()

const oldPassword = ref('')
const newPassword = ref('')
const confirmPassword = ref('')
const error = ref('')
const submitting = ref(false)

const isFirstLogin = computed(() => !!auth.user?.must_change_password)

async function handleSubmit() {
  error.value = ''
  if (newPassword.value.length < 6) { error.value = '新密码至少 6 位'; return }
  if (newPassword.value !== confirmPassword.value) { error.value = '两次输入的新密码不一致'; return }
  if (!isFirstLogin.value && !oldPassword.value) { error.value = '请输入当前密码'; return }

  submitting.value = true
  try {
    const body = { new_password: newPassword.value }
    if (!isFirstLogin.value) body.old_password = oldPassword.value
    await api.post('/api/me/change-password', body)

    // 更新本地缓存里的 must_change_password 为 false
    if (auth.user) {
      auth.user.must_change_password = false
      localStorage.setItem('netflex_user', JSON.stringify(auth.user))
    }
    // 重新拉 /api/me 确认后端状态
    await auth.fetchMe().catch(() => {})

    // 返回上一页 (用户进来前的页面), 无历史时 fallback
    if (window.history.length > 1) {
      router.back()
    } else {
      router.push('/my-project/overview')
    }
  } catch (e) {
    error.value = e.message
  } finally {
    submitting.value = false
  }
}

function goBack() { router.back() }

function doLogout() {
  auth.logout()
  router.push('/login')
}

onMounted(() => {
  // 若直接访问 /change-password 但又没登录, 踢回 login
  if (!auth.isLoggedIn) router.replace('/login')
})
</script>

<style scoped>
.change-pw-page {
  min-height: 100vh;
  display: flex; align-items: center; justify-content: center;
  background: var(--surface);
  padding: 40px 20px;
}
.card {
  width: 100%; max-width: 440px;
  background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  overflow: hidden;
}
.card-header {
  padding: 32px 32px 20px; text-align: center;
  border-bottom: 1px solid var(--border-light);
}
.card-header .icon { color: var(--accent); margin-bottom: 12px; }
.card-header h1 { font-size: 20px; font-weight: 600; margin-bottom: 6px; color: var(--text); }
.card-header .sub { font-size: 13px; color: var(--text-3); line-height: 1.5; }

.card-body { padding: 24px 32px 32px; }
.form-row { margin-bottom: 18px; }
.form-row label { display: block; font-size: 13px; font-weight: 500; color: var(--text-2); margin-bottom: 6px; }
.form-input {
  width: 100%; height: 42px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn); outline: none;
  transition: border-color var(--duration) var(--ease);
}
.form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }

.error-box {
  padding: 10px 14px; background: var(--danger-bg); color: var(--danger);
  font-size: 13px; border-radius: var(--radius-sm); margin-bottom: 16px;
}
.actions { display: flex; gap: 12px; margin-top: 24px; }
.btn-primary, .btn-secondary {
  flex: 1; height: 42px; border-radius: var(--radius-btn);
  font-size: 14px; font-weight: 500; cursor: pointer;
  transition: all var(--duration) var(--ease);
}
.btn-primary { background: var(--black); color: var(--bg); border: none; }
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary { background: var(--white); color: var(--text); border: 1px solid var(--border); }
.btn-secondary:hover { background: var(--surface); }
</style>
