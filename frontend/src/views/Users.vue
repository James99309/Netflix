<template>
  <div class="users-page">
    <div class="page-header">
      <div>
        <h1 class="page-title">账户管理</h1>
        <p class="page-desc">管理系统用户和角色</p>
      </div>
      <button class="btn-primary" @click="openDialog()">
        <UserPlus :size="18" />
        新建账户
      </button>
    </div>

    <!-- Filters -->
    <div class="filters">
      <input v-model="search" class="filter-input" placeholder="搜索账号、姓名、手机号..." @input="fetchUsers" />
      <NfSelect v-model="filterRole" :options="roleFilterOptions" placeholder="全部角色" compact @update:modelValue="fetchUsers" />
    </div>

    <!-- Table -->
    <div class="table-wrapper">
      <table class="data-table">
        <thead>
          <tr>
            <th>账号</th>
            <th>姓名</th>
            <th>昵称</th>
            <th>手机号</th>
            <th>邮箱</th>
            <th>所属单位</th>
            <th>角色</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="user in users" :key="user.id">
            <td class="td-account">{{ user.account }}</td>
            <td>{{ user.realname || '-' }}</td>
            <td>{{ user.nickname || '-' }}</td>
            <td><span class="font-num">{{ user.phone || '-' }}</span></td>
            <td class="td-email">{{ user.email || '-' }}</td>
            <td>{{ workUnitsMap[user.work_unit_id] || '-' }}</td>
            <td><span class="role-badge" :class="user.role">{{ roleLabels[user.role] }}</span></td>
            <td><span class="status-badge" :class="user.status === 1 ? 'active' : 'frozen'">{{ user.status === 1 ? '正常' : '冻结' }}</span></td>
            <td class="td-actions">
              <button class="btn-icon" @click="openHistory(user)" title="登录历史"><History :size="16" /></button>
              <button class="btn-icon" @click="openDialog(user)" title="编辑"><Pencil :size="16" /></button>
              <button class="btn-icon" v-if="user.account !== 'admin'"
                      @click="toggleStatus(user)"
                      :title="user.status === 1 ? '禁用账户' : '启用账户'">
                <component :is="user.status === 1 ? UserX : UserCheck" :size="16" />
              </button>
              <button class="btn-icon" v-if="user.account !== 'admin'"
                      @click="resetPassword(user)" title="重置密码">
                <KeyRound :size="16" />
              </button>
              <button class="btn-icon danger" @click="confirmDelete(user)" title="删除"
                      v-if="user.account !== 'admin'"><Trash2 :size="16" /></button>
            </td>
          </tr>
          <tr v-if="users.length === 0">
            <td colspan="9" class="empty-row">暂无数据</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Dialog -->
    <div class="dialog-mask" v-if="dialogVisible" @click.self="dialogVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editingUser ? '编辑账户' : '新建账户' }}</h3>
          <button class="btn-icon" @click="dialogVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="handleSave" class="dialog-body">

          <!-- Section: 基本信息 -->
          <div class="form-section">
            <div class="form-section-title">基本信息</div>
            <div class="form-grid-2">
              <div class="form-row">
                <label>账号 <span class="required">*</span></label>
                <input v-model="form.account" class="form-input" placeholder="请输入账号" :disabled="editingUser?.account === 'admin'" />
              </div>
              <div class="form-row">
                <label>{{ editingUser ? '新密码（留空不修改）' : '密码 *' }}</label>
                <input v-model="form.password" type="password" class="form-input" :placeholder="editingUser ? '留空不修改' : '至少6位'" />
              </div>
              <div class="form-row">
                <label>真实姓名</label>
                <input v-model="form.realname" class="form-input" placeholder="请输入姓名" />
              </div>
              <div class="form-row">
                <label>昵称</label>
                <input v-model="form.nickname" class="form-input" placeholder="显示昵称" />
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
          </div>

          <!-- Section: 组织归属 -->
          <div class="form-section">
            <div class="form-section-title">组织归属</div>
            <div class="form-grid-2">
              <div class="form-row">
                <label>角色 <span class="required">*</span></label>
                <NfSelect v-model="form.role" :options="roleOptions" />
              </div>
              <div class="form-row" v-if="editingUser">
                <label>状态</label>
                <NfSelect v-model="form.status" :options="statusOptions" />
              </div>
              <div class="form-row">
                <label>所属单位</label>
                <NfSelect v-model="form.work_unit_id" :options="workUnitOptions" placeholder="未指定" />
              </div>
              <div class="form-row">
                <label>类型</label>
                <NfSelect v-model="form.type" :options="typeOptions" />
              </div>
            </div>
          </div>

          <!-- Section: 个人资料 -->
          <div class="form-section">
            <div class="form-section-title">个人资料</div>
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
              <input id="push-toggle" type="checkbox" v-model="form.push_enabled" />
              <label for="push-toggle">接收消息推送</label>
            </div>
          </div>

          <!-- Section: VIP (read-only, edit mode only) -->
          <div class="form-section readonly" v-if="editingUser">
            <div class="form-section-title">VIP 信息 <span class="readonly-tag">只读</span></div>
            <div class="ro-grid">
              <div class="ro-item"><span class="ro-label">VIP 会员</span><span>{{ editingUser.is_vip ? '是' : '否' }}</span></div>
              <div class="ro-item"><span class="ro-label">VIP 类型</span><span>{{ editingUser.vip_mode || '-' }}</span></div>
              <div class="ro-item"><span class="ro-label">到期时间</span><span>{{ formatDate(editingUser.vip_overtime) }}</span></div>
              <div class="ro-item"><span class="ro-label">自动续费</span><span>{{ editingUser.is_vip_auto_renew ? '是' : '否' }}</span></div>
            </div>
          </div>

          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="dialogVisible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? '保存中...' : '保存' }}</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <!-- Delete Confirm -->
    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认删除"
      :message="`确定删除账户「${deletingUser?.account}」？删除后该账户将无法登录。`"
      confirm-text="删除"
      @confirm="doDelete"
    />

    <!-- Status Toggle Confirm -->
    <NfConfirm
      v-model:visible="statusConfirmVisible"
      :title="statusNextValue === 0 ? '确认禁用' : '确认启用'"
      :message="statusNextValue === 0
        ? `确定禁用账户「${statusTarget?.account}」？禁用后该账户将无法登录。`
        : `确定启用账户「${statusTarget?.account}」？`"
      :confirm-text="statusNextValue === 0 ? '禁用' : '启用'"
      @confirm="doToggleStatus"
    />

    <!-- Reset Password Confirm -->
    <NfConfirm
      v-model:visible="resetConfirmVisible"
      title="确认重置密码"
      :message="`确定重置账户「${resetTarget?.account}」的密码？系统将生成一个一次性临时密码, 该用户下次登录时必须修改。`"
      confirm-text="重置"
      @confirm="doResetPassword"
    />

    <!-- Reset Password Result Modal -->
    <div class="dialog-mask" v-if="resetResultVisible" @click.self="resetResultVisible = false">
      <div class="dialog dialog-sm">
        <div class="dialog-header">
          <h3>临时密码已生成</h3>
          <button class="btn-icon" @click="resetResultVisible = false"><X :size="18" /></button>
        </div>
        <div class="dialog-body">
          <p class="reset-note">账户 <b>{{ resetResultAccount }}</b> 的临时密码:</p>
          <div class="reset-pw-box">
            <span class="reset-pw">{{ resetResultPassword }}</span>
            <button class="btn-icon" @click="copyResetPassword" title="复制"><Copy :size="16" /></button>
          </div>
          <p class="reset-warn">请立刻将此密码告知该用户, 关闭本窗口后将无法再次查看。用户下次登录时必须修改密码。</p>
          <div class="dialog-footer">
            <button type="button" class="btn-primary" @click="resetResultVisible = false">我已记下</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Login History Modal -->
    <LoginHistoryModal
      v-model:visible="historyVisible"
      :userId="historyUserId"
      :userName="historyUserName"
    />

    <NfToast v-model:visible="toastVisible" :message="toastMsg" :type="toastType" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { UserPlus, Pencil, Trash2, X, History, UserX, UserCheck, KeyRound, Copy } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import NfToast from '../components/NfToast.vue'
import LoginHistoryModal from '../components/LoginHistoryModal.vue'

const toastVisible = ref(false)
const toastMsg = ref('')
const toastType = ref('error')
function showToast(msg, type = 'error') { toastMsg.value = msg; toastType.value = type; toastVisible.value = true }

const roleLabels = { admin: '管理员', service: '服务单位', fire: '消防单位', operator: '运营单位' }

const roleOptions = [
  { value: 'admin', label: '管理员' },
  { value: 'service', label: '服务单位' },
  { value: 'fire', label: '消防单位' },
  { value: 'operator', label: '运营单位' },
]
const roleFilterOptions = [
  { value: '', label: '全部角色' },
  ...roleOptions,
]
const statusOptions = [
  { value: 1, label: '正常' },
  { value: 0, label: '冻结' },
]
const genderOptions = [
  { value: '', label: '未设置' },
  { value: 'M', label: '男' },
  { value: 'F', label: '女' },
]
const typeOptions = [
  { value: 'user', label: '普通用户' },
  { value: 'admin', label: '管理员' },
]

const users = ref([])
const search = ref('')
const filterRole = ref('')
const dialogVisible = ref(false)
const editingUser = ref(null)
const saving = ref(false)
const formError = ref('')

const emptyForm = () => ({
  account: '', password: '', realname: '', nickname: '',
  phone: '', email: '', avatar: '', gender: '',
  role: 'operator', type: 'user', work_unit_id: null, status: 1,
  province: '', city: '', county: '', summary: '', push_enabled: false,
})
const form = ref(emptyForm())

// Work units
const workUnits = ref([])
const workUnitsMap = computed(() => {
  const m = {}
  for (const w of workUnits.value) m[w.id] = w.name
  return m
})
const workUnitOptions = computed(() => [
  { value: null, label: '未指定' },
  ...workUnits.value.map(w => ({ value: w.id, label: w.name })),
])

async function fetchWorkUnits() {
  try {
    workUnits.value = await api.get('/api/work_units')
  } catch (e) {
    // 不致命，静默失败
    workUnits.value = []
  }
}

async function fetchUsers() {
  const params = new URLSearchParams()
  if (search.value) params.set('q', search.value)
  if (filterRole.value) params.set('role', filterRole.value)
  const qs = params.toString()
  users.value = await api.get(`/api/users${qs ? '?' + qs : ''}`)
}

function openDialog(user = null) {
  editingUser.value = user
  formError.value = ''
  if (user) {
    form.value = {
      account: user.account,
      password: '',
      realname: user.realname || '',
      nickname: user.nickname || '',
      phone: user.phone || '',
      email: user.email || '',
      avatar: user.avatar || '',
      gender: user.gender || '',
      role: user.role,
      type: user.type || 'user',
      work_unit_id: user.work_unit_id || null,
      status: user.status,
      province: user.province || '',
      city: user.city || '',
      county: user.county || '',
      summary: user.summary || '',
      push_enabled: !!user.push_enabled,
    }
  } else {
    form.value = emptyForm()
  }
  dialogVisible.value = true
}

async function handleSave() {
  formError.value = ''
  saving.value = true
  try {
    const data = { ...form.value }
    if (!data.password) delete data.password
    if (editingUser.value) {
      await api.put(`/api/users/${editingUser.value.id}`, data)
    } else {
      if (!data.password || data.password.length < 6) { formError.value = '密码至少6位'; saving.value = false; return }
      await api.post('/api/users', data)
    }
    dialogVisible.value = false
    fetchUsers()
  } catch (e) {
    formError.value = e.message
  } finally {
    saving.value = false
  }
}

const deleteConfirmVisible = ref(false)
const deletingUser = ref(null)

function confirmDelete(user) {
  deletingUser.value = user
  deleteConfirmVisible.value = true
}

async function doDelete() {
  if (!deletingUser.value) return
  try {
    await api.delete(`/api/users/${deletingUser.value.id}`)
    fetchUsers()
  } catch (e) {
    showToast(e.message)
  }
  deletingUser.value = null
}

// Login history modal
const historyVisible = ref(false)
const historyUserId = ref(null)
const historyUserName = ref('')

function openHistory(user) {
  historyUserId.value = user.id
  historyUserName.value = user.realname || user.account
  historyVisible.value = true
}

// 启用/禁用账户
const statusConfirmVisible = ref(false)
const statusTarget = ref(null)
const statusNextValue = ref(1)
function toggleStatus(user) {
  statusTarget.value = user
  statusNextValue.value = user.status === 1 ? 0 : 1
  statusConfirmVisible.value = true
}
async function doToggleStatus() {
  if (!statusTarget.value) return
  try {
    await api.patch(`/api/users/${statusTarget.value.id}/status`, { status: statusNextValue.value })
    showToast(statusNextValue.value === 1 ? '账户已启用' : '账户已禁用', 'success')
    fetchUsers()
  } catch (e) {
    showToast(e.message)
  }
  statusTarget.value = null
}

// 重置密码
const resetConfirmVisible = ref(false)
const resetTarget = ref(null)
const resetResultVisible = ref(false)
const resetResultPassword = ref('')
const resetResultAccount = ref('')
function resetPassword(user) {
  resetTarget.value = user
  resetConfirmVisible.value = true
}
async function doResetPassword() {
  if (!resetTarget.value) return
  try {
    const res = await api.post(`/api/users/${resetTarget.value.id}/reset-password`, {})
    resetResultAccount.value = resetTarget.value.account
    resetResultPassword.value = res.one_time_password
    resetResultVisible.value = true
    fetchUsers()
  } catch (e) {
    showToast(e.message)
  }
  resetTarget.value = null
}
function copyResetPassword() {
  if (!resetResultPassword.value) return
  try {
    navigator.clipboard.writeText(resetResultPassword.value)
    showToast('已复制到剪贴板', 'success')
  } catch {
    showToast('复制失败, 请手动选取')
  }
}

function formatDate(iso) {
  if (!iso) return '-'
  try { return new Date(iso).toLocaleString('zh-CN') } catch { return iso }
}

onMounted(() => {
  fetchUsers()
  fetchWorkUnits()
})
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 24px; }
.page-title { font-size: 28px; font-weight: 700; margin-bottom: 4px; }
.page-desc { font-size: 15px; color: var(--text-3); }

.btn-primary {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 20px; border: none;
  border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg);
  font-size: 14px; font-weight: 600; cursor: pointer;
  transition: all var(--duration) var(--ease);
}
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }

.btn-secondary {
  padding: 10px 20px; border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  background: var(--white); color: var(--text);
  font-size: 14px; cursor: pointer;
  transition: all var(--duration) var(--ease);
}
.btn-secondary:hover { background: var(--surface); }

.btn-icon {
  width: 32px; height: 32px; border: none;
  border-radius: var(--radius-sm); background: transparent;
  color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all var(--duration) var(--ease);
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.btn-icon.danger:hover { background: var(--danger-bg); color: var(--danger); }

.filters { display: flex; gap: 12px; margin-bottom: 16px; }
.filter-input {
  height: 40px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn);
  outline: none; transition: border-color var(--duration) var(--ease);
}
.filter-input { flex: 1; min-width: 200px; }
.filter-input:focus { border-color: var(--accent); }

.table-wrapper {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  overflow: hidden;
  overflow-x: auto;
}
.data-table { width: 100%; border-collapse: collapse; min-width: 1000px; }
.data-table th {
  text-align: left; padding: 12px 16px;
  font-size: 13px; font-weight: 500;
  color: var(--text-3); border-bottom: 1px solid var(--border-light);
  background: var(--surface); white-space: nowrap;
}
.data-table td {
  padding: 14px 16px; font-size: 14px;
  border-bottom: 1px solid var(--border-light);
}
.data-table tr:last-child td { border-bottom: none; }
.data-table tr:hover td { background: var(--surface); }
.td-account { font-weight: 500; }
.td-email { color: var(--text-2); }
.td-actions { display: flex; gap: 4px; }
.font-num { font-family: var(--font-num); }
.empty-row { text-align: center; color: var(--text-3); padding: 40px !important; }

.role-badge {
  display: inline-block; padding: 3px 10px;
  border-radius: 20px; font-size: 12px; font-weight: 500;
}
.role-badge.admin { background: var(--accent-bg); color: var(--accent); }
.role-badge.service { background: rgba(90,122,191,0.08); color: #5a7abf; }
.role-badge.fire { background: var(--danger-bg); color: var(--danger); }
.role-badge.operator { background: var(--success-bg); color: var(--success); }

.status-badge {
  display: inline-block; padding: 3px 10px;
  border-radius: 20px; font-size: 12px; font-weight: 500;
}
.status-badge.active { background: var(--success-bg); color: var(--success); }
.status-badge.frozen { background: var(--danger-bg); color: var(--danger); }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
  z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 720px; max-width: 92vw; max-height: 90vh; overflow-y: auto;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 20px 24px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 18px; font-weight: 600; }
.dialog-body { padding: 24px; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 24px; }

/* Form sections */
.form-section {
  padding: 16px 0 4px;
  border-bottom: 1px solid var(--border-light);
  margin-bottom: 16px;
}
.form-section:last-of-type { border-bottom: none; }
.form-section-title {
  font-size: 13px; font-weight: 600;
  color: var(--text-2);
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 14px;
}
.form-section.readonly { background: var(--surface); border-radius: var(--radius-md); padding: 16px; }
.readonly-tag {
  display: inline-block; margin-left: 8px; padding: 2px 8px;
  background: var(--border-light); color: var(--text-3);
  border-radius: 10px; font-size: 11px; font-weight: 500;
  text-transform: none; letter-spacing: 0;
}

.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px; }
.form-grid-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 0 12px; }

.form-row { margin-bottom: 16px; }
.form-row label { display: block; font-size: 13px; font-weight: 500; color: var(--text-2); margin-bottom: 6px; }
.required { color: var(--danger); }
.form-row .form-input {
  width: 100%; height: 40px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn); outline: none;
  transition: border-color var(--duration) var(--ease);
}
.form-row .form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-textarea { height: auto; padding: 10px 14px; resize: vertical; }

.form-check { display: flex; align-items: center; gap: 8px; margin-bottom: 4px; }
.form-check input[type="checkbox"] { width: 16px; height: 16px; cursor: pointer; }
.form-check label { margin: 0; font-size: 14px; color: var(--text-2); cursor: pointer; }

/* VIP read-only grid */
.ro-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 16px; }
.ro-item { display: flex; justify-content: space-between; gap: 12px; font-size: 14px; }
.ro-label { color: var(--text-3); }

.form-error { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 14px; border-radius: var(--radius-sm); }

/* Reset password result modal */
.dialog-sm { width: 440px; }
.reset-note { font-size: 14px; color: var(--text-2); margin-bottom: 12px; }
.reset-pw-box {
  display: flex; align-items: center; gap: 8px;
  padding: 14px 16px; margin-bottom: 12px;
  background: var(--surface); border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
}
.reset-pw {
  flex: 1; font-family: var(--font-num); font-size: 20px; font-weight: 600;
  letter-spacing: 2px; color: var(--accent); user-select: all;
}
.reset-warn {
  padding: 10px 14px; background: var(--danger-bg); color: var(--danger);
  font-size: 13px; border-radius: var(--radius-sm); margin-bottom: 16px;
}
</style>
