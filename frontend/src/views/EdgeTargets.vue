<template>
  <div class="edge-targets-page">
    <div class="page-header">
      <h1 class="page-title">边缘网关 / 驱动指派</h1>
      <button class="btn-secondary" @click="loadAll">
        <RefreshCw :size="16" />
        刷新
      </button>
    </div>

    <p class="hint">每个边缘网关明确指派各驱动的版本。边缘只装并保持指派的版本,不自动升级。</p>

    <div v-if="edges.length === 0" class="empty-state">
      <Server :size="48" style="opacity:0.4;margin-bottom:16px" />
      <p>暂无边缘网关。需先在「账户管理」创建 edge_gateway 服务账号。</p>
    </div>

    <div v-for="e in edges" :key="e.id" class="edge-card">
      <div class="edge-header">
        <div>
          <span class="edge-name">{{ e.name }}</span>
          <span class="edge-id num">#{{ e.id }}</span>
          <span :class="['status-dot', e.enabled ? 'on' : 'off']"></span>
        </div>
        <div class="edge-meta">
          <span v-if="e.project_id">项目 #<span class="num">{{ e.project_id }}</span></span>
          <span class="meta-text">最近活跃: {{ formatTime(e.last_used_at) }}</span>
          <span v-if="e.last_used_ip" class="meta-text num">{{ e.last_used_ip }}</span>
        </div>
      </div>

      <div class="targets-block">
        <div class="targets-toolbar">
          <span class="block-title">已指派驱动</span>
          <button class="btn-mini" @click="openAssign(e, null)">
            <Plus :size="14" />
            新增指派
          </button>
        </div>

        <div v-if="!e.targets || e.targets.length === 0" class="targets-empty">未指派任何驱动</div>
        <div v-else class="target-table">
          <div class="t-head">
            <span>驱动名</span>
            <span>desired</span>
            <span>applied</span>
            <span>实际端口</span>
            <span>状态</span>
            <span>分配时间</span>
            <span style="text-align:right">操作</span>
          </div>
          <template v-for="t in e.targets" :key="t.driver_name">
            <div class="t-row">
              <div class="t-cell"><strong>{{ t.driver_name }}</strong></div>
              <div class="t-cell num">v{{ t.desired_version }}</div>
              <div class="t-cell num">
                <span v-if="t.applied_version">v{{ t.applied_version }}</span>
                <span v-else style="color:var(--text-3)">未装</span>
              </div>
              <div class="t-cell num">
                <span v-if="t.applied_spring_port">{{ t.applied_spring_port }}</span>
                <span v-else style="color:var(--text-3)">—</span>
              </div>
              <div class="t-cell">
                <span :class="['st-badge', `st-${t.status}`]">{{ statusLabel(t.status) }}</span>
                <span v-if="t.port_conflict_with" class="err-text"
                      :title="`端口被占用:${t.port_conflict_with}`">⚠ 端口冲突</span>
                <span v-else-if="t.last_error" class="err-text" :title="t.last_error">⚠ 错误</span>
              </div>
              <div class="t-cell num" style="color:var(--text-3)">{{ formatTime(t.assigned_at) }}</div>
              <div class="t-cell t-actions">
                <button class="action-link" :disabled="busy(e.id, t.driver_name)"
                        @click="doCmd(e, t, 'start')">启用</button>
                <button class="action-link" :disabled="busy(e.id, t.driver_name)"
                        @click="doCmd(e, t, 'stop')">停用</button>
                <button class="action-link" :disabled="busy(e.id, t.driver_name)"
                        @click="doCmd(e, t, 'restart')">重启</button>
                <button class="action-link"
                        @click="toggleLog(e.id, t.driver_name)">
                  {{ isLogOpen(e.id, t.driver_name) ? '收起' : '日志' }}
                </button>
                <button v-if="t.status === 'failed' || t.status === 'rolled_back'"
                        class="action-link" @click="doRetry(e, t)">重试</button>
                <button class="action-link" @click="openAssign(e, t)">改派</button>
                <button class="action-link danger" @click="confirmUnassign(e, t)">取消</button>
              </div>
            </div>
            <div v-if="isLogOpen(e.id, t.driver_name)" class="log-panel-row">
              <CommLogPanel :edge-sa-id="e.id" :driver-name="t.driver_name" />
            </div>
          </template>
        </div>
      </div>
    </div>

    <!-- Assign Dialog -->
    <div class="dialog-mask" v-if="assignVisible" @click.self="assignVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ assigning.target ? '改派版本' : '新增驱动指派' }}</h3>
          <button class="btn-icon" @click="assignVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="doAssign" class="dialog-body">
          <div class="form-row">
            <label>边缘</label>
            <div class="readonly">{{ assigning.edge?.name }} <span class="num">#{{ assigning.edge?.id }}</span></div>
          </div>
          <div class="form-row">
            <label>驱动 <span class="required">*</span></label>
            <NfSelect v-model="assigning.driverName"
                      :options="driverNameOptions"
                      :disabled="!!assigning.target"
                      placeholder="选择驱动" />
          </div>
          <div class="form-row">
            <label>目标版本 <span class="required">*</span></label>
            <NfSelect v-model="assigning.driverId"
                      :options="versionOptions"
                      placeholder="选择版本" />
            <p class="hint-sm" v-if="versionOptions.length === 0 && assigning.driverName">该驱动暂无版本</p>
          </div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="assignVisible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="assigning.saving">
              {{ assigning.saving ? '提交中…' : '确认指派' }}
            </button>
          </div>
          <div class="form-error" v-if="assigning.error">{{ assigning.error }}</div>
        </form>
      </div>
    </div>

    <NfConfirm
      v-model:visible="unassignVisible"
      title="取消指派"
      :message="`从「${unassigning?.edgeName}」上取消「${unassigning?.driverName}」？边缘下次同步会跳过该驱动。`"
      confirm-text="取消指派"
      @confirm="doUnassign"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { Plus, Server, X, RefreshCw } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import CommLogPanel from '../components/CommLogPanel.vue'

const edges = ref([])
const drivers = ref([])

async function loadAll() {
  const [e, d] = await Promise.all([
    api.get('/api/edges'),
    api.get('/api/drivers'),
  ])
  edges.value = e
  drivers.value = d
}

const assignVisible = ref(false)
const assigning = ref({ edge: null, target: null, driverName: '', driverId: null, saving: false, error: '' })

const driverNameOptions = computed(() => {
  const set = new Set(drivers.value.map(d => d.name))
  return [...set].map(n => ({ value: n, label: n }))
})

const versionOptions = computed(() => {
  if (!assigning.value.driverName) return []
  return drivers.value
    .filter(d => d.name === assigning.value.driverName)
    .sort((a, b) => (b.uploaded_at || '').localeCompare(a.uploaded_at || ''))
    .map(d => ({ value: d.id, label: `v${d.version}  ·  ${(d.sha256 || '').slice(0, 8)}…` }))
})

function openAssign(edge, target) {
  assigning.value = {
    edge,
    target,
    driverName: target ? target.driver_name : '',
    driverId: target ? target.desired_driver_id : null,
    saving: false,
    error: '',
  }
  assignVisible.value = true
}

async function doAssign() {
  assigning.value.error = ''
  if (!assigning.value.driverName) { assigning.value.error = '请选择驱动'; return }
  if (!assigning.value.driverId) { assigning.value.error = '请选择版本'; return }

  assigning.value.saving = true
  try {
    await api.put(
      `/api/edges/${assigning.value.edge.id}/targets/${encodeURIComponent(assigning.value.driverName)}`,
      { desired_driver_id: assigning.value.driverId },
    )
    assignVisible.value = false
    await loadAll()
  } catch (e) {
    assigning.value.error = e.message || '操作失败'
  } finally {
    assigning.value.saving = false
  }
}

const unassignVisible = ref(false)
const unassigning = ref(null)

function confirmUnassign(edge, target) {
  unassigning.value = { edgeId: edge.id, edgeName: edge.name, driverName: target.driver_name }
  unassignVisible.value = true
}

async function doUnassign() {
  if (!unassigning.value) return
  try {
    await api.delete(
      `/api/edges/${unassigning.value.edgeId}/targets/${encodeURIComponent(unassigning.value.driverName)}`,
    )
    await loadAll()
  } catch (e) {
    alert(e.message || '操作失败')
  }
  unassigning.value = null
}

function statusLabel(s) {
  return {
    pending: '待装', active: '已装', running: '运行中',
    starting: '启动中', stopped: '已停止',
    port_conflict: '端口冲突', failed: '失败', rolled_back: '已回滚',
  }[s] || s || '—'
}

async function doRetry(edge, target) {
  try {
    await api.post(
      `/api/edges/${edge.id}/targets/${encodeURIComponent(target.driver_name)}/retry`,
      {},
    )
    await loadAll()
  } catch (e) {
    alert(e.message || '重试失败')
  }
}

// 启用/停用/重启 — 走云端代理到边缘
const busyKeys = ref(new Set())
function busy(edgeId, driverName) { return busyKeys.value.has(_key(edgeId, driverName)) }
async function doCmd(edge, target, action) {
  const k = _key(edge.id, target.driver_name)
  if (busyKeys.value.has(k)) return
  const label = { start: '启用', stop: '停用', restart: '重启' }[action]
  busyKeys.value = new Set([...busyKeys.value, k])
  try {
    await api.post(
      `/api/edges/${edge.id}/targets/${encodeURIComponent(target.driver_name)}/${action}`,
      {},
    )
    await loadAll()
  } catch (e) {
    alert(`${label}失败: ${e.message || '未知错误'}`)
  } finally {
    const s = new Set(busyKeys.value); s.delete(k); busyKeys.value = s
  }
}

function formatTime(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('zh-CN', { hour12: false })
}

// Comm-log inline panel open/close
const openLogs = ref(new Set())   // keys: `${edgeId}::${driverName}`
function _key(edgeId, driverName) { return `${edgeId}::${driverName}` }
function toggleLog(edgeId, driverName) {
  const k = _key(edgeId, driverName)
  const s = new Set(openLogs.value)
  s.has(k) ? s.delete(k) : s.add(k)
  openLogs.value = s
}
function isLogOpen(edgeId, driverName) {
  return openLogs.value.has(_key(edgeId, driverName))
}

onMounted(loadAll)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px; }
.page-title { font-size: 28px; font-weight: 700; }
.hint { font-size: 13px; color: var(--text-3); margin-bottom: 20px; }

.btn-secondary {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 16px; border: 1px solid var(--border); border-radius: var(--radius-btn);
  background: var(--white); color: var(--text); font-size: 14px; cursor: pointer;
  font-family: var(--font-cn);
}
.btn-secondary:hover { background: var(--surface); }
.btn-primary {
  padding: 10px 20px; border: none; border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg);
  font-size: 14px; font-weight: 600; cursor: pointer; font-family: var(--font-cn);
}
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); }
.btn-mini {
  display: flex; align-items: center; gap: 4px;
  padding: 4px 12px; border: 1px solid var(--border);
  border-radius: var(--radius-btn); background: var(--white);
  font-size: 12px; cursor: pointer; font-family: var(--font-cn);
}
.btn-mini:hover { background: var(--surface); }

.empty-state { padding: 80px 20px; text-align: center; color: var(--text-3); }

.edge-card {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-lg); margin-bottom: 16px; overflow: hidden;
}
.edge-header {
  padding: 14px 20px; display: flex; justify-content: space-between; align-items: center;
  background: var(--surface); border-bottom: 1px solid var(--border-light);
}
.edge-name { font-size: 16px; font-weight: 600; margin-right: 8px; }
.edge-id { font-size: 13px; color: var(--text-3); margin-right: 8px; }
.status-dot {
  display: inline-block; width: 8px; height: 8px; border-radius: 50%; vertical-align: middle;
}
.status-dot.on { background: #22c55e; }
.status-dot.off { background: var(--text-3); }
.edge-meta { font-size: 13px; color: var(--text-3); display: flex; gap: 14px; align-items: center; }
.meta-text { color: var(--text-3); }

.targets-block { padding: 16px 20px; }
.targets-toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.block-title { font-size: 14px; font-weight: 600; color: var(--text-2); }
.targets-empty { padding: 24px; text-align: center; color: var(--text-3); font-size: 13px; background: var(--surface); border-radius: var(--radius-md); }

.target-table { border: 1px solid var(--border-light); border-radius: var(--radius-md); overflow: hidden; }
.t-head, .t-row {
  display: grid; grid-template-columns: 1.4fr 0.8fr 0.8fr 0.7fr 1fr 1.1fr 380px;
  align-items: center; padding: 10px 14px; gap: 12px;
}
.action-link[disabled] { opacity: 0.4; cursor: not-allowed; }
.action-link[disabled]:hover { background: none; }
.log-panel-row {
  border-top: 1px solid var(--border-light);
  background: var(--surface);
  padding: 2px 14px;
}
.t-head { background: var(--surface); font-size: 12px; font-weight: 600; color: var(--text-3); letter-spacing: 0.3px; }
.t-row { border-top: 1px solid var(--border-light); font-size: 14px; }
.t-cell { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.num { font-family: var(--font-num); }

.st-badge { display: inline-block; padding: 2px 10px; border-radius: 20px; font-size: 12px; font-weight: 500; }
.st-pending { background: var(--surface); color: var(--text-2); }
.st-active, .st-running { background: #dcfce7; color: #16a34a; }
.st-starting { background: #dbeafe; color: #1d4ed8; }
.st-stopped { background: var(--surface); color: var(--text-2); }
.st-port_conflict { background: #ffedd5; color: #c2410c; }
.st-failed { background: var(--danger-bg); color: var(--danger); }
.st-rolled_back { background: #fef3c7; color: #b45309; }
.err-text { margin-left: 6px; font-size: 12px; color: var(--danger); cursor: help; }

.t-actions { display: flex; align-items: center; gap: 4px; justify-content: flex-end; }
.action-link {
  font-size: 13px; font-weight: 500; color: var(--accent);
  cursor: pointer; padding: 4px 10px; border-radius: 6px;
  background: none; border: none; font-family: var(--font-cn);
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog { background: var(--white); border-radius: var(--radius-lg); box-shadow: var(--shadow-dropdown); width: 480px; }
.dialog-header { display: flex; justify-content: space-between; align-items: center; padding: 20px 24px; border-bottom: 1px solid var(--border-light); }
.dialog-header h3 { font-size: 18px; font-weight: 600; }
.dialog-body { padding: 24px; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 24px; }
.form-row { margin-bottom: 20px; }
.form-row label { display: block; font-size: 14px; font-weight: 500; color: var(--text-2); margin-bottom: 8px; }
.required { color: var(--danger); }
.readonly { padding: 10px 14px; background: var(--surface); border-radius: var(--radius-md); font-size: 14px; color: var(--text-2); }
.form-error { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 14px; border-radius: var(--radius-sm); }
.hint-sm { font-size: 12px; color: var(--text-3); margin-top: 4px; }
</style>
