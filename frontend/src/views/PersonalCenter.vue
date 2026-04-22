<template>
  <div class="me-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">个人中心</h1>
        <p class="page-desc">管理你的账户资料、登录密码与最近登录记录</p>
      </div>
    </div>

    <div class="me-grid">
      <!-- 左侧: 账户摘要 -->
      <div class="card card-profile">
        <div class="avatar">
          <img v-if="form.avatar" :src="form.avatar" :alt="form.realname" />
          <div v-else class="avatar-letter" :class="{ female: form.gender === 'F' }">
            {{ avatarLetter }}
          </div>
        </div>
        <div class="profile-main">
          <div class="name">{{ form.realname || form.account }}</div>
          <div class="account">@{{ form.account }}</div>
          <div class="role-row">
            <span v-for="r in roles" :key="r" class="role-badge">{{ roleLabel(r) }}</span>
          </div>
        </div>
        <div class="profile-meta">
          <div><span class="label">上次登录</span><span>{{ formatTime(info.last_login_at) }}</span></div>
          <div><span class="label">注册时间</span><span>{{ formatTime(info.created_at) }}</span></div>
          <div><span class="label">最近改密</span><span>{{ formatTime(info.password_changed_at) }}</span></div>
        </div>
      </div>

      <!-- 右侧: Tab 切换 -->
      <div class="card card-main">
        <div class="tabs">
          <button class="tab" :class="{ active: tab === 'profile' }" @click="tab = 'profile'">
            <User :size="16" /> 基本信息
          </button>
          <button class="tab" :class="{ active: tab === 'password' }" @click="tab = 'password'">
            <KeyRound :size="16" /> 修改密码
          </button>
          <button class="tab" :class="{ active: tab === 'history' }" @click="tab = 'history'">
            <History :size="16" /> 登录历史
          </button>
          <button class="tab" :class="{ active: tab === 'permissions' }" @click="tab = 'permissions'">
            <Shield :size="16" /> 我的权限
          </button>
        </div>

        <!-- 基本信息 -->
        <div v-if="tab === 'profile'" class="tab-body">
          <div class="form-grid-2">
            <div class="form-row">
              <label>账号</label>
              <input class="form-input" :value="form.account" disabled />
            </div>
            <div class="form-row">
              <label>真实姓名</label>
              <input v-model="form.realname" class="form-input" placeholder="你的真实姓名" />
            </div>
            <div class="form-row">
              <label>手机号</label>
              <input v-model="form.phone" class="form-input" placeholder="请输入手机号" />
            </div>
            <div class="form-row">
              <label>邮箱</label>
              <input v-model="form.email" type="email" class="form-input" placeholder="example@domain.com" />
            </div>
            <div class="form-row">
              <label>性别</label>
              <NfSelect v-model="form.gender" :options="genderOptions" placeholder="未设置" />
            </div>
            <div class="form-row">
              <label>头像 URL</label>
              <input v-model="form.avatar" class="form-input" placeholder="https://..." />
            </div>
          </div>
          <div class="form-grid-3">
            <div class="form-row">
              <label>省份</label>
              <input v-model="form.province" class="form-input" placeholder="省" />
            </div>
            <div class="form-row">
              <label>城市</label>
              <input v-model="form.city" class="form-input" placeholder="市" />
            </div>
            <div class="form-row">
              <label>区县</label>
              <input v-model="form.county" class="form-input" placeholder="区" />
            </div>
          </div>
          <div class="form-row">
            <label>个人简介</label>
            <textarea v-model="form.summary" class="form-input form-textarea" rows="2" placeholder="简短描述"></textarea>
          </div>
          <div class="form-check">
            <input id="push-self" type="checkbox" v-model="form.push_enabled" />
            <label for="push-self">接收消息推送</label>
          </div>

          <div v-if="profileError" class="error-box">{{ profileError }}</div>
          <div class="actions">
            <button class="btn-secondary" type="button" @click="resetProfile">重置</button>
            <button class="btn-primary" :disabled="savingProfile" @click="saveProfile">
              {{ savingProfile ? '保存中...' : '保存修改' }}
            </button>
          </div>
        </div>

        <!-- 修改密码 -->
        <div v-if="tab === 'password'" class="tab-body">
          <div class="form-row">
            <label>当前密码</label>
            <input v-model="pw.old" type="password" class="form-input" autocomplete="current-password" />
          </div>
          <div class="form-row">
            <label>新密码</label>
            <input v-model="pw.new1" type="password" class="form-input" placeholder="至少 6 位" autocomplete="new-password" />
          </div>
          <div class="form-row">
            <label>确认新密码</label>
            <input v-model="pw.new2" type="password" class="form-input" autocomplete="new-password" />
          </div>
          <div v-if="pwError" class="error-box">{{ pwError }}</div>
          <div v-if="pwOk" class="ok-box">密码已修改成功</div>
          <div class="actions">
            <button class="btn-secondary" type="button" @click="resetPw">清空</button>
            <button class="btn-primary" :disabled="savingPw" @click="savePassword">
              {{ savingPw ? '提交中...' : '修改密码' }}
            </button>
          </div>
        </div>

        <!-- 登录历史 -->
        <div v-if="tab === 'history'" class="tab-body">
          <div v-if="historyLoading" class="empty">加载中...</div>
          <div v-else-if="!historyItems.length" class="empty">暂无登录记录</div>
          <table v-else class="log-table">
            <thead>
              <tr>
                <th>时间</th><th>类型</th><th>IP</th><th>平台</th><th>客户端</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in historyItems" :key="row.id">
                <td class="font-num">{{ formatTime(row.created_at) }}</td>
                <td>
                  <span class="type-badge" :class="row.type">
                    {{ row.type === 'logout' ? '退出' : '登录' }}
                  </span>
                </td>
                <td class="font-num">{{ row.ip || '-' }}</td>
                <td>{{ row.platform || '-' }}</td>
                <td class="td-client" :title="row.client">{{ row.client || '-' }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- 我的权限 -->
        <div v-if="tab === 'permissions'" class="tab-body">
          <div v-if="!permissions.length" class="empty">你当前没有任何操作权限</div>
          <div v-else>
            <div class="perm-header">
              <span>共 {{ permissions.length }} 条权限</span>
              <span class="perm-roles">角色: {{ roles.map(roleLabel).join(' / ') }}</span>
            </div>
            <div class="perm-groups">
              <div v-for="(codes, mod) in groupedPermissions" :key="mod" class="perm-group">
                <div class="perm-mod">{{ moduleLabel(mod) }}</div>
                <div class="perm-codes">
                  <span v-for="c in codes" :key="c" class="perm-code">{{ c }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <NfToast v-model:visible="toastVisible" :message="toastMsg" :type="toastType" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { User, KeyRound, History, Shield } from 'lucide-vue-next'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import NfSelect from '../components/NfSelect.vue'
import NfToast from '../components/NfToast.vue'

const auth = useAuthStore()

const toastVisible = ref(false)
const toastMsg = ref('')
const toastType = ref('success')
function showToast(msg, type = 'success') { toastMsg.value = msg; toastType.value = type; toastVisible.value = true }

const tab = ref('profile')

const info = ref({})  // /api/me 返回
const roles = computed(() => info.value.roles || [])
const permissions = computed(() => info.value.permissions || [])

const ROLE_LABELS = { admin: '管理员', engineer: '工程师', operator: '运营', viewer: '只读', service: '服务', fire: '消防' }
function roleLabel(slug) { return ROLE_LABELS[slug] || slug }

const MODULE_LABELS = {
  user: '账户', role: '角色', system: '系统', gateway: '网关', device: '设备',
  personnel: '人员', department: '部门', project: '项目', unit: '单位',
  area: '区域', alarm: '告警', patrol: '巡更', workorder: '工单',
  recording: '录音', driver: '驱动', product: '产品',
}
function moduleLabel(m) { return MODULE_LABELS[m] || m }

const groupedPermissions = computed(() => {
  const g = {}
  for (const code of permissions.value) {
    const mod = code.split(':')[0]
    if (!g[mod]) g[mod] = []
    g[mod].push(code)
  }
  for (const k of Object.keys(g)) g[k].sort()
  return g
})

const genderOptions = [
  { value: '', label: '未设置' },
  { value: 'M', label: '男' },
  { value: 'F', label: '女' },
]

const emptyForm = () => ({
  account: '', realname: '', phone: '', email: '', avatar: '', gender: '',
  summary: '', province: '', city: '', county: '', push_enabled: false,
})
const form = ref(emptyForm())

const avatarLetter = computed(() => {
  const s = form.value.realname || form.value.account || '?'
  return s.charAt(0).toUpperCase()
})

const profileError = ref('')
const savingProfile = ref(false)

async function loadMe() {
  const data = await api.get('/api/me')
  info.value = data
  form.value = {
    account: data.account || '',
    realname: data.realname || '',
    phone: data.phone || '',
    email: data.email || '',
    avatar: data.avatar || '',
    gender: data.gender || '',
    summary: data.summary || '',
    province: data.province || '',
    city: data.city || '',
    county: data.county || '',
    push_enabled: !!data.push_enabled,
  }
  // 同步到 pinia + localStorage
  auth.user = data
  localStorage.setItem('netflex_user', JSON.stringify(data))
}

function resetProfile() { loadMe() }

async function saveProfile() {
  profileError.value = ''
  savingProfile.value = true
  try {
    const body = { ...form.value }
    delete body.account
    const data = await api.patch('/api/me', body)
    info.value = data
    auth.user = data
    localStorage.setItem('netflex_user', JSON.stringify(data))
    showToast('资料已更新', 'success')
  } catch (e) {
    profileError.value = e.message
  } finally {
    savingProfile.value = false
  }
}

// 修改密码
const pw = ref({ old: '', new1: '', new2: '' })
const pwError = ref('')
const pwOk = ref(false)
const savingPw = ref(false)

function resetPw() { pw.value = { old: '', new1: '', new2: '' }; pwError.value = ''; pwOk.value = false }

async function savePassword() {
  pwError.value = ''; pwOk.value = false
  if (!pw.value.old) { pwError.value = '请输入当前密码'; return }
  if (pw.value.new1.length < 6) { pwError.value = '新密码至少 6 位'; return }
  if (pw.value.new1 !== pw.value.new2) { pwError.value = '两次输入的新密码不一致'; return }
  if (pw.value.new1 === pw.value.old) { pwError.value = '新密码不能与当前密码相同'; return }
  savingPw.value = true
  try {
    await api.post('/api/me/change-password', {
      old_password: pw.value.old,
      new_password: pw.value.new1,
    })
    pwOk.value = true
    resetPw()
    pwOk.value = true
    showToast('密码已更新', 'success')
    await loadMe()
  } catch (e) {
    pwError.value = e.message
  } finally {
    savingPw.value = false
  }
}

// 登录历史
const historyItems = ref([])
const historyLoading = ref(false)
async function loadHistory() {
  historyLoading.value = true
  try {
    const data = await api.get('/api/login-logs?page_size=30')
    historyItems.value = data.items || []
  } catch (e) {
    showToast(e.message, 'error')
  } finally {
    historyLoading.value = false
  }
}

function formatTime(iso) {
  if (!iso) return '-'
  try { return new Date(iso).toLocaleString('zh-CN', { hour12: false }) } catch { return iso }
}

onMounted(async () => {
  await loadMe()
  await loadHistory()
})
</script>

<style scoped>
.me-page { padding: 0; }
.page-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px; }
.page-title { font-size: 28px; font-weight: 700; margin-bottom: 4px; }
.page-desc { font-size: 15px; color: var(--text-3); }

.me-grid {
  display: grid;
  grid-template-columns: 300px 1fr;
  gap: 20px;
}
@media (max-width: 960px) {
  .me-grid { grid-template-columns: 1fr; }
}

.card {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 20px;
}
.card-profile { display: flex; flex-direction: column; align-items: center; gap: 14px; }
.avatar { width: 96px; height: 96px; border-radius: 50%; overflow: hidden; }
.avatar img { width: 100%; height: 100%; object-fit: cover; }
.avatar-letter {
  width: 100%; height: 100%; display: flex; align-items: center; justify-content: center;
  background: var(--accent); color: var(--white);
  font-size: 36px; font-weight: 600;
}
.avatar-letter.female { background: #db6b97; }

.profile-main { text-align: center; }
.profile-main .name { font-size: 18px; font-weight: 600; color: var(--text); }
.profile-main .account { font-size: 13px; color: var(--text-3); font-family: var(--font-num); margin-top: 4px; }
.role-row { display: flex; flex-wrap: wrap; gap: 6px; justify-content: center; margin-top: 10px; }
.role-badge {
  padding: 3px 10px; background: var(--accent-bg); color: var(--accent);
  border-radius: 20px; font-size: 12px; font-weight: 500;
}

.profile-meta {
  width: 100%; border-top: 1px solid var(--border-light); padding-top: 14px;
  display: flex; flex-direction: column; gap: 8px;
}
.profile-meta > div { display: flex; justify-content: space-between; font-size: 13px; }
.profile-meta .label { color: var(--text-3); }

/* Tabs */
.card-main { padding: 0; }
.tabs {
  display: flex; border-bottom: 1px solid var(--border-light);
  padding: 0 20px;
}
.tab {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 14px 16px; background: transparent; border: none; border-bottom: 2px solid transparent;
  font-size: 14px; color: var(--text-3); cursor: pointer;
  transition: all var(--duration) var(--ease);
}
.tab:hover { color: var(--text); }
.tab.active { color: var(--text); border-bottom-color: var(--accent); font-weight: 500; }

.tab-body { padding: 24px; }

.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px; }
.form-grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 0 12px; }
.form-row { margin-bottom: 16px; }
.form-row label { display: block; font-size: 13px; font-weight: 500; color: var(--text-2); margin-bottom: 6px; }
.form-input {
  width: 100%; height: 40px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn); outline: none;
  transition: border-color var(--duration) var(--ease);
}
.form-input:focus:not(:disabled) { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-input:disabled { background: var(--surface); color: var(--text-3); cursor: not-allowed; }
.form-textarea { height: auto; padding: 10px 14px; resize: vertical; }

.form-check { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
.form-check input[type="checkbox"] { width: 16px; height: 16px; cursor: pointer; }
.form-check label { margin: 0; font-size: 14px; color: var(--text-2); cursor: pointer; }

.actions { display: flex; gap: 12px; justify-content: flex-end; margin-top: 20px; }
.btn-primary {
  padding: 10px 20px; border: none; border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg);
  font-size: 14px; font-weight: 500; cursor: pointer;
  transition: opacity var(--duration) var(--ease);
}
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary {
  padding: 10px 20px; background: var(--white); color: var(--text);
  border: 1px solid var(--border); border-radius: var(--radius-btn);
  font-size: 14px; cursor: pointer; transition: background var(--duration) var(--ease);
}
.btn-secondary:hover { background: var(--surface); }

.error-box { padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 13px; border-radius: var(--radius-sm); margin-top: 8px; }
.ok-box { padding: 10px 14px; background: var(--success-bg); color: var(--success); font-size: 13px; border-radius: var(--radius-sm); margin-top: 8px; }

.empty { text-align: center; color: var(--text-3); padding: 40px 0; }

.log-table { width: 100%; border-collapse: collapse; }
.log-table th, .log-table td {
  padding: 10px 12px; text-align: left; font-size: 13px;
  border-bottom: 1px solid var(--border-light);
}
.log-table th { color: var(--text-3); font-weight: 500; background: var(--surface); }
.log-table tr:last-child td { border-bottom: none; }
.td-client { max-width: 320px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.type-badge { display: inline-block; padding: 2px 10px; border-radius: 20px; font-size: 12px; }
.type-badge.login { background: var(--success-bg); color: var(--success); }
.type-badge.logout { background: var(--surface); color: var(--text-3); }
.font-num { font-family: var(--font-num); }

.perm-header { display: flex; justify-content: space-between; margin-bottom: 16px; color: var(--text-2); font-size: 14px; }
.perm-roles { color: var(--text-3); }
.perm-groups { display: flex; flex-direction: column; gap: 14px; }
.perm-group { border: 1px solid var(--border-light); border-radius: var(--radius-md); padding: 12px 14px; }
.perm-mod { font-size: 13px; font-weight: 600; color: var(--text); margin-bottom: 8px; }
.perm-codes { display: flex; flex-wrap: wrap; gap: 6px; }
.perm-code { font-family: var(--font-num); font-size: 12px; padding: 3px 8px; background: var(--surface); border-radius: 4px; color: var(--text-2); }
</style>
