<template>
  <div class="login-page">
    <!-- Left Brand Panel -->
    <div class="brand-panel">
      <div class="brand-logo">
        <div class="logo-icon"><Radio :size="22" color="white" /></div>
        <span>NETFLEX</span>
      </div>
      <h2 class="brand-title">智慧通信<br><span class="accent-text">云管理平台</span></h2>
      <p class="brand-subtitle">Smart Communication Cloud Management Platform</p>
      <ul class="feature-list">
        <li><div class="feat-icon"><ShieldCheck :size="18" /></div>设备全生命周期管理，实时监控运行状态</li>
        <li><div class="feat-icon"><MapPin :size="18" /></div>室内外一体化定位，智能巡更路线规划</li>
        <li><div class="feat-icon"><BellRing :size="18" /></div>多级告警推送，工单自动派发与闭环跟踪</li>
        <li><div class="feat-icon"><BarChart3 :size="18" /></div>数据驱动决策，可视化运营分析仪表盘</li>
      </ul>
    </div>

    <!-- Right Login Form -->
    <div class="login-panel">
      <button class="theme-toggle" @click="toggleTheme">
        <component :is="isDark ? Sun : Moon" :size="18" />
      </button>

      <div class="login-header">
        <h1>欢迎回来</h1>
        <p>登录 NetFlex 管理平台</p>
      </div>

      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label>账号</label>
          <div class="input-wrapper">
            <User :size="18" class="input-icon" />
            <input v-model="account" type="text" class="form-input" placeholder="请输入账号" autofocus />
          </div>
        </div>

        <div class="form-group">
          <label>密码</label>
          <div class="input-wrapper">
            <Lock :size="18" class="input-icon" />
            <input v-model="password" :type="showPwd ? 'text' : 'password'" class="form-input" placeholder="请输入密码" />
            <button type="button" class="password-toggle" @click="showPwd = !showPwd">
              <component :is="showPwd ? EyeOff : Eye" :size="18" />
            </button>
          </div>
        </div>

        <div class="form-options">
          <label class="remember-me">
            <input type="checkbox" v-model="rememberMe" />
            记住账号
          </label>
        </div>

        <button type="submit" class="btn-login" :disabled="loading">
          <span v-if="!loading">登 录</span>
          <span v-else class="spinner"></span>
        </button>
      </form>

      <div class="error-msg" v-if="error">
        <AlertCircle :size="16" />
        <span>{{ error }}</span>
      </div>

      <div class="login-footer">NetFlex Cloud v3.0 &copy; 2026</div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import {
  Radio, ShieldCheck, MapPin, BellRing, BarChart3,
  Sun, Moon, User, Lock, Eye, EyeOff, AlertCircle,
} from 'lucide-vue-next'

const router = useRouter()
const auth = useAuthStore()

const account = ref(localStorage.getItem('netflex_account') || '')
const password = ref('')
const showPwd = ref(false)
const rememberMe = ref(true)
const loading = ref(false)
const error = ref('')
const isDark = ref(document.documentElement.classList.contains('dark'))

function toggleTheme() {
  isDark.value = !isDark.value
  document.documentElement.classList.toggle('dark', isDark.value)
  localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
}

async function handleLogin() {
  error.value = ''
  if (!account.value.trim()) { error.value = '请输入账号'; return }
  if (!password.value) { error.value = '请输入密码'; return }

  loading.value = true
  try {
    await auth.login(account.value.trim(), password.value)
    if (rememberMe.value) {
      localStorage.setItem('netflex_account', account.value.trim())
    } else {
      localStorage.removeItem('netflex_account')
    }
    router.push('/my-project/overview')
  } catch (e) {
    error.value = e.message || '登录失败'
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  if (auth.isLoggedIn) router.replace('/my-project/overview')
  if (localStorage.getItem('theme') === 'dark') {
    document.documentElement.classList.add('dark')
    isDark.value = true
  }
})
</script>

<style scoped>
.login-page { display: flex; height: 100vh; overflow: hidden; }

/* ── Brand Panel ── */
.brand-panel {
  flex: 1;
  background: var(--black);
  color: var(--bg);
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 60px 80px;
  position: relative;
  overflow: hidden;
}
.brand-panel::before {
  content: '';
  position: absolute;
  top: -30%; right: -20%;
  width: 600px; height: 600px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(217,119,87,0.15) 0%, transparent 70%);
  pointer-events: none;
}
.brand-logo {
  display: flex; align-items: center; gap: 12px;
  margin-bottom: 48px; position: relative; z-index: 1;
}
.logo-icon {
  width: 40px; height: 40px;
  background: var(--accent); border-radius: var(--radius-sm);
  display: flex; align-items: center; justify-content: center;
}
.brand-logo span { font-size: 22px; font-weight: 700; letter-spacing: 2px; }
.brand-title { font-size: 42px; font-weight: 700; line-height: 1.3; margin-bottom: 16px; z-index: 1; position: relative; }
.accent-text { color: var(--accent); }
.brand-subtitle { font-size: 16px; opacity: 0.5; margin-bottom: 48px; z-index: 1; position: relative; }
.feature-list { list-style: none; display: flex; flex-direction: column; gap: 20px; z-index: 1; position: relative; }
.feature-list li { display: flex; align-items: center; gap: 14px; font-size: 15px; opacity: 0.7; }
.feat-icon {
  width: 36px; height: 36px;
  border-radius: var(--radius-sm);
  background: rgba(255,255,255,0.08);
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}

/* ── Login Panel ── */
.login-panel {
  width: 520px;
  display: flex; flex-direction: column; justify-content: center;
  padding: 60px 64px; position: relative;
}
.theme-toggle {
  position: absolute; top: 24px; right: 24px;
  width: 36px; height: 36px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--surface); color: var(--text-2);
  cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all var(--duration) var(--ease);
}
.theme-toggle:hover { background: var(--surface-hover); color: var(--text); }
.login-header { margin-bottom: 40px; }
.login-header h1 { font-size: 28px; font-weight: 700; margin-bottom: 8px; }
.login-header p { font-size: 15px; color: var(--text-3); }
.form-group { margin-bottom: 24px; }
.form-group label { display: block; font-size: 14px; font-weight: 500; color: var(--text-2); margin-bottom: 8px; }
.input-wrapper { position: relative; }
.input-icon { position: absolute; left: 14px; top: 50%; transform: translateY(-50%); color: var(--text-3); pointer-events: none; }
.form-input {
  width: 100%; height: 48px;
  padding: 0 16px 0 44px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 15px; font-family: var(--font-cn);
  outline: none; transition: all var(--duration) var(--ease);
}
.form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-input::placeholder { color: var(--text-3); }
.password-toggle {
  position: absolute; right: 14px; top: 50%; transform: translateY(-50%);
  background: none; border: none; color: var(--text-3); cursor: pointer; padding: 4px;
  display: flex; align-items: center;
}
.password-toggle:hover { color: var(--text-2); }
.form-options { display: flex; justify-content: space-between; align-items: center; margin-bottom: 32px; }
.remember-me { display: flex; align-items: center; gap: 8px; cursor: pointer; font-size: 14px; color: var(--text-2); user-select: none; }
.remember-me input[type="checkbox"] {
  appearance: none; width: 18px; height: 18px;
  border: 1.5px solid var(--border); border-radius: 5px;
  background: var(--white); cursor: pointer; position: relative;
  transition: all var(--duration) var(--ease);
}
.remember-me input:checked { background: var(--accent); border-color: var(--accent); }
.remember-me input:checked::after {
  content: ''; position: absolute; left: 5px; top: 2px;
  width: 5px; height: 9px;
  border: solid white; border-width: 0 2px 2px 0; transform: rotate(45deg);
}
.btn-login {
  width: 100%; height: 48px; border: none;
  border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg);
  font-size: 15px; font-weight: 600; font-family: var(--font-cn);
  cursor: pointer; transition: all var(--duration) var(--ease);
  display: flex; align-items: center; justify-content: center;
}
.btn-login:hover { opacity: 0.85; transform: translateY(-1px); }
.btn-login:active { transform: translateY(0); }
.btn-login:disabled { opacity: 0.5; cursor: not-allowed; transform: none; }
.spinner {
  width: 18px; height: 18px;
  border: 2px solid transparent; border-top-color: currentColor;
  border-radius: 50%; animation: spin 0.6s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
.error-msg {
  margin-top: 16px; padding: 12px 16px;
  border-radius: var(--radius-sm);
  background: var(--danger-bg); color: var(--danger);
  font-size: 14px; display: flex; align-items: center; gap: 8px;
}
.login-footer { margin-top: 48px; text-align: center; font-size: 13px; color: var(--text-3); }

@media (max-width: 960px) {
  .brand-panel { display: none; }
  .login-panel { width: 100%; max-width: 480px; margin: 0 auto; padding: 40px 32px; }
}
</style>
