<!--
  网关列表 — G-010
  数据源: GET /api/edges (现有接口)
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '网关管理' }, { label: '网关列表' }]" />

      <div class="toolbar">
        <div class="filters">
          <span class="ctrl-wrap">
            <Search :size="14" class="ctrl-icon" />
            <input
              v-model="search"
              class="ctrl ctrl-with-icon"
              placeholder="搜索网关名称 / IP"
              style="width: 260px"
            />
          </span>

          <select class="ctrl" v-model="filters.project_id" title="按项目筛选">
            <option :value="''">项目：全部</option>
            <option v-for="p in projects" :key="p.id" :value="p.id">项目：{{ p.name }}</option>
          </select>

          <select class="ctrl" v-model="filters.status" title="按运行状态筛选">
            <option :value="''">运行状态：全部</option>
            <option value="online">运行状态：在线</option>
            <option value="offline">运行状态：离线</option>
            <option value="unactivated">运行状态：未激活</option>
          </select>

          <select class="ctrl" v-model="filters.enabled" title="按启用状态筛选">
            <option :value="''">启用状态：全部</option>
            <option value="enabled">启用状态：已启用</option>
            <option value="disabled">启用状态：已禁用</option>
          </select>

          <button class="ctrl ctrl-ghost" @click="reload" title="重新从服务器拉取数据">
            <Search :size="14" />
            搜索
          </button>

          <button class="ctrl ctrl-ghost" @click="clearFilters" title="清空所有搜索/筛选条件">
            <X :size="14" />
            清空条件
          </button>
        </div>

        <button class="ctrl ctrl-primary" @click="openCreateDialog">
          <Plus :size="14" />
          新建网关
        </button>
      </div>
    </template>

    <div class="table-wrap">
      <table class="t">
        <thead>
          <tr>
            <th class="col-idx">#</th>
            <th>网关名称</th>
            <th>所属项目</th>
            <th>IP</th>
            <th>运行状态</th>
            <th class="col-num">驱动数</th>
            <th>驱动状态</th>
            <th>最近心跳</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="loading">
            <td colspan="9" class="muted center">加载中...</td>
          </tr>
          <tr v-else-if="filtered.length === 0">
            <td colspan="9" class="muted center">暂无网关</td>
          </tr>
          <tr v-for="(g, i) in filtered" :key="g.id">
            <td class="col-idx mono">{{ i + 1 }}</td>
            <td class="col-name">
              <router-link :to="'/gateways/' + g.id" class="name-link">{{ g.name }}</router-link>
              <span v-if="!g.enabled" class="badge badge-muted">已禁用</span>
            </td>
            <td>{{ projectName(g.project_id) || '—' }}</td>
            <td class="mono">{{ g.last_used_ip || '—' }}</td>
            <td>
              <span class="status-dot" :class="statusClass(runtimeStatus(g))"></span>
              {{ statusLabel(runtimeStatus(g)) }}
            </td>
            <td class="mono col-num">{{ g.targets.length }}</td>
            <td>
              <span v-if="g.targets.length === 0" class="muted">—</span>
              <span v-else-if="driverStatus(g) === 'all_running'" class="badge badge-ok">全部运行</span>
              <span v-else-if="driverStatus(g) === 'partial_issue'" class="badge badge-warn">部分异常</span>
              <span v-else-if="driverStatus(g) === 'all_stopped'" class="badge badge-err">全部停止</span>
              <span v-else class="badge badge-muted">混合</span>
            </td>
            <td class="mono">{{ fmtTime(g.last_used_at) }}</td>
            <td>
              <router-link :to="'/gateways/' + g.id" class="ctrl ctrl-sm ctrl-ghost">
                <Eye :size="14" />
                详情
              </router-link>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 新建网关弹窗 -->
    <div v-if="createDialogVisible" class="dialog-mask" @click.self="createDialogVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>新建网关</h3>
          <button class="dialog-close" @click="createDialogVisible = false">
            <X :size="16" />
          </button>
        </div>
        <div class="dialog-body">
          <p class="tip">
            💡 创建后会返回 <b>API Key</b>，请立刻复制到网关的 <code>.env</code> 文件里。
            <br />
            （后续 G-011 会提供配对码流程，不用手工复制 Key。）
          </p>
          <div class="field">
            <label>网关名称 *</label>
            <input v-model="createForm.name" class="ctrl ctrl-full" placeholder="如：总部楼 A 区网关" />
          </div>
          <div class="field">
            <label>所属项目 *</label>
            <select v-model="createForm.project_id" class="ctrl ctrl-full">
              <option :value="null">请选择</option>
              <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
            </select>
          </div>
          <div v-if="createResult" class="result">
            <div class="success-msg">✅ 创建成功！请立即复制下面的 API Key：</div>
            <div class="key-box">
              <code>{{ createResult.api_key }}</code>
              <button class="ctrl ctrl-sm ctrl-ghost" @click="copyKey">
                <Copy :size="14" /> 复制
              </button>
            </div>
            <div class="muted" style="margin-top: 8px; font-size: 12px;">
              SA ID: {{ createResult.id }} | 名称: {{ createResult.name }}
            </div>
          </div>
        </div>
        <div class="dialog-footer">
          <button class="ctrl ctrl-ghost" @click="createDialogVisible = false">
            {{ createResult ? '关闭' : '取消' }}
          </button>
          <button v-if="!createResult" class="ctrl ctrl-primary" :disabled="!canCreate" @click="submitCreate">
            创建
          </button>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { api } from '../api'
import { Plus, Search, Eye, X, Copy } from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

const loading = ref(true)
const gateways = ref([])
const projects = ref([])
const search = ref('')
const filters = reactive({ status: '', project_id: '', enabled: '' })

const createDialogVisible = ref(false)
const createForm = reactive({ name: '', project_id: null })
const createResult = ref(null)

async function reload() {
  loading.value = true
  try {
    const [edges, projs] = await Promise.all([
      api.get('/api/edges'),
      api.get('/api/projects').catch(() => []),
    ])
    gateways.value = Array.isArray(edges) ? edges : (edges?.items || [])
    projects.value = Array.isArray(projs) ? projs : (projs?.items || [])
  } catch (e) {
    console.error('reload gateways failed', e)
    gateways.value = []
  } finally {
    loading.value = false
  }
}

function clearFilters() {
  search.value = ''
  filters.status = ''
  filters.project_id = ''
  filters.enabled = ''
}

function projectName(id) {
  const p = projects.value.find(x => x.id === id)
  return p ? p.name : null
}

function parseTimeUtc(s) {
  if (!s) return null
  const hasTz = /[zZ]|[+-]\d{2}:?\d{2}$/.test(s)
  return new Date(hasTz ? s : s + 'Z')
}

function fmtTime(s) {
  const d = parseTimeUtc(s)
  if (!d) return '—'
  return d.toLocaleString('zh-CN', { hour12: false })
}

function runtimeStatus(g) {
  const d = parseTimeUtc(g.last_used_at)
  if (!d) return 'unactivated'
  const ageMs = Date.now() - d.getTime()
  if (ageMs < 3 * 60 * 1000) return 'online'
  if (ageMs < 180 * 60 * 1000) return 'offline'
  return 'offline_long'
}

function statusLabel(s) {
  return {
    online: '在线',
    offline: '离线',
    offline_long: '长时间离线',
    unactivated: '未激活',
  }[s] || s
}

function statusClass(s) {
  return {
    online: 'ok',
    offline: 'warn',
    offline_long: 'err',
    unactivated: 'muted',
  }[s] || 'muted'
}

function driverStatus(g) {
  if (g.targets.length === 0) return 'none'
  const running = g.targets.filter(t => ['running', 'active'].includes(t.status)).length
  const stopped = g.targets.filter(t => ['stopped'].includes(t.status)).length
  const issue = g.targets.filter(t => ['failed', 'port_conflict', 'rolled_back'].includes(t.status)).length
  if (running === g.targets.length) return 'all_running'
  if (stopped === g.targets.length) return 'all_stopped'
  if (issue > 0) return 'partial_issue'
  return 'mixed'
}

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return gateways.value.filter(g => {
    if (q) {
      const hay = `${g.name} ${g.last_used_ip || ''}`.toLowerCase()
      if (!hay.includes(q)) return false
    }
    if (filters.status) {
      const s = runtimeStatus(g)
      if (filters.status === 'online' && s !== 'online') return false
      if (filters.status === 'offline' && !s.startsWith('offline')) return false
      if (filters.status === 'unactivated' && s !== 'unactivated') return false
    }
    if (filters.project_id && g.project_id !== filters.project_id) return false
    if (filters.enabled === 'enabled' && !g.enabled) return false
    if (filters.enabled === 'disabled' && g.enabled) return false
    return true
  })
})

function openCreateDialog() {
  createForm.name = ''
  createForm.project_id = null
  createResult.value = null
  createDialogVisible.value = true
}

const canCreate = computed(() => createForm.name.trim() && createForm.project_id)

async function submitCreate() {
  try {
    const result = await api.post('/api/admin/service-accounts', {
      name: createForm.name.trim(),
      role: 'edge_gateway',
      project_id: createForm.project_id,
    })
    createResult.value = result
    await reload()
  } catch (e) {
    alert('创建失败：' + (e.message || '未知错误'))
  }
}

function copyKey() {
  if (createResult.value?.api_key) {
    navigator.clipboard.writeText(createResult.value.api_key)
      .then(() => alert('已复制'))
      .catch(() => alert('复制失败，请手动选中文本'))
  }
}

onMounted(reload)
</script>

<style scoped>
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-top: 8px;
  flex-wrap: wrap;
}
.filters {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  flex-wrap: wrap;
}

.table-wrap {
  overflow: auto;
  background: var(--bg);
}
.t {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.t thead th {
  background: var(--surface);
  position: sticky;
  top: 0;
  padding: 10px 12px;
  text-align: left;
  font-weight: 600;
  border-bottom: 1px solid var(--border);
  color: var(--text-2);
  white-space: nowrap;
}
.t tbody td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border);
  vertical-align: middle;
}
.t tbody tr:hover {
  background: var(--surface);
}
.muted { color: var(--text-3); }
.center { text-align: center; }
.mono { font-family: monospace; }
.col-idx { width: 48px; color: var(--text-3); }
.col-num { text-align: center; }
.col-name { font-weight: 500; }

/* 可点击链接 - 统一蓝色系(与行业习惯一致) */
.name-link {
  color: #2563eb;
  text-decoration: none;
  font-weight: 500;
}
.name-link:hover {
  color: #1d4ed8;
  text-decoration: underline;
}

/* 状态点/徽章 */
.status-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 6px;
  vertical-align: middle;
}
.status-dot.ok { background: #22c55e; }
.status-dot.warn { background: #f59e0b; }
.status-dot.err { background: #ef4444; }
.status-dot.muted { background: var(--text-3); }

.badge {
  display: inline-block;
  padding: 2px 8px;
  font-size: 12px;
  border-radius: 4px;
  font-weight: 500;
  margin-left: 6px;
}
.badge-ok { background: rgba(34, 197, 94, 0.15); color: #16a34a; }
.badge-warn { background: rgba(245, 158, 11, 0.15); color: #d97706; }
.badge-err { background: rgba(239, 68, 68, 0.15); color: #dc2626; }
.badge-muted { background: var(--surface); color: var(--text-3); }

.ctrl-sm {
  font-size: 12px;
  padding: 4px 8px;
  height: auto;
}

.ctrl-wrap {
  position: relative;
  display: inline-block;
}
.ctrl-icon {
  position: absolute;
  left: 10px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--text-3);
  pointer-events: none;
}
.ctrl-with-icon {
  padding-left: 30px;
}

/* 对话框 */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.4);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--bg);
  border-radius: 8px;
  width: 520px;
  max-width: 90vw;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.dialog-header {
  padding: 16px 20px;
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.dialog-header h3 {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
}
.dialog-close {
  background: transparent;
  border: none;
  cursor: pointer;
  color: var(--text-3);
  padding: 4px;
  border-radius: 4px;
}
.dialog-close:hover {
  background: var(--surface);
  color: var(--text);
}
.dialog-body {
  padding: 20px;
  overflow: auto;
}
.dialog-footer {
  padding: 12px 20px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
.tip {
  background: var(--surface);
  padding: 10px 12px;
  border-radius: 6px;
  font-size: 13px;
  color: var(--text-2);
  margin: 0 0 16px 0;
  line-height: 1.6;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 16px;
}
.field label {
  font-size: 13px;
  color: var(--text-2);
  font-weight: 500;
}
.ctrl-full {
  width: 100%;
}
.result {
  margin-top: 8px;
  padding: 12px;
  background: rgba(34, 197, 94, 0.08);
  border: 1px solid rgba(34, 197, 94, 0.3);
  border-radius: 6px;
}
.success-msg {
  color: #16a34a;
  font-weight: 500;
  font-size: 13px;
  margin-bottom: 8px;
}
.key-box {
  display: flex;
  align-items: center;
  gap: 8px;
  background: var(--bg);
  padding: 8px 10px;
  border-radius: 4px;
  border: 1px solid var(--border);
}
.key-box code {
  flex: 1;
  font-family: monospace;
  font-size: 12px;
  word-break: break-all;
}
</style>
