<!--
  Users.vue — 账户管理 (V2)
  - PageLayout + NfBreadcrumb 统一外壳
  - 角色选项走 /api/roles 动态加载 (不再硬编码 service/fire/operator)
  - 新建/编辑 改为右侧抽屉 (参照 GatewayPairingDrawer 风格)
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '账户管理' }]" />
      <div class="toolbar">
        <div class="toolbar-left">
          <p class="tip">
            管理本平台的登录账户, 为每个账户分配一个或多个角色 (角色与权限请到「角色与权限」页维护)。
          </p>
        </div>
        <div class="toolbar-right">
          <button class="ctrl ctrl-primary" @click="openDrawer()" v-if="auth.isAdmin">
            <UserPlus :size="14" /> 新建账户
          </button>
        </div>
      </div>
      <div class="filter-bar">
        <input v-model="search" class="ctrl ctrl-input filter-input"
               placeholder="搜索账号" @input="debouncedFetch" />
        <NfSelect v-model="filterRoleSlug" :options="roleFilterOptions" placeholder="全部角色"
                  compact @update:modelValue="onFilterChange" />
        <NfSelect v-model="filterStatus" :options="statusFilterOptions" placeholder="全部状态"
                  compact @update:modelValue="onFilterChange" />
      </div>
    </template>

    <!-- Table -->
    <div class="table-card">
      <table v-data-table="'users'" class="data-table">
        <colgroup>
          <col style="width: 8%" />
          <col style="width: 16%" />
          <col style="width: 14%" />
          <col style="width: 12%" />
          <col style="width: 16%" />
          <col style="width: 16%" />
          <col style="width: 18%" />
        </colgroup>
        <thead>
          <tr>
            <th>序号</th>
            <th>账号</th>
            <th>角色</th>
            <th>状态</th>
            <th>创建时间</th>
            <th>最近登录</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading"><td colspan="7" class="center muted" style="padding:30px">加载中…</td></tr>
          <tr v-else-if="!users.length"><td colspan="7" class="center muted" style="padding:30px">
            暂无账户 — 点右上角 <strong>新建账户</strong> 添加
          </td></tr>
          <tr v-for="(user, i) in users" :key="user.id">
            <td class="col-idx mono">{{ (page - 1) * pageSize + i + 1 }}</td>
            <td>
              <div class="account-cell">
                <span class="account">{{ user.account }}</span>
                <span v-if="user.must_change_password" class="pill-tag warn" title="首次登录必须改密">待改密</span>
              </div>
            </td>
            <td>
              <div class="role-cell">
                <span v-for="r in (user.roles || [])" :key="r.id"
                      class="role-badge" :class="{ system: r.is_system }">
                  {{ r.name }}
                </span>
                <span v-if="!(user.roles || []).length" class="muted sm">—</span>
              </div>
            </td>
            <td>
              <span class="pill-tag" :class="user.status === 1 ? 'ok' : 'frozen'">
                {{ user.status === 1 ? '正常' : '冻结' }}
              </span>
            </td>
            <td class="col-time mono">{{ formatTime(user.created_at) }}</td>
            <td class="col-time mono">
              <span :class="{ muted: !user.last_login_at }">{{ formatTime(user.last_login_at) || '从未登录' }}</span>
            </td>
            <td class="col-actions">
              <button class="btn-icon" @click="openHistory(user)" title="登录历史">
                <History :size="15" />
              </button>
              <button class="btn-icon" @click="openDrawer(user)" title="编辑" v-if="auth.isAdmin">
                <Pencil :size="15" />
              </button>
              <button class="btn-icon" v-if="auth.isAdmin && user.account !== 'admin'"
                      @click="toggleStatus(user)"
                      :title="user.status === 1 ? '禁用账户' : '启用账户'">
                <component :is="user.status === 1 ? UserX : UserCheck" :size="15" />
              </button>
              <button class="btn-icon" v-if="auth.isAdmin && user.account !== 'admin'"
                      @click="askResetPassword(user)" title="重置密码">
                <KeyRound :size="15" />
              </button>
              <button class="btn-icon danger" v-if="auth.isAdmin && user.account !== 'admin'"
                      @click="askDelete(user)" title="删除">
                <Trash2 :size="15" />
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 分页条 (吸底) -->
    <template #bottom>
      <NfPagination
        :total="total"
        :page="page"
        :page-size="pageSize"
        @update:page="v => { page = v; fetchUsers() }"
        @update:page-size="v => { pageSize = v; page = 1; fetchUsers() }"
      />
    </template>

    <!-- 新建/编辑 抽屉 -->
    <Teleport to="body">
      <Transition name="drawer-fade">
        <div class="drawer-mask" v-if="drawerVisible" @click.self="closeDrawer"></div>
      </Transition>
      <Transition name="drawer-slide">
        <aside class="drawer-panel" v-if="drawerVisible" role="dialog">
          <header class="drawer-header">
            <h3 class="drawer-title">{{ editingUser ? '编辑账户' : '新建账户' }}</h3>
            <button class="btn-icon" @click="closeDrawer"><X :size="18" /></button>
          </header>

          <form @submit.prevent="handleSave" class="drawer-body">

            <!-- 创建模式: 极简 (账号 + 角色) -->
            <template v-if="!editingUser">
              <div class="info-banner">
                <Info :size="14" />
                新账号初始密码统一为 <strong>123456</strong>, 首次登录时将强制修改。
              </div>
              <section class="form-section">
                <div class="form-row">
                  <label>账号 <span class="required">*</span></label>
                  <input v-model="form.account" class="ctrl ctrl-input"
                         placeholder="登录用账号" autofocus />
                </div>
              </section>

              <section class="form-section">
                <div class="form-section-title">
                  角色 <span class="required">*</span>
                  <span class="sm muted">(一个账户只能拥有一种角色)</span>
                </div>
                <div v-if="loadingRoles" class="muted center pad">加载角色中…</div>
                <div v-else-if="!allRoles.length" class="muted center pad">
                  暂无可选角色 — 请先到「角色与权限」创建
                </div>
                <div v-else class="role-picker">
                  <label v-for="r in allRoles" :key="r.id" class="role-opt"
                         :class="{ active: selectedRoleId === r.id }">
                    <input type="radio" name="role-pick"
                           :value="r.id" v-model="selectedRoleId" />
                    <div class="role-opt-main">
                      <div class="role-opt-name">
                        <strong>{{ r.name }}</strong>
                        <code class="mono dim">{{ r.slug }}</code>
                        <span v-if="r.is_system" class="pill-tag gray">内置</span>
                      </div>
                      <p v-if="r.description" class="role-opt-desc">{{ r.description }}</p>
                    </div>
                  </label>
                </div>
                <p class="hint-sm">
                  角色权限内容请到 <router-link to="/roles" class="link">角色与权限</router-link> 页维护。
                </p>
              </section>
            </template>

            <!-- 编辑模式: 与列表对齐, 只维护账号/角色/状态 -->
            <template v-else>
              <section class="form-section">
                <div class="form-grid-2">
                  <div class="form-row">
                    <label>账号</label>
                    <input v-model="form.account" class="ctrl ctrl-input" disabled />
                  </div>
                  <div class="form-row">
                    <label>账户状态</label>
                    <NfSelect v-model="form.status" :options="statusOptions"
                              :disabled="editingUser?.account === 'admin'" />
                  </div>
                </div>
                <p v-if="editingUser.account !== 'admin'" class="hint-sm">
                  如需重置此账户密码, 请关闭此面板, 在列表操作列点击
                  <KeyRound :size="12" style="vertical-align:-2px" /> 图标。
                </p>
              </section>

              <section class="form-section">
                <div class="form-section-title">
                  角色 <span class="required">*</span>
                  <span class="sm muted">(一个账户只能拥有一种角色)</span>
                </div>
                <div v-if="loadingRoles" class="muted center pad">加载角色中…</div>
                <div v-else-if="!allRoles.length" class="muted center pad">暂无可选角色</div>
                <div v-else class="role-picker">
                  <label v-for="r in allRoles" :key="r.id" class="role-opt"
                         :class="{ active: selectedRoleId === r.id }">
                    <input type="radio" name="role-pick-edit"
                           :value="r.id" v-model="selectedRoleId" />
                    <div class="role-opt-main">
                      <div class="role-opt-name">
                        <strong>{{ r.name }}</strong>
                        <code class="mono dim">{{ r.slug }}</code>
                        <span v-if="r.is_system" class="pill-tag gray">内置</span>
                      </div>
                      <p v-if="r.description" class="role-opt-desc">{{ r.description }}</p>
                    </div>
                  </label>
                </div>
              </section>
            </template>

          </form>

          <footer class="drawer-footer">
            <div class="form-error" v-if="formError">{{ formError }}</div>
            <div class="footer-btns">
              <button type="button" class="ctrl ctrl-ghost" @click="closeDrawer" :disabled="saving">取消</button>
              <button type="button" class="ctrl ctrl-primary" @click="handleSave" :disabled="saving">
                {{ saving ? '保存中…' : (editingUser ? '保存修改' : '创建账户') }}
              </button>
            </div>
          </footer>
        </aside>
      </Transition>
    </Teleport>

    <!-- 确认弹窗 -->
    <NfConfirm v-model:visible="deleteConfirmVisible" title="确认删除"
               :message="`确定删除账户「${deletingUser?.account}」? 删除后该账户将无法登录。`"
               confirm-text="删除" @confirm="doDelete" />

    <NfConfirm v-model:visible="statusConfirmVisible"
               :title="statusNextValue === 0 ? '确认禁用' : '确认启用'"
               :message="statusNextValue === 0
                 ? `确定禁用账户「${statusTarget?.account}」? 禁用后无法登录。`
                 : `确定启用账户「${statusTarget?.account}」?`"
               :confirm-text="statusNextValue === 0 ? '禁用' : '启用'"
               @confirm="doToggleStatus" />

    <NfConfirm v-model:visible="resetConfirmVisible" title="确认重置密码"
               :message="`确定将账户「${resetTarget?.account}」的密码重置为系统默认值 123456? 该用户下次登录时必须修改密码。`"
               confirm-text="重置为 123456" @confirm="doResetPassword" />

    <LoginHistoryModal v-model:visible="historyVisible" :userId="historyUserId" :userName="historyUserName" />
    <NfToast v-model:visible="toastVisible" :message="toastMsg" :type="toastType" />
  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { api } from '../api'
import {
  UserPlus, Pencil, Trash2, X, History, UserX, UserCheck, KeyRound, Info,
} from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import NfToast from '../components/NfToast.vue'
import NfPagination from '../components/NfPagination.vue'
import LoginHistoryModal from '../components/LoginHistoryModal.vue'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()

// ── Toast ──
const toastVisible = ref(false)
const toastMsg = ref('')
const toastType = ref('success')
function showToast(msg, type = 'success') { toastMsg.value = msg; toastType.value = type; toastVisible.value = true }

// ── 数据 ──
const users = ref([])
const loading = ref(false)
const allRoles = ref([])
const loadingRoles = ref(false)

// 分页
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

// ── 过滤 ──
const search = ref('')
const filterRoleSlug = ref('')
const filterStatus = ref('')
const roleFilterOptions = computed(() => [
  { value: '', label: '全部角色' },
  ...allRoles.value.map(r => ({ value: r.slug, label: r.name })),
])
const statusFilterOptions = [
  { value: '', label: '全部状态' },
  { value: '1', label: '正常' },
  { value: '0', label: '冻结' },
]
const statusOptions = [
  { value: 1, label: '正常' },
  { value: 0, label: '冻结' },
]
let fetchTimer = null
function debouncedFetch() {
  clearTimeout(fetchTimer)
  fetchTimer = setTimeout(() => { page.value = 1; fetchUsers() }, 300)
}
function onFilterChange() { page.value = 1; fetchUsers() }

async function fetchUsers() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    if (search.value) params.set('q', search.value)
    if (filterRoleSlug.value) params.set('role_slug', filterRoleSlug.value)
    if (filterStatus.value) params.set('status', filterStatus.value)
    params.set('page', String(page.value))
    params.set('page_size', String(pageSize.value))
    const res = await api.get(`/api/users?${params.toString()}`)
    users.value = res.items || []
    total.value = res.total || 0
  } catch (e) {
    showToast(e.message || '加载失败', 'error')
  } finally { loading.value = false }
}

async function fetchRoles() {
  loadingRoles.value = true
  try {
    const res = await api.get('/api/roles')
    allRoles.value = res.items || res || []
  } catch {
    allRoles.value = []
  } finally { loadingRoles.value = false }
}

// ── 抽屉 ──
const drawerVisible = ref(false)
const editingUser = ref(null)
const saving = ref(false)
const formError = ref('')

const emptyForm = () => ({ account: '', status: 1 })
const form = reactive(emptyForm())
const selectedRoleId = ref(null)

function openDrawer(user = null) {
  editingUser.value = user
  formError.value = ''
  Object.assign(form, emptyForm())
  selectedRoleId.value = null
  if (user) {
    Object.assign(form, { account: user.account, status: user.status })
    const firstRole = (user.roles || [])[0]
    selectedRoleId.value = firstRole ? firstRole.id : null
  }
  drawerVisible.value = true
}

function closeDrawer() {
  if (saving.value) return
  drawerVisible.value = false
}

async function handleSave() {
  formError.value = ''
  if (!form.account.trim()) { formError.value = '账号不能为空'; return }
  if (!selectedRoleId.value) { formError.value = '请选择一个角色'; return }
  saving.value = true
  try {
    const role_ids = selectedRoleId.value ? [selectedRoleId.value] : []
    if (editingUser.value) {
      // 编辑: 只改状态 + 角色
      const payload = { status: form.status, role_ids }
      await api.put(`/api/users/${editingUser.value.id}`, payload)
      showToast('账户已更新', 'success')
    } else {
      // 创建: 极简, 只传账号 + 角色 (密码/其它字段后端默认)
      const payload = {
        account: form.account.trim(),
        role_ids,
      }
      await api.post('/api/users', payload)
      showToast('账户已创建, 初始密码: 123456', 'success')
    }
    drawerVisible.value = false
    await fetchUsers()
  } catch (e) {
    formError.value = e.message || '保存失败'
  } finally { saving.value = false }
}

// ── 删除 ──
const deleteConfirmVisible = ref(false)
const deletingUser = ref(null)
function askDelete(user) { deletingUser.value = user; deleteConfirmVisible.value = true }
async function doDelete() {
  if (!deletingUser.value) return
  try {
    await api.delete(`/api/users/${deletingUser.value.id}`)
    await fetchUsers()
    showToast('已删除', 'success')
  } catch (e) { showToast(e.message, 'error') }
  deletingUser.value = null
}

// ── 启用/禁用 ──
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
    await fetchUsers()
  } catch (e) { showToast(e.message, 'error') }
  statusTarget.value = null
}

// ── 重置密码 ──
const resetConfirmVisible = ref(false)
const resetTarget = ref(null)
function askResetPassword(user) { resetTarget.value = user; resetConfirmVisible.value = true }
async function doResetPassword() {
  if (!resetTarget.value) return
  const account = resetTarget.value.account
  try {
    await api.post(`/api/users/${resetTarget.value.id}/reset-password`, {})
    showToast(`账户「${account}」密码已重置为 123456, 下次登录需修改`, 'success')
    await fetchUsers()
  } catch (e) { showToast(e.message, 'error') }
  resetTarget.value = null
}

// ── 登录历史 ──
const historyVisible = ref(false)
const historyUserId = ref(null)
const historyUserName = ref('')
function openHistory(user) {
  historyUserId.value = user.id
  historyUserName.value = user.realname || user.account
  historyVisible.value = true
}

function formatTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d)) return iso
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

onMounted(async () => {
  await Promise.all([fetchUsers(), fetchRoles()])
})
</script>

<style scoped>
/* 顶部工具栏 */
.toolbar { display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; padding: 0 0 10px; }
.toolbar-left { flex: 1; min-width: 0; }
.tip { font-size: 12px; color: var(--text-3); margin: 4px 0 0; line-height: 1.5; }
.toolbar-right { display: flex; gap: 8px; align-items: center; flex-shrink: 0; }

.filter-bar {
  display: flex; gap: 10px; align-items: center;
  padding-top: 10px; border-top: 1px dashed var(--border-light); flex-wrap: wrap;
}
.filter-bar .filter-input { min-width: 280px; flex: 0 1 320px; }
/* NfSelect (compact / 非 compact) 在本页统一为 32px, 与其它控件对齐 */
:deep(.nf-select .nf-select-trigger) { height: 32px; }

/* 表格卡片 */
.table-card {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md); overflow-x: auto;
}
.data-table {
  width: 100%; border-collapse: collapse;
  width: max-content; min-width: 100%; table-layout: auto;
}
.data-table thead th {
  padding: 10px 14px; text-align: left; font-size: 12px; font-weight: 500;
  color: var(--text-3); background: var(--surface);
  border-bottom: 1px solid var(--border-light); white-space: nowrap;
}
.data-table tbody td {
  padding: 12px 14px; text-align: left; font-size: 13px; color: var(--text);
  border-bottom: 1px solid var(--border-light); vertical-align: middle;
}
.data-table tbody tr:last-child td { border-bottom: none; }
.data-table tbody tr:hover td { background: var(--surface-hover, var(--surface)); }
.data-table th, .data-table td {
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.data-table td.col-idx { color: var(--text-3); font-size: 12px; font-family: var(--font-num); }
.data-table td.col-time { font-size: 12px; color: var(--text-2); font-family: var(--font-num); }
.data-table td.col-actions { white-space: nowrap; }

.account-cell { display: flex; align-items: center; gap: 6px; }
.account { font-weight: 500; color: var(--text); }
.role-cell { display: flex; flex-wrap: wrap; gap: 4px; }

.pill-tag {
  display: inline-block; padding: 2px 8px; border-radius: 20px;
  font-size: 11px; font-weight: 500;
}
.pill-tag.ok { background: var(--success-bg); color: var(--success); }
.pill-tag.frozen { background: var(--surface); color: var(--text-3); }
.pill-tag.warn { background: var(--warning-bg, #fef3c7); color: var(--warning, #b45309); }
.pill-tag.gray { background: var(--surface); color: var(--text-3); }

.role-badge {
  display: inline-block; padding: 2px 9px; background: var(--accent-bg); color: var(--accent);
  border-radius: 12px; font-size: 11px; font-weight: 500;
}
.role-badge.system { background: var(--surface); color: var(--text-2); }

.btn-icon {
  width: 28px; height: 28px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer;
  border-radius: var(--radius-sm);
  display: inline-flex; align-items: center; justify-content: center;
  transition: all var(--duration) var(--ease);
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.btn-icon.danger:hover { background: var(--danger-bg); color: var(--danger); }

.mono { font-family: var(--font-num); }
.muted { color: var(--text-3); }
.dim { color: var(--text-3); font-weight: 400; }
.sm { font-size: 11px; }
.center { text-align: center; }
.pad { padding: 20px 10px; }
.link { color: var(--accent); text-decoration: none; }
.link:hover { text-decoration: underline; }

/* ── 抽屉 ── */
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3);
  backdrop-filter: blur(3px); z-index: 500;
}
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 620px; max-width: 100vw;
  background: var(--white); box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; z-index: 501;
}
.drawer-header {
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center; flex-shrink: 0;
}
.drawer-title { font-size: 16px; font-weight: 600; }
.drawer-body { flex: 1; overflow-y: auto; padding: 16px 20px; }
.drawer-footer {
  padding: 12px 20px; border-top: 1px solid var(--border-light);
  flex-shrink: 0; display: flex; flex-direction: column; gap: 8px;
}
.footer-btns { display: flex; justify-content: flex-end; gap: 8px; }
.form-error {
  padding: 8px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 12px; border-radius: var(--radius-sm); line-height: 1.5;
}
.info-banner {
  display: flex; align-items: center; gap: 6px;
  padding: 9px 12px; margin-bottom: 12px;
  background: var(--accent-bg); color: var(--accent);
  font-size: 12px; border-radius: var(--radius-sm); line-height: 1.5;
}
.info-banner strong { font-family: var(--font-num); letter-spacing: 1px; }

.form-section {
  padding-bottom: 16px; margin-bottom: 16px;
  border-bottom: 1px solid var(--border-light);
}
.form-section:last-child { border-bottom: none; margin-bottom: 0; }
.form-section-title {
  font-size: 13px; font-weight: 600; color: var(--text-2);
  letter-spacing: 0.3px; margin-bottom: 12px;
  display: flex; align-items: center; gap: 8px;
}
.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px; }
.form-row { display: flex; flex-direction: column; gap: 5px; margin-bottom: 10px; }
.form-row label {
  font-size: 12px; font-weight: 500; color: var(--text-2);
}
.required { color: var(--danger); }
.hint-sm { font-size: 11px; color: var(--text-3); margin: 8px 0 0; line-height: 1.5; }

/* ── 控件 .ctrl 复用全局 tokens.css (高度 --ctrl-h: 32px), 只扩展 Users 场景 ── */
.ctrl-input { width: 100%; }

/* 角色选择器 */
.role-picker { display: flex; flex-direction: column; gap: 6px; }
.role-opt {
  display: flex; align-items: flex-start; gap: 10px;
  padding: 10px 12px; border: 1px solid var(--border-light);
  border-radius: var(--radius-sm); cursor: pointer;
  transition: all var(--duration) var(--ease);
}
.role-opt:hover { background: var(--surface); }
.role-opt.active { border-color: var(--accent); background: var(--accent-bg); }
.role-opt input[type=checkbox],
.role-opt input[type=radio] { margin-top: 3px; cursor: pointer; }
.role-opt-main { flex: 1; min-width: 0; }
.role-opt-name { display: flex; align-items: baseline; gap: 6px; flex-wrap: wrap; }
.role-opt-name strong { font-size: 13px; color: var(--text); }
.role-opt-desc { font-size: 11px; color: var(--text-3); margin: 3px 0 0; line-height: 1.5; }

/* Transitions */
.drawer-fade-enter-active,.drawer-fade-leave-active { transition: opacity .18s ease; }
.drawer-fade-enter-from,.drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active,.drawer-slide-leave-active { transition: transform .22s cubic-bezier(.22,.61,.36,1); }
.drawer-slide-enter-from,.drawer-slide-leave-to { transform: translateX(100%); }
</style>
