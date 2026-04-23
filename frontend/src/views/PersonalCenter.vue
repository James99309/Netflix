<!--
  PersonalCenter.vue — 个人中心 (V2)
  - PageLayout + NfBreadcrumb 统一外壳
  - 顶部有返回按钮 (router.back 或回到上一页, 无上一页时 fallback 到 /my-project/overview)
  - 精简字段: 去除省/市/区、个人简介、推送开关
  - 头像在左侧圆形图标上直接编辑 (预设 6 套 + 自定义 URL)
  - 我的权限用中文 label 展示 (从 /api/permissions 拉)
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '个人中心' }]" />
      <div class="toolbar">
        <div class="toolbar-left">
          <p class="tip">管理你的账户资料、登录密码与最近登录记录。</p>
        </div>
        <div class="toolbar-right">
          <button class="ctrl ctrl-ghost" @click="exitPage">
            <ArrowLeft :size="14" /> 返回
          </button>
        </div>
      </div>
    </template>

    <div class="me-grid">
      <!-- 左侧: 账户摘要 + 头像编辑 -->
      <aside class="card card-profile">
        <div class="avatar-wrap">
          <div class="avatar">
            <img v-if="form.avatar && !avatarLoadFailed"
                 :src="resolveAvatarSrc(form.avatar)"
                 :alt="displayName"
                 @error="avatarLoadFailed = true" />
            <div v-else class="avatar-letter" :class="genderClass">
              {{ avatarLetter }}
            </div>
          </div>
          <button class="avatar-edit" type="button" @click="avatarDialog.visible = true" title="更换头像">
            <Camera :size="14" />
          </button>
        </div>
        <div class="profile-main">
          <div class="name">{{ displayName }}</div>
          <div class="account">@{{ form.account }}</div>
          <div class="role-row">
            <span v-for="r in roles" :key="r" class="role-badge">{{ roleLabel(r) }}</span>
          </div>
        </div>
        <div class="profile-meta">
          <div><span class="label">上次登录</span><span>{{ formatTime(info.last_login_at) || '—' }}</span></div>
          <div><span class="label">注册时间</span><span>{{ formatTime(info.created_at) || '—' }}</span></div>
          <div><span class="label">最近改密</span><span>{{ formatTime(info.password_changed_at) || '—' }}</span></div>
        </div>
      </aside>

      <!-- 右侧: Tab 切换 -->
      <section class="card card-main">
        <div class="tabs">
          <button class="tab" :class="{ active: tab === 'profile' }" @click="tab = 'profile'">
            <User :size="14" /> 基本信息
          </button>
          <button class="tab" :class="{ active: tab === 'password' }" @click="tab = 'password'">
            <KeyRound :size="14" /> 修改密码
          </button>
          <button class="tab" :class="{ active: tab === 'history' }" @click="tab = 'history'">
            <History :size="14" /> 登录历史
          </button>
          <button class="tab" :class="{ active: tab === 'permissions' }" @click="tab = 'permissions'">
            <Shield :size="14" /> 我的权限
          </button>
        </div>

        <!-- 基本信息 -->
        <div v-if="tab === 'profile'" class="tab-body">
          <div class="form-grid-2">
            <div class="form-row">
              <label>账号</label>
              <input class="ctrl ctrl-input" :value="form.account" disabled />
            </div>
            <div class="form-row">
              <label>真实姓名</label>
              <input v-model="form.realname" class="ctrl ctrl-input" placeholder="你的真实姓名" />
            </div>
            <div class="form-row">
              <label>手机号</label>
              <input v-model="form.phone" class="ctrl ctrl-input" placeholder="用于接收通知" />
            </div>
            <div class="form-row">
              <label>邮箱</label>
              <input v-model="form.email" type="email" class="ctrl ctrl-input" placeholder="example@domain.com" />
            </div>
            <div class="form-row">
              <label>性别</label>
              <NfSelect v-model="form.gender" :options="genderOptions" placeholder="未设置" />
            </div>
          </div>

          <div v-if="profileError" class="error-box">{{ profileError }}</div>
          <div class="actions">
            <button class="ctrl ctrl-ghost" type="button" @click="resetProfile">重置</button>
            <button class="ctrl ctrl-primary" :disabled="savingProfile" @click="saveProfile">
              {{ savingProfile ? '保存中…' : '保存修改' }}
            </button>
          </div>
        </div>

        <!-- 修改密码 -->
        <div v-if="tab === 'password'" class="tab-body">
          <div class="form-row">
            <label>当前密码</label>
            <input v-model="pw.old" type="password" class="ctrl ctrl-input" autocomplete="current-password" />
          </div>
          <div class="form-row">
            <label>新密码</label>
            <input v-model="pw.new1" type="password" class="ctrl ctrl-input" placeholder="至少 6 位" autocomplete="new-password" />
          </div>
          <div class="form-row">
            <label>确认新密码</label>
            <input v-model="pw.new2" type="password" class="ctrl ctrl-input" autocomplete="new-password" />
          </div>
          <div v-if="pwError" class="error-box">{{ pwError }}</div>
          <div v-if="pwOk" class="ok-box">密码已修改成功</div>
          <div class="actions">
            <button class="ctrl ctrl-ghost" type="button" @click="resetPw">清空</button>
            <button class="ctrl ctrl-primary" :disabled="savingPw" @click="savePassword">
              {{ savingPw ? '提交中…' : '修改密码' }}
            </button>
          </div>
        </div>

        <!-- 登录历史 -->
        <div v-if="tab === 'history'" class="tab-body">
          <div v-if="historyLoading" class="empty">加载中…</div>
          <div v-else-if="!historyItems.length" class="empty">暂无登录记录</div>
          <table v-else class="log-table">
            <thead>
              <tr>
                <th>时间</th><th>类型</th><th>IP</th><th>平台</th><th>客户端</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="row in historyItems" :key="row.id">
                <td class="mono">{{ formatTime(row.created_at) }}</td>
                <td>
                  <span class="type-badge" :class="row.type">
                    {{ row.type === 'logout' ? '退出' : '登录' }}
                  </span>
                </td>
                <td class="mono">{{ row.ip || '—' }}</td>
                <td>{{ row.platform || '—' }}</td>
                <td class="td-client" :title="row.client">{{ row.client || '—' }}</td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- 我的权限 -->
        <div v-if="tab === 'permissions'" class="tab-body">
          <div v-if="!permissions.length" class="empty">你当前没有任何操作权限</div>
          <div v-else>
            <div class="perm-header">
              <span>共 <strong class="num">{{ permissions.length }}</strong> 条权限</span>
              <span class="perm-roles">角色: {{ roles.map(roleLabel).join(' / ') || '—' }}</span>
            </div>
            <div class="perm-groups">
              <div v-for="group in groupedPermissions" :key="group.module" class="perm-group">
                <div class="perm-mod">{{ moduleLabel(group.module) }}
                  <span class="muted sm">({{ group.items.length }} 项)</span>
                </div>
                <div class="perm-items">
                  <div v-for="p in group.items" :key="p.code" class="perm-item">
                    <CheckCircle2 :size="13" class="perm-check" />
                    <span class="perm-label">{{ p.label || p.code }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>

    <!-- 头像编辑弹窗 -->
    <Teleport to="body">
      <Transition name="fade">
        <div class="dialog-mask" v-if="avatarDialog.visible" @click.self="avatarDialog.visible = false"></div>
      </Transition>
      <Transition name="pop">
        <div class="dialog avatar-dialog" v-if="avatarDialog.visible">
          <div class="dialog-header">
            <h3>更换头像</h3>
            <button class="btn-icon" @click="avatarDialog.visible = false"><X :size="16" /></button>
          </div>
          <div class="dialog-body">
            <!-- 预设卡通头像 -->
            <div class="section-title">预设头像</div>
            <div class="preset-grid">
              <button v-for="p in avatarPresets" :key="p.id"
                      type="button"
                      class="preset-btn"
                      :class="{ active: form.avatar === `preset:${p.id}` }"
                      :title="p.name"
                      @click="chooseAvatar(`preset:${p.id}`)">
                <img :src="p.dataUrl" :alt="p.name" />
              </button>
              <button type="button"
                      class="preset-btn none"
                      :class="{ active: !form.avatar }"
                      @click="chooseAvatar('')" title="使用默认 (账号首字母)">
                <UserX :size="20" />
                <span class="preset-label">默认</span>
              </button>
            </div>

            <!-- 本地上传 -->
            <div class="section-title">从本地上传</div>
            <div class="upload-row">
              <input ref="fileInput" type="file" accept="image/jpeg,image/jpg,image/png"
                     style="display:none" @change="onFilePicked" />
              <button type="button" class="ctrl ctrl-ghost" :disabled="uploading"
                      @click="fileInput?.click()">
                <Upload :size="14" /> {{ uploading ? '上传中…' : '选择图片 (JPG / PNG)' }}
              </button>
              <span class="hint-sm">建议正方形, 不超过 2MB</span>
            </div>

            <div v-if="avatarDialog.error" class="error-box">{{ avatarDialog.error }}</div>
          </div>
        </div>
      </Transition>
    </Teleport>

    <NfToast v-model:visible="toastVisible" :message="toastMsg" :type="toastType" />
  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  User, KeyRound, History, Shield, Camera, ArrowLeft, X, UserX, CheckCircle2, Upload,
} from 'lucide-vue-next'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfSelect from '../components/NfSelect.vue'
import NfToast from '../components/NfToast.vue'

const router = useRouter()
const auth = useAuthStore()

// ── Toast ──
const toastVisible = ref(false)
const toastMsg = ref('')
const toastType = ref('success')
function showToast(msg, type = 'success') { toastMsg.value = msg; toastType.value = type; toastVisible.value = true }

// ── Tab ──
const tab = ref('profile')

// ── 基础数据 ──
const info = ref({})
const roles = computed(() => info.value.roles || [])
const permissions = computed(() => info.value.permissions || [])

const ROLE_LABELS = { admin: '管理员', engineer: '工程师', operator: '运营', viewer: '只读', service: '服务', fire: '消防' }
function roleLabel(slug) { return ROLE_LABELS[slug] || slug }

const MODULE_LABELS = {
  account: '账户', user: '账户', role: '角色', system: '系统', gateway: '网关',
  device: '设备', personnel: '人员', department: '部门', project: '项目', unit: '单位',
  area: '区域', floor: '楼层', alarm: '告警', alarm_rule: '告警规则', alarm_code: '告警码',
  patrol: '巡更', workorder: '工单', recording: '录音', driver: '驱动',
  driver_type: '驱动类型', product: '产品', product_type: '型号', log: '日志',
  audit: '审计', comm_log: '通信日志', config: '系统配置', notification: '通知',
}
function moduleLabel(m) { return MODULE_LABELS[m] || m }

// 全局权限元数据 (code -> {label, module, description})
const allPermMeta = ref({})  // { 'user:create': {label:'创建账户', module:'account', ...}, ... }

// 按 module 分组, 每项是 {code, label}
const groupedPermissions = computed(() => {
  const out = {}
  for (const code of permissions.value) {
    const meta = allPermMeta.value[code] || { module: code.split(':')[0] || 'misc', label: code }
    const mod = meta.module
    if (!out[mod]) out[mod] = []
    out[mod].push({ code, label: meta.label || code })
  }
  return Object.keys(out).sort().map(mod => ({
    module: mod,
    items: out[mod].sort((a, b) => a.label.localeCompare(b.label)),
  }))
})

const genderOptions = [
  { value: '', label: '未设置' },
  { value: 'M', label: '男' },
  { value: 'F', label: '女' },
]

// ── 表单 (精简版) ──
const emptyForm = () => ({
  account: '', realname: '', phone: '', email: '', avatar: '', gender: '',
})
const form = ref(emptyForm())

const displayName = computed(() => form.value.realname || form.value.account || '—')
const avatarLetter = computed(() => {
  const s = form.value.realname || form.value.account || '?'
  return s.charAt(0).toUpperCase()
})
const genderClass = computed(() => ({
  female: form.value.gender === 'F',
  male: form.value.gender === 'M',
}))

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
  }
  // 同步到 pinia + localStorage
  auth.user = data
  localStorage.setItem('netflex_user', JSON.stringify(data))
}

async function loadPermMeta() {
  try {
    const res = await api.get('/api/permissions')
    const items = res.items || res || []
    const m = {}
    for (const p of items) m[p.code] = p
    allPermMeta.value = m
  } catch { /* 拉不到就降级到 code 显示 */ }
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

// ── 密码 ──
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

// ── 登录历史 ──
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

// ── 头像预设 (6 个卡通头像: 3 男 + 3 女, 内联 SVG) ──
// db 里 users.avatar 字段长度 255, 存不下完整 data URI, 所以预设用短标识 "preset:{id}" 保存,
// 前端运行时通过 PRESET_MAP 解析为实际 data URI 用于 <img>。
function makeCartoonAvatar({ bg, skin, hair, hairPath, accessory = '' }) {
  const eyes = `<circle cx="38" cy="49" r="2.2" fill="#2a2a2a"/><circle cx="58" cy="49" r="2.2" fill="#2a2a2a"/>`
  const mouth = `<path d="M41 60 Q48 64 55 60" stroke="#2a2a2a" stroke-width="1.6" fill="none" stroke-linecap="round"/>`
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 96 96">` +
    `<circle cx="48" cy="48" r="48" fill="${bg}"/>` +
    `<circle cx="48" cy="52" r="22" fill="${skin}"/>` +
    `<path d="${hairPath}" fill="${hair}"/>` +
    accessory +
    eyes + mouth +
    `</svg>`
  return 'data:image/svg+xml;utf8,' + encodeURIComponent(svg)
}

const avatarPresets = [
  { id: 'male-1', name: '男生-短发', dataUrl: makeCartoonAvatar({
    bg: '#e3f2fd', skin: '#fde0b6', hair: '#2b1810',
    hairPath: 'M26 46 Q26 30 48 30 Q70 30 70 46 L70 42 Q66 36 48 36 Q30 36 26 42 Z',
  }) },
  { id: 'male-2', name: '男生-眼镜', dataUrl: makeCartoonAvatar({
    bg: '#e8f5e9', skin: '#fde0b6', hair: '#3e2723',
    hairPath: 'M26 46 Q26 28 48 28 Q70 28 70 46 L70 40 Q64 34 48 34 Q32 34 26 40 Z',
    accessory: '<circle cx="38" cy="49" r="6" fill="none" stroke="#3b3b3b" stroke-width="1.5"/>' +
               '<circle cx="58" cy="49" r="6" fill="none" stroke="#3b3b3b" stroke-width="1.5"/>' +
               '<path d="M44 49 L52 49" stroke="#3b3b3b" stroke-width="1.5"/>',
  }) },
  { id: 'male-3', name: '男生-板寸', dataUrl: makeCartoonAvatar({
    bg: '#fff3e0', skin: '#f5c99c', hair: '#4e342e',
    hairPath: 'M28 44 L28 40 Q28 32 48 32 Q68 32 68 40 L68 44 Q60 40 48 40 Q36 40 28 44 Z',
  }) },
  { id: 'female-1', name: '女生-长发', dataUrl: makeCartoonAvatar({
    bg: '#fce4ec', skin: '#fde0b6', hair: '#5d4037',
    hairPath: 'M22 44 Q22 24 48 24 Q74 24 74 44 L74 72 Q74 68 70 68 L70 46 Q66 40 48 40 Q30 40 26 46 L26 68 Q22 68 22 72 Z',
  }) },
  { id: 'female-2', name: '女生-马尾', dataUrl: makeCartoonAvatar({
    bg: '#f3e5f5', skin: '#fde0b6', hair: '#8b4513',
    hairPath: 'M26 46 Q26 26 48 26 Q70 26 70 46 L70 40 Q64 34 48 34 Q32 34 26 40 Z ' +
              'M72 42 Q82 46 80 58 Q76 64 70 56 L70 46 Z',
  }) },
  { id: 'female-3', name: '女生-双马尾', dataUrl: makeCartoonAvatar({
    bg: '#ffe0b2', skin: '#fde0b6', hair: '#6d4c41',
    hairPath: 'M28 46 Q28 26 48 26 Q68 26 68 46 L68 40 Q60 34 48 34 Q36 34 28 40 Z ' +
              'M20 46 Q14 56 20 66 Q28 60 28 50 Z ' +
              'M76 46 Q82 56 76 66 Q68 60 68 50 Z',
  }) },
]
const PRESET_MAP = Object.fromEntries(avatarPresets.map(p => [`preset:${p.id}`, p.dataUrl]))

// 把 avatar 字段 (db 里可能是 'preset:xxx' 或 '/uploads/...' 或空) 解析为 <img src>
function resolveAvatarSrc(val) {
  if (!val) return ''
  if (val.startsWith('preset:')) return PRESET_MAP[val] || ''
  return val
}

const fileInput = ref(null)
const uploading = ref(false)
const avatarDialog = reactive({ visible: false, error: '' })

// 图片加载失败时回退到首字母 (应对 db 里 avatar 指向已删除文件的情况)
const avatarLoadFailed = ref(false)
watch(() => form.value.avatar, () => { avatarLoadFailed.value = false })

function chooseAvatar(url) {
  form.value.avatar = url
  // 预设/默认选完立即保存, 避免用户漏点"保存"
  saveAvatarField(url)
  avatarDialog.visible = false
}

async function saveAvatarField(url) {
  // 只发 avatar 字段到 PATCH /api/me
  try {
    const data = await api.patch('/api/me', { avatar: url })
    info.value = data
    auth.user = data
    localStorage.setItem('netflex_user', JSON.stringify(data))
    showToast('头像已更新', 'success')
  } catch (e) {
    showToast(e.message || '保存失败', 'error')
  }
}

async function onFilePicked(ev) {
  const file = ev.target.files?.[0]
  ev.target.value = ''  // 允许同一文件再次选择
  if (!file) return
  avatarDialog.error = ''

  // 客户端校验
  const okTypes = ['image/jpeg', 'image/jpg', 'image/png']
  if (!okTypes.includes(file.type)) {
    avatarDialog.error = '仅支持 JPG / PNG 格式'; return
  }
  if (file.size > 2 * 1024 * 1024) {
    avatarDialog.error = '图片超过 2MB 限制'; return
  }

  uploading.value = true
  try {
    const fd = new FormData()
    fd.append('file', file)
    const res = await api.upload('/api/me/avatar', fd)
    form.value.avatar = res.avatar
    info.value = { ...info.value, avatar: res.avatar }
    auth.user = { ...auth.user, avatar: res.avatar }
    localStorage.setItem('netflex_user', JSON.stringify(auth.user))
    showToast('头像已更新', 'success')
    avatarDialog.visible = false
  } catch (e) {
    avatarDialog.error = e.message || '上传失败'
  } finally {
    uploading.value = false
  }
}

// ── 时间格式化 ──
function formatTime(iso) {
  if (!iso) return ''
  try {
    const d = new Date(iso)
    if (isNaN(d)) return iso
    const pad = n => String(n).padStart(2, '0')
    return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
  } catch { return iso }
}

// ── 退出个人中心页 ──
function exitPage() {
  if (window.history.length > 1) {
    router.back()
  } else {
    router.push('/my-project/overview')
  }
}

onMounted(async () => {
  await Promise.all([loadMe(), loadHistory(), loadPermMeta()])
})
</script>

<style scoped>
/* 顶部 */
.toolbar { display: flex; justify-content: space-between; align-items: center; padding: 0 0 10px; gap: 12px; }
.toolbar-left { flex: 1; min-width: 0; }
.tip { font-size: 12px; color: var(--text-3); margin: 4px 0 0; line-height: 1.5; }
.toolbar-right { flex-shrink: 0; }

/* Grid */
.me-grid {
  display: grid;
  grid-template-columns: 300px 1fr;
  gap: 16px;
}
@media (max-width: 960px) { .me-grid { grid-template-columns: 1fr; } }

.card {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
}

/* 左侧卡 */
.card-profile { padding: 20px; display: flex; flex-direction: column; align-items: center; gap: 14px; }
.avatar-wrap { position: relative; width: 96px; height: 96px; }
.avatar { width: 96px; height: 96px; border-radius: 50%; overflow: hidden; background: var(--surface); }
.avatar img { width: 100%; height: 100%; object-fit: cover; }
.avatar-letter {
  width: 100%; height: 100%;
  display: flex; align-items: center; justify-content: center;
  background: var(--accent); color: var(--white);
  font-size: 40px; font-weight: 600;
}
.avatar-letter.female { background: #db6b97; }
.avatar-letter.male   { background: #5a7abf; }
.avatar-edit {
  position: absolute; right: -2px; bottom: -2px;
  width: 30px; height: 30px; border-radius: 50%;
  background: var(--white); border: 1px solid var(--border);
  color: var(--text-2); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 2px 4px rgba(0,0,0,0.08);
  transition: all var(--duration) var(--ease);
}
.avatar-edit:hover { color: var(--accent); border-color: var(--accent); }

.profile-main { text-align: center; }
.profile-main .name { font-size: 16px; font-weight: 600; color: var(--text); }
.profile-main .account { font-size: 12px; color: var(--text-3); font-family: var(--font-num); margin-top: 2px; }
.role-row { display: flex; flex-wrap: wrap; gap: 4px; justify-content: center; margin-top: 8px; }
.role-badge {
  padding: 2px 9px; background: var(--accent-bg); color: var(--accent);
  border-radius: 12px; font-size: 11px; font-weight: 500;
}

.profile-meta {
  width: 100%; border-top: 1px solid var(--border-light); padding-top: 12px;
  display: flex; flex-direction: column; gap: 6px;
}
.profile-meta > div { display: flex; justify-content: space-between; font-size: 12px; }
.profile-meta .label { color: var(--text-3); }

/* 右侧卡 Tab */
.card-main { padding: 0; display: flex; flex-direction: column; }
.tabs {
  display: flex; border-bottom: 1px solid var(--border-light);
  padding: 0 16px;
}
.tab {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 12px 14px; background: transparent; border: none;
  border-bottom: 2px solid transparent;
  font-size: 13px; color: var(--text-3); cursor: pointer;
  transition: all var(--duration) var(--ease);
  font-family: var(--font-cn);
}
.tab:hover { color: var(--text); }
.tab.active { color: var(--text); border-bottom-color: var(--accent); font-weight: 500; }

.tab-body { padding: 20px; }

.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px; }
.form-row { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; }
.form-row label { font-size: 12px; font-weight: 500; color: var(--text-2); }
.ctrl-input { width: 100%; }
:deep(.nf-select .nf-select-trigger) { height: 32px; }

.actions { display: flex; gap: 10px; justify-content: flex-end; margin-top: 8px; }

.error-box {
  padding: 9px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 12px; border-radius: var(--radius-sm); margin-top: 6px;
}
.ok-box {
  padding: 9px 12px; background: var(--success-bg); color: var(--success);
  font-size: 12px; border-radius: var(--radius-sm); margin-top: 6px;
}

.empty { text-align: center; color: var(--text-3); padding: 40px 0; }

/* 登录历史表 */
.log-table { width: 100%; border-collapse: collapse; }
.log-table th, .log-table td {
  padding: 9px 10px; text-align: left; font-size: 12px;
  border-bottom: 1px solid var(--border-light);
}
.log-table th { color: var(--text-3); font-weight: 500; background: var(--surface); }
.log-table tr:last-child td { border-bottom: none; }
.td-client { max-width: 280px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.type-badge { display: inline-block; padding: 1px 8px; border-radius: 10px; font-size: 11px; }
.type-badge.login { background: var(--success-bg); color: var(--success); }
.type-badge.logout { background: var(--surface); color: var(--text-3); }
.mono { font-family: var(--font-num); }
.num { font-family: var(--font-num); color: var(--text); }

/* 我的权限 */
.perm-header {
  display: flex; justify-content: space-between; align-items: center;
  padding-bottom: 10px; margin-bottom: 14px;
  border-bottom: 1px solid var(--border-light);
  font-size: 13px; color: var(--text-2);
}
.perm-header .perm-roles { color: var(--text-3); }
.perm-groups { display: flex; flex-direction: column; gap: 12px; }
.perm-group {
  border: 1px solid var(--border-light); border-radius: var(--radius-sm);
  overflow: hidden;
}
.perm-mod {
  padding: 8px 12px; background: var(--surface);
  font-size: 12px; font-weight: 600; color: var(--text);
  border-bottom: 1px solid var(--border-light);
  display: flex; align-items: center; gap: 6px;
}
.perm-items {
  padding: 8px 12px;
  display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 4px 12px;
}
.perm-item {
  display: flex; align-items: center; gap: 6px;
  font-size: 12px; color: var(--text-2);
  padding: 4px 0;
}
.perm-check { color: var(--success); flex-shrink: 0; }
.perm-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.muted { color: var(--text-3); }
.sm { font-size: 11px; }

/* 头像弹窗 */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(3px); z-index: 500;
}
.dialog.avatar-dialog {
  position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown); z-index: 501;
  width: 440px; max-width: 92vw;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 14px 18px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 15px; font-weight: 600; }
.dialog-body { padding: 18px; }
.section-title {
  font-size: 12px; font-weight: 600; color: var(--text-2);
  margin: 0 0 10px; letter-spacing: 0.3px;
}
.preset-grid {
  display: grid; grid-template-columns: repeat(4, 1fr);
  gap: 10px; margin-bottom: 18px;
}
.preset-btn {
  position: relative;
  width: 100%; aspect-ratio: 1 / 1;
  padding: 0; background: transparent;
  border: 2px solid transparent; border-radius: 50%;
  cursor: pointer; overflow: hidden;
  transition: all var(--duration) var(--ease);
  display: flex; flex-direction: column; align-items: center; justify-content: center;
}
.preset-btn img { width: 100%; height: 100%; display: block; border-radius: 50%; }
.preset-btn:hover { border-color: var(--accent); }
.preset-btn.active { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.preset-btn.none {
  background: var(--surface); color: var(--text-3);
  border: 2px dashed var(--border); gap: 2px;
}
.preset-btn.none.active { border-style: solid; border-color: var(--accent); color: var(--accent); }
.preset-label { font-size: 10px; }

.upload-row {
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  padding-top: 14px; border-top: 1px solid var(--border-light);
}
.hint-sm { font-size: 11px; color: var(--text-3); margin: 0; line-height: 1.5; }
.btn-icon {
  width: 26px; height: 26px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer;
  border-radius: var(--radius-sm);
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

/* Transitions */
.fade-enter-active, .fade-leave-active { transition: opacity .18s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
.pop-enter-active, .pop-leave-active { transition: all .2s cubic-bezier(.22,.61,.36,1); }
.pop-enter-from, .pop-leave-to { opacity: 0; transform: translate(-50%, -50%) scale(0.96); }
</style>
