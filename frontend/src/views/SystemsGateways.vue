<!--
  SystemsGateways.vue — 系统与网关管理
  左侧: 业务系统列表 (CRUD)
  右侧: 选中系统的网关列表 (复用 Gateway 已有的新增/详情/删除能力)
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '系统与网关' }]" />
      <div class="toolbar">
        <p class="tip">
          一个<strong>业务系统</strong>代表一套对讲机系统(含信道机/光纤直放站等),
          可挂多个<strong>网关</strong>做冗余。先在左侧建系统,再在右侧增加网关。
        </p>
      </div>
    </template>

    <div class="layout">
      <!-- 左: 系统列表 -->
      <aside class="sys-list">
        <div class="sys-list-head">
          <strong>业务系统</strong>
          <button class="ctrl ctrl-sm ctrl-primary" @click="openCreateSystem"
                  v-if="auth.hasPermission('system:create')">
            <Plus :size="14" /> 新建
          </button>
        </div>
        <div class="sys-list-body">
          <div v-if="loadingSystems" class="muted center" style="padding:30px">加载中…</div>
          <div v-else-if="!systems.length" class="muted center" style="padding:30px">
            暂无业务系统,点右上"新建"开始
          </div>
          <div v-for="s in systems" :key="s.id"
               class="sys-item" :class="{ active: selected?.id === s.id }"
               @click="selectSystem(s)">
            <div class="sys-item-main">
              <Network :size="14" />
              <strong>{{ s.name }}</strong>
              <code v-if="s.code" class="mono dim">{{ s.code }}</code>
            </div>
            <div class="sys-item-meta muted sm">
              <span>{{ s.gateway_count }} 网关</span>
              <span v-if="s.is_fire_system" class="pill warn">消防</span>
              <span v-if="s.status !== 1" class="pill muted">停用</span>
            </div>
          </div>
        </div>
      </aside>

      <!-- 右: 选中系统的网关列表 -->
      <main class="gw-pane" v-if="selected">
        <div class="gw-pane-head">
          <div class="gw-pane-title">
            <Network :size="16" />
            <strong>{{ selected.name }}</strong>
            <code v-if="selected.code" class="mono dim">{{ selected.code }}</code>
            <span v-if="selected.is_fire_system" class="pill warn">消防系统</span>
          </div>
          <div class="gw-pane-actions">
            <button class="ctrl ctrl-sm ctrl-ghost" @click="openEditSystem"
                    v-if="auth.hasPermission('system:edit')">
              <Edit :size="13" /> 编辑
            </button>
            <button class="ctrl ctrl-sm ctrl-danger" @click="doDeleteSystem"
                    v-if="auth.hasPermission('system:delete')">
              <Trash2 :size="13" /> 删除
            </button>
          </div>
        </div>

        <div class="gw-sys-info">
          <div class="kv"><span class="k">频谱类型</span>
            <span class="v">{{ SPECTRUM_LABELS[selected.spectrum_type] || '—' }}</span></div>
          <div class="kv"><span class="k">频谱</span>
            <span class="v mono">{{ selected.spectrum || '—' }}</span></div>
          <div class="kv"><span class="k">状态</span>
            <span class="v">{{ selected.status === 1 ? '启用' : '停用' }}</span></div>
          <div class="kv"><span class="k">标签</span>
            <span class="v muted">{{ selected.tag || '—' }}</span></div>
        </div>

        <!-- G-028: 告警规则模板绑定卡片已移除 (改为在 /alarm-rule-templates 反向绑定) -->

        <div class="gw-tbl-head">
          <strong>网关 ({{ gateways.length }})</strong>
          <div style="display:flex; gap:8px">
            <button class="ctrl ctrl-ghost" @click="reloadGateways" :disabled="loadingGateways">
              <RefreshCw :size="13" :class="{ spinning: loadingGateways }" /> 刷新
            </button>
            <button class="ctrl ctrl-primary" @click="openAddGateway"
                    v-if="auth.hasPermission('gateway:pair')">
              <Plus :size="13" /> 新增网关
            </button>
          </div>
        </div>
        <div class="gw-tbl-wrap">
          <table class="gw-tbl">
            <thead>
              <tr>
                <th>#</th>
                <th>网关名</th>
                <th>IP</th>
                <th>状态 <GatewayStatusHelp :thresholds="thresholds" /></th>
                <th>最近心跳</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="loadingGateways && !gateways.length"><td colspan="6" class="muted center" style="padding:20px">加载中…</td></tr>
              <tr v-else-if="!gateways.length"><td colspan="6" class="muted center" style="padding:20px">
                该系统下尚无网关
              </td></tr>
              <tr v-for="(g, i) in gateways" :key="g.id">
                <td class="mono">{{ i + 1 }}</td>
                <td>
                  <router-link :to="`/gateways/${g.id}`" class="gw-link">{{ g.name }}</router-link>
                  <span v-if="!g.enabled" class="pill muted">已禁用</span>
                </td>
                <td class="mono">{{ g.last_used_ip || '—' }}</td>
                <td>
                  <span class="status-dot" :class="gwStatusClass(g)"></span>
                  {{ gwStatusLabel(g) }}
                </td>
                <td class="mono muted">{{ fmtTime(g.last_used_at) }}</td>
                <td>
                  <router-link :to="`/gateways/${g.id}`" class="action-link">详情</router-link>
                  <a v-if="auth.hasPermission('gateway:edit')" class="action-link"
                     @click="openMoveGateway(g)">移动到其他系统</a>
                  <a v-if="auth.hasPermission('gateway:edit')" class="action-link danger"
                     @click="doDeleteGateway(g)">删除</a>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </main>

      <main class="gw-pane empty" v-else>
        <p class="muted">← 左侧选择一个系统查看网关</p>
      </main>
    </div>

    <!-- 系统创建/编辑弹窗 -->
    <div v-if="sysDialog.visible" class="dialog-mask" @click.self="sysDialog.visible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ sysDialog.mode === 'create' ? '新建业务系统' : '编辑业务系统' }}</h3>
          <button class="btn-icon" @click="sysDialog.visible = false"><X :size="18" /></button>
        </div>
        <div class="dialog-body">
          <div class="form-row">
            <label>系统名称 <span class="required">*</span></label>
            <input v-model="sysDialog.name" class="ctrl" placeholder="如 主楼对讲系统" />
          </div>
          <div class="form-row">
            <label>系统编码</label>
            <input v-model="sysDialog.code" class="ctrl" placeholder="如 main_system" />
            <p class="hint-sm">项目内唯一,便于程序引用。可选。</p>
          </div>
          <div class="form-row">
            <label>频谱类型</label>
            <select v-model.number="sysDialog.spectrum_type" class="ctrl">
              <option :value="0">—</option>
              <option :value="1">88M</option>
              <option :value="2">150M</option>
              <option :value="3">350M</option>
              <option :value="4">400M</option>
              <option :value="5">800M</option>
            </select>
          </div>
          <div class="form-row">
            <label>具体频谱</label>
            <input v-model="sysDialog.spectrum" class="ctrl" placeholder="如 453.725MHz" />
          </div>
          <div class="form-row">
            <label>
              <input type="checkbox" v-model="sysDialog.is_fire_system" /> 消防系统
            </label>
          </div>
          <div class="form-row">
            <label>标签</label>
            <input v-model="sysDialog.tag" class="ctrl" placeholder="可选" />
          </div>
          <div class="form-row">
            <label>排序 (小的靠前)</label>
            <input v-model.number="sysDialog.sort_order" type="number" class="ctrl" style="width:120px" />
          </div>
          <div v-if="sysDialog.error" class="form-error">{{ sysDialog.error }}</div>
        </div>
        <div class="dialog-footer">
          <button class="ctrl ctrl-ghost" @click="sysDialog.visible = false" :disabled="sysDialog.saving">取消</button>
          <button class="ctrl ctrl-primary" @click="submitSystem"
                  :disabled="sysDialog.saving || !sysDialog.name">
            {{ sysDialog.saving ? '保存中…' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 网关移动到其他系统弹窗 -->
    <div v-if="moveDialog.visible" class="dialog-mask" @click.self="moveDialog.visible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>移动网关到其他系统</h3>
          <button class="btn-icon" @click="moveDialog.visible = false"><X :size="18" /></button>
        </div>
        <div class="dialog-body">
          <p class="muted sm">网关: <strong>{{ moveDialog.gateway?.name }}</strong></p>
          <div class="form-row">
            <label>目标系统</label>
            <select v-model="moveDialog.targetSystemId" class="ctrl">
              <option :value="null">-- 不归属任何系统 --</option>
              <option v-for="s in systems" :key="s.id" :value="s.id"
                      :disabled="s.id === selected?.id">
                {{ s.name }} <span v-if="s.code">({{ s.code }})</span>
              </option>
            </select>
          </div>
        </div>
        <div class="dialog-footer">
          <button class="ctrl ctrl-ghost" @click="moveDialog.visible = false">取消</button>
          <button class="ctrl ctrl-primary" @click="submitMove"
                  :disabled="moveDialog.saving || moveDialog.targetSystemId === selected?.id">
            确定移动
          </button>
        </div>
      </div>
    </div>

    <!-- 网关配对码抽屉 -->
    <GatewayPairingDrawer
      v-if="pairingDrawerVisible"
      v-model:visible="pairingDrawerVisible"
      :projects="[]"
      :preset-system-id="selected?.id"
      @created="reloadGateways"
    />

  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import {
  Plus, Edit, Trash2, X, Network, RefreshCw,
} from 'lucide-vue-next'
import { gatewayRuntimeStatus, gatewayStatusLabel, gatewayStatusClass } from '../utils/gatewayStatus'
import GatewayStatusHelp from '../components/GatewayStatusHelp.vue'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import GatewayPairingDrawer from '../components/GatewayPairingDrawer.vue'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'

const auth = useAuthStore()

const SPECTRUM_LABELS = {
  0: '—', 1: '88M', 2: '150M', 3: '350M', 4: '400M', 5: '800M',
}

const systems = ref([])
const gateways = ref([])
const loadingSystems = ref(false)
const loadingGateways = ref(false)
const selected = ref(null)

const pairingDrawerVisible = ref(false)

async function loadSystems() {
  loadingSystems.value = true
  try {
    const data = await api.get('/api/systems')
    systems.value = data.items || []
    // 保持选中 (若存在) 或默认选第一个
    if (selected.value) {
      const fresh = systems.value.find(s => s.id === selected.value.id)
      if (fresh) selected.value = fresh
      else selected.value = systems.value[0] || null
    } else {
      selected.value = systems.value[0] || null
    }
    if (selected.value) await reloadGateways()
  } finally { loadingSystems.value = false }
}
async function selectSystem(s) {
  selected.value = s
  await reloadGateways()
}

// G-028: 告警规则模板绑定脚本已移除 (改在 /alarm-rule-templates 反向绑定)

async function reloadGateways(silent = false) {
  if (!selected.value) return
  if (!silent) loadingGateways.value = true
  try {
    const data = await api.get(`/api/systems/${selected.value.id}/gateways`)
    gateways.value = data.items || []
  } finally { if (!silent) loadingGateways.value = false }
}

// 系统 CRUD
const sysDialog = reactive({
  visible: false, mode: 'create',
  id: null, name: '', code: '', is_fire_system: false,
  spectrum_type: 0, spectrum: '', sort_order: 50, tag: '',
  saving: false, error: '',
})
function openCreateSystem() {
  Object.assign(sysDialog, {
    visible: true, mode: 'create', id: null,
    name: '', code: '', is_fire_system: false,
    spectrum_type: 0, spectrum: '', sort_order: 50, tag: '',
    saving: false, error: '',
  })
}
function openEditSystem() {
  if (!selected.value) return
  Object.assign(sysDialog, {
    visible: true, mode: 'edit',
    id: selected.value.id,
    name: selected.value.name,
    code: selected.value.code || '',
    is_fire_system: !!selected.value.is_fire_system,
    spectrum_type: selected.value.spectrum_type || 0,
    spectrum: selected.value.spectrum || '',
    sort_order: selected.value.sort_order || 50,
    tag: selected.value.tag || '',
    saving: false, error: '',
  })
}
async function submitSystem() {
  sysDialog.saving = true
  sysDialog.error = ''
  try {
    const body = {
      name: sysDialog.name.trim(),
      code: sysDialog.code.trim() || null,
      is_fire_system: sysDialog.is_fire_system,
      spectrum_type: sysDialog.spectrum_type,
      spectrum: sysDialog.spectrum.trim(),
      sort_order: Number(sysDialog.sort_order) || 50,
      tag: sysDialog.tag.trim(),
    }
    if (sysDialog.mode === 'create') {
      const r = await api.post('/api/systems', body)
      sysDialog.visible = false
      await loadSystems()
      selected.value = systems.value.find(s => s.id === r.id) || selected.value
      await reloadGateways()
    } else {
      await api.patch(`/api/systems/${sysDialog.id}`, body)
      sysDialog.visible = false
      await loadSystems()
    }
  } catch (e) {
    sysDialog.error = e.message || '保存失败'
  } finally { sysDialog.saving = false }
}
async function doDeleteSystem() {
  if (!selected.value) return
  if (!confirm(`确定删除系统 "${selected.value.name}"?\n仅在该系统下无网关时可删除。`)) return
  try {
    await api.delete(`/api/systems/${selected.value.id}`)
    selected.value = null
    await loadSystems()
  } catch (e) {
    alert('删除失败: ' + (e.message || '未知错误'))
  }
}

async function doDeleteGateway(g) {
  if (!confirm(
    `确定删除网关 "${g.name}"?\n该操作将:\n  ① 软删除网关(列表中消失)\n  ② 撤销其所有驱动指派\n  ③ 作废其未兑换的配对码`
  )) return
  try {
    await api.delete(`/api/admin/service-accounts/${g.id}`)
    await reloadGateways()
  } catch (e) {
    alert('删除失败: ' + (e.message || '未知错误'))
  }
}

// 网关移动
const moveDialog = reactive({
  visible: false, gateway: null, targetSystemId: null, saving: false,
})
function openMoveGateway(g) {
  Object.assign(moveDialog, {
    visible: true, gateway: g, targetSystemId: g.system_id || null, saving: false,
  })
}
async function submitMove() {
  moveDialog.saving = true
  try {
    await api.patch(
      `/api/admin/service-accounts/${moveDialog.gateway.id}/system`,
      { system_id: moveDialog.targetSystemId },
    )
    moveDialog.visible = false
    await loadSystems()
  } catch (e) {
    alert('移动失败: ' + (e.message || '未知错误'))
  } finally { moveDialog.saving = false }
}

function openAddGateway() {
  pairingDrawerVisible.value = true
}

// 网关状态展示 helper — 统一走公共函数, 与详情页一致
function parseTimeUtc(s) {
  if (!s) return null
  const hasTz = /[zZ]|[+-]\d{2}:?\d{2}$/.test(s)
  return new Date(hasTz ? s : s + 'Z')
}
function fmtTime(iso) {
  const d = parseTimeUtc(iso)
  return d ? d.toLocaleString('zh-CN', { hour12: false }) : '—'
}
const thresholds = reactive({
  heartbeat_period_sec: 3,
  unstable_threshold_sec: 9,
  offline_threshold_sec: 30,
  long_offline_threshold_sec: 180,
})
async function loadThresholds() {
  try {
    const cfg = await api.get('/api/admin/gateway-status-config')
    thresholds.heartbeat_period_sec = cfg.heartbeat_period_sec
    thresholds.unstable_threshold_sec = cfg.unstable_threshold_sec
    thresholds.offline_threshold_sec = cfg.offline_threshold_sec
    thresholds.long_offline_threshold_sec = cfg.long_offline_threshold_sec
  } catch (e) { /* 用默认 */ }
}
const clockNow = ref(Date.now())
function gwStatusClass(g) {
  return gatewayStatusClass(gatewayRuntimeStatus(g.last_used_at, thresholds, {}, clockNow.value))
}
function gwStatusLabel(g) {
  return gatewayStatusLabel(gatewayRuntimeStatus(g.last_used_at, thresholds, {}, clockNow.value))
}

let pollTimer = null
let clockTimer = null
onMounted(async () => {
  loadThresholds()
  await loadSystems()
  pollTimer = setInterval(() => reloadGateways(true), 5000)
  clockTimer = setInterval(() => { clockNow.value = Date.now() }, 1000)
})
onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
  if (clockTimer) clearInterval(clockTimer)
})
</script>

<style scoped>
.toolbar { padding: 0 0 8px; }
.tip { font-size: 12px; color: var(--text-3); margin: 4px 0 0; line-height: 1.5; }

.alarm-tpl-card {
  margin: 16px 0; padding: 12px 14px;
  background: var(--surface); border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
}
.alarm-tpl-head {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 8px; gap: 8px;
}
.alarm-tpl-actions { display: flex; gap: 6px; flex-wrap: wrap; }
.alarm-tpl-empty { font-size: 12px; padding: 4px 0; }
.alarm-tpl-body { display: flex; flex-direction: column; gap: 6px; }
.tpl-info { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.tpl-name-link { font-size: 13px; font-weight: 500; color: var(--accent); text-decoration: none; }
.tpl-name-link:hover { text-decoration: underline; }
.tpl-desc { font-size: 12px; line-height: 1.5; }
.pill-tag { display: inline-block; padding: 1px 7px; font-size: 10px; border-radius: 9px; font-weight: 500; }
.pill-tag.gray { background: var(--border-light); color: var(--text-3); }
.pill-tag.green { background: var(--success-bg); color: var(--success); }
.pill-tag.accent { background: var(--accent-bg); color: var(--accent); }
.ctrl-sm { padding: 4px 10px !important; font-size: 12px !important; }

.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog { background: var(--white); border-radius: var(--radius-lg); box-shadow: var(--shadow-dropdown); width: 500px; max-width: 92vw; }
.dialog-header { display: flex; justify-content: space-between; align-items: center; padding: 14px 18px; border-bottom: 1px solid var(--border-light); }
.dialog-header h3 { font-size: 16px; font-weight: 600; }
.dialog-body { padding: 18px; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 10px; margin-top: 16px; }
.form-row { margin-bottom: 14px; }
.form-row label { display: block; font-size: 12px; font-weight: 500; color: var(--text-2); margin-bottom: 5px; }
.form-input { width: 100%; height: 36px; padding: 0 12px; border: 1px solid var(--border); border-radius: var(--radius-md); background: var(--white); font-size: 13px; outline: none; }
.form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-hint { font-size: 11px; color: var(--text-3); margin-top: 4px; line-height: 1.5; }
.form-error { padding: 9px 12px; background: var(--danger-bg); color: var(--danger); font-size: 12px; border-radius: var(--radius-sm); margin-top: 8px; }
.sub { font-size: 13px; color: var(--text-2); margin-bottom: 14px; line-height: 1.6; }

.layout { display: flex; gap: 16px; height: 100%; }

.sys-list {
  width: 300px; flex-shrink: 0;
  background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius-md);
  display: flex; flex-direction: column; overflow: hidden;
}
.sys-list-head {
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 14px; border-bottom: 1px solid var(--border-light);
}
.sys-list-body { flex: 1; overflow-y: auto; }
.sys-item {
  padding: 10px 14px; cursor: pointer;
  border-bottom: 1px solid var(--border-light);
}
.sys-item:hover { background: var(--surface-hover); }
.sys-item.active { background: var(--accent-bg); }
.sys-item-main { display: flex; align-items: center; gap: 6px; font-size: 13px; }
.sys-item-main strong { color: var(--text); }
.sys-item-meta { margin-top: 4px; display: flex; gap: 8px; align-items: center; }

.gw-pane {
  flex: 1; background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md); padding: 18px 20px;
  display: flex; flex-direction: column; overflow-y: auto;
}
.gw-pane.empty { align-items: center; justify-content: center; }
.gw-pane-head {
  display: flex; justify-content: space-between; align-items: center;
  padding-bottom: 12px; border-bottom: 1px solid var(--border-light); margin-bottom: 12px;
}
.gw-pane-title { display: flex; align-items: center; gap: 8px; font-size: 15px; }
.gw-pane-actions { display: flex; gap: 8px; }

.gw-sys-info {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 10px 16px; padding: 10px 12px; background: var(--surface);
  border-radius: var(--radius-sm); margin-bottom: 16px;
}
.kv { display: flex; flex-direction: column; font-size: 13px; gap: 2px; }
.kv .k { font-size: 11px; color: var(--text-3); }
.kv .v { color: var(--text); }

.gw-tbl-head {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 8px;
}
.gw-tbl-wrap { border: 1px solid var(--border-light); border-radius: var(--radius-sm); overflow: auto; }
.gw-tbl {
  width: 100%; border-collapse: collapse; font-size: 13px; table-layout: auto;
}
.gw-tbl th, .gw-tbl td {
  padding: 8px 12px; border-bottom: 1px solid var(--border-light); text-align: left;
  white-space: nowrap;
}
.gw-tbl th { background: var(--surface); font-size: 12px; color: var(--text-3); font-weight: 600; }
.gw-tbl tbody tr:hover { background: var(--surface-hover); }
.gw-link { color: var(--accent); text-decoration: none; margin-right: 6px; }
.gw-link:hover { text-decoration: underline; }
.action-link { color: var(--accent); cursor: pointer; margin-right: 8px; text-decoration: none; font-size: 12px; }
.action-link:hover { text-decoration: underline; }
.action-link.danger { color: var(--danger); }

.pill {
  display: inline-block; padding: 1px 8px; border-radius: 10px;
  font-size: 11px; background: var(--surface); color: var(--text-3); margin-left: 4px;
}
.pill.warn { background: var(--warning-bg); color: var(--warning); }
.pill.muted { background: var(--surface); color: var(--text-3); }

.status-dot {
  display: inline-block; width: 8px; height: 8px; border-radius: 50%;
  margin-right: 4px; vertical-align: middle;
}
.status-dot.ok { background: #22c55e; }
.status-dot.warn { background: #eab308; }
.status-dot.warn2 { background: #f97316; }
.status-dot.err { background: #ef4444; }
.status-dot.muted { background: var(--text-3); }

.spinning { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

.muted { color: var(--text-3); }
.mono { font-family: var(--font-num); font-size: 12px; }
.dim { color: var(--text-3); }
.sm { font-size: 12px; }
.center { text-align: center; }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown); width: 480px; max-height: 90vh;
  display: flex; flex-direction: column; overflow: hidden;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 16px; font-weight: 600; }
.dialog-body { padding: 18px 20px; display: flex; flex-direction: column; gap: 12px; overflow-y: auto; }
.dialog-footer {
  padding: 12px 20px; border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end; gap: 8px;
}
.btn-icon {
  width: 28px; height: 28px; background: transparent; border: 0; cursor: pointer;
  color: var(--text-3); display: flex; align-items: center; justify-content: center;
  border-radius: var(--radius-sm);
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.form-row { display: flex; flex-direction: column; gap: 6px; }
.form-row label { font-size: 13px; font-weight: 500; color: var(--text-2); }
.hint-sm { font-size: 11px; color: var(--text-3); margin: 0; }
.required { color: var(--danger); }
.form-error { padding: 8px 12px; background: var(--danger-bg); color: var(--danger); font-size: 12px; border-radius: var(--radius-sm); }
.ctrl-danger {
  background: transparent; color: var(--danger); border: 1px solid var(--danger);
}
.ctrl-danger:hover:not(:disabled) { background: var(--danger-bg); }
</style>
