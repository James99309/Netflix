<!--
  AlarmCenterDetail.vue — 告警中心 / 详情 (v0.6 B.14)
  路由: /alarm-center/detail/:id
  布局: PageLayout
    #top: breadcrumb + 主标题 + 关键 chips
    default: 2-column grid
      main (2/3): 基础信息 + 处理时间线 + 关联告警 (同设备最近 10 条)
      sidebar (1/3): 状态机操作面板 (按当前 status 显示可用动作 + 备注)
-->
<template>
  <PageLayout>
    <template #top>
      <div class="detail-head">
        <div class="head-left">
          <button class="btn-back" @click="goBack" :title="`返回 ${backTarget.path}`">
            <ArrowLeft :size="14" /> {{ backTarget.label }}
          </button>
          <NfBreadcrumb :items="[
            { label: 'NetFlex', to: '/' },
            { label: '告警中心', to: '/alarm-center' },
            { label: '告警详情' },
          ]" />
        </div>
        <div class="head-actions">
          <button class="btn-ghost" @click="loadAll" :disabled="loading">
            <RefreshCw :size="13" :class="{ spinning: loading }" /> 刷新
          </button>
        </div>
      </div>
    </template>

    <div v-if="loading && !alarm" class="loading-block">加载中…</div>
    <div v-else-if="!alarm" class="error-block">告警 #{{ alarmId }} 不存在或无权访问</div>

    <div v-else class="detail-grid">
      <!-- ───── main ───── -->
      <div class="main-col">
        <!-- 标题卡 -->
        <div class="card title-card">
          <div class="title-row">
            <span class="sev-dot" :class="`sev-${sev}`"></span>
            <h2 class="title">{{ alarm.message || alarm.alarm_name || alarm.alarm_type || '—' }}</h2>
            <span class="status-chip" :class="`st-${alarm.status}`">{{ statusLabel(alarm.status) }}</span>
            <span v-if="alarm.suppressed_by" class="suppress-chip" :title="alarm.suppressed_reason || ''">被抑制</span>
          </div>
          <div class="meta-row">
            <span class="meta-item"><span class="lbl">告警码</span> <code>{{ alarm.alarm_type || '—' }}</code></span>
            <span class="meta-item"><span class="lbl">严重度</span> {{ sevLabel(sev) }}</span>
            <span class="meta-item"><span class="lbl">触发</span> {{ fmtFull(alarm.created_at) }}</span>
            <span v-if="alarm.recovered_at" class="meta-item"><span class="lbl">恢复</span> {{ fmtFull(alarm.recovered_at) }}</span>
            <span v-if="alarm.closed_at" class="meta-item"><span class="lbl">关闭</span> {{ fmtFull(alarm.closed_at) }}</span>
            <span class="meta-item"><span class="lbl">次数</span> {{ alarm.alarm_times || 1 }}</span>
          </div>
        </div>

        <!-- 基础信息 -->
        <div class="card">
          <div class="card-head"><Info :size="14" /> 基础信息</div>
          <div class="info-grid">
            <div class="info-item">
              <div class="info-lbl">设备</div>
              <div class="info-val">
                <a v-if="alarm.device_id" @click="goDevice(alarm.device_id)">
                  {{ alarm.device_name || `#${alarm.device_id}` }}
                </a>
                <span v-else>—</span>
              </div>
            </div>
            <div class="info-item">
              <div class="info-lbl">设备类型</div>
              <div class="info-val">{{ alarm.device_type || '—' }}</div>
            </div>
            <div class="info-item">
              <div class="info-lbl">所属系统</div>
              <div class="info-val">{{ sysName(alarm.system_id) || '—' }}</div>
            </div>
            <div class="info-item">
              <div class="info-lbl">告警类型</div>
              <div class="info-val">
                <span class="cat-chip" :class="`cat-${alarm.category || 'fault'}`">
                  {{ categoryLabel(alarm.category) }}
                </span>
              </div>
            </div>
            <div class="info-item">
              <div class="info-lbl">位置</div>
              <div class="info-val">{{ alarm.location_desc || '—' }}</div>
            </div>
            <div class="info-item">
              <div class="info-lbl">处理人</div>
              <div class="info-val">{{ alarm.handled_by_name || '—' }}</div>
            </div>
            <div class="info-item" v-if="alarm.handle_note">
              <div class="info-lbl">处理备注</div>
              <div class="info-val info-note">{{ alarm.handle_note }}</div>
            </div>
            <div class="info-item" v-if="alarm.ignore_reason">
              <div class="info-lbl">忽略原因</div>
              <div class="info-val info-note">{{ alarm.ignore_reason }}</div>
            </div>
          </div>
        </div>

        <!-- 时间线 -->
        <div class="card">
          <div class="card-head"><Clock :size="14" /> 处理时间线 <span class="head-meta">{{ logs.length }} 条</span></div>
          <div v-if="!logs.length" class="empty-tip">暂无操作记录</div>
          <div v-else class="timeline">
            <div v-for="(l, i) in timelineRows" :key="l._key" class="tl-row">
              <div class="tl-axis">
                <div class="tl-dot" :class="`act-${l.action || 'created'}`"></div>
                <div v-if="i < timelineRows.length - 1" class="tl-line"></div>
              </div>
              <div class="tl-body">
                <div class="tl-head">
                  <span class="tl-act">{{ actionLabel(l.action) }}</span>
                  <span v-if="l.from_status && l.to_status" class="tl-trans">
                    {{ statusLabel(l.from_status) }} → {{ statusLabel(l.to_status) }}
                  </span>
                </div>
                <div class="tl-meta">
                  <span>{{ l.user_name || (l.user_id ? `用户#${l.user_id}` : '系统') }}</span>
                  <span class="dot-sep">·</span>
                  <span>{{ fmtFull(l.created_at) }}</span>
                </div>
                <div v-if="l.comment" class="tl-comment">{{ l.comment }}</div>
              </div>
            </div>
          </div>
        </div>

        <!-- 关联告警 (同设备) -->
        <div class="card">
          <div class="card-head">
            <LinkIcon :size="14" /> 同设备其他告警
            <span class="head-meta">{{ related.length }} 条</span>
          </div>
          <div v-if="!related.length" class="empty-tip">同设备无其他告警</div>
          <table v-else class="rel-table">
            <thead>
              <tr>
                <th>告警</th>
                <th class="th-status">状态</th>
                <th class="th-time">时间</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in related" :key="r.id" @click="goRelated(r.id)">
                <td class="rel-msg">
                  <span class="sev-dot" :class="`sev-${sevOf(r)}`"></span>
                  {{ r.message || r.alarm_name || r.alarm_type }}
                </td>
                <td><span class="status-chip" :class="`st-${r.status}`">{{ statusLabel(r.status) }}</span></td>
                <td class="cell-time">{{ fmtShort(r.created_at) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- ───── sidebar (ops) ───── -->
      <div class="side-col">
        <div class="card ops-card">
          <div class="card-head"><Settings :size="14" /> 操作面板</div>

          <div class="ops-current">
            当前状态:
            <span class="status-chip" :class="`st-${alarm.status}`">{{ statusLabel(alarm.status) }}</span>
          </div>

          <div v-if="availableActions.length === 0" class="empty-tip ops-readonly">
            此状态为终态, 无操作
          </div>

          <template v-else>
            <div class="ops-note-wrap">
              <label class="ops-lbl">备注 (可选, 忽略时必填)</label>
              <textarea
                v-model="noteInput"
                class="ops-note"
                rows="3"
                placeholder="处理备注 / 忽略原因…"
              ></textarea>
            </div>

            <div class="ops-actions">
              <button
                v-for="act in availableActions" :key="act.value"
                class="ops-btn"
                :class="`ops-${act.tone || 'default'}`"
                :disabled="acting"
                @click="doAction(act.value)"
              >
                <component :is="act.icon" :size="14" />
                {{ act.label }}
              </button>
            </div>
          </template>
        </div>

        <!-- 快捷跳转 (跨模块) -->
        <div class="card" v-if="alarm.device_id">
          <div class="card-head"><Compass :size="14" /> 快捷跳转</div>
          <div class="link-list">
            <a @click="goDevice(alarm.device_id)" class="quick-link">
              <Cpu :size="14" /> 查看设备 {{ alarm.device_name || `#${alarm.device_id}` }}
            </a>
          </div>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useProjectStore } from '../stores/project'
import { api } from '../api'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import {
  RefreshCw, Info, Clock, Link as LinkIcon, Settings, Compass,
  Cpu, ArrowLeft,
  Check, Play, CheckCircle2, XCircle, Ban,
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const { systems } = storeToRefs(projectStore)

const alarmId = computed(() => Number(route.params.id))
const alarm = ref(null)
const logs = ref([])
const related = ref([])
const loading = ref(false)
const acting = ref(false)
const noteInput = ref('')

// ─── load ─────────
async function loadAlarm() {
  if (!alarmId.value) return
  try {
    const res = await api.get(`/api/alarms/${alarmId.value}`)
    alarm.value = res || null
  } catch (e) {
    console.warn('[alarm-detail] load alarm failed', e)
    alarm.value = null
  }
}

async function loadLogs() {
  if (!alarmId.value) return
  try {
    const res = await api.get(`/api/alarms/${alarmId.value}/handle_logs`)
    logs.value = Array.isArray(res) ? res : []
  } catch (e) {
    console.warn('[alarm-detail] load logs failed', e)
    logs.value = []
  }
}

async function loadRelated() {
  if (!alarm.value?.device_id) { related.value = []; return }
  try {
    const res = await api.get(
      `/api/alarms?device_id=${alarm.value.device_id}&page=1&page_size=10`
    )
    const items = res.items || []
    related.value = items.filter(r => r.id !== alarm.value.id)
  } catch (e) {
    console.warn('[alarm-detail] load related failed', e)
    related.value = []
  }
}

async function loadAll() {
  loading.value = true
  try {
    await loadAlarm()
    await Promise.all([loadLogs(), loadRelated()])
  } finally { loading.value = false }
}

// ─── 状态机 ─────────
// 各状态可用 actions: triggered/acknowledged/processing → ops, resolved/closed/ignored → 终态
const ACTION_DEFS = {
  acknowledge: { label: '认领',     icon: Check,        tone: 'primary',  endpoint: 'acknowledge', allowFrom: ['triggered'] },
  start:       { label: '开始处理', icon: Play,         tone: 'primary',  endpoint: 'start',       allowFrom: ['acknowledged'] },
  resolve:     { label: '标记已恢复', icon: CheckCircle2, tone: 'success',  endpoint: 'resolve',     allowFrom: ['triggered', 'acknowledged', 'processing'] },
  close:       { label: '关闭',     icon: XCircle,      tone: 'default',  endpoint: 'close',       allowFrom: ['resolved'] },
  ignore:      { label: '忽略',     icon: Ban,          tone: 'warn',     endpoint: 'ignore',      allowFrom: ['triggered', 'acknowledged', 'processing'] },
}

const availableActions = computed(() => {
  if (!alarm.value) return []
  const st = alarm.value.status
  return Object.entries(ACTION_DEFS)
    .filter(([_, def]) => def.allowFrom.includes(st))
    .map(([value, def]) => ({ value, ...def }))
})

async function doAction(action) {
  const def = ACTION_DEFS[action]
  if (!def || !alarm.value) return

  const body = {}
  const note = noteInput.value.trim()

  if (action === 'ignore') {
    if (!note) {
      alert('忽略需要填写原因 (备注框)')
      return
    }
    body.reason = note
  } else if (note) {
    body.note = note
  }

  acting.value = true
  try {
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(`/api/alarms/${alarmId.value}/${def.endpoint}`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify(body),
    })
    if (!resp.ok) {
      const d = await resp.json().catch(() => ({}))
      throw new Error(d.error || `请求失败 (${resp.status})`)
    }
    noteInput.value = ''
    await Promise.all([loadAlarm(), loadLogs()])
  } catch (e) {
    console.warn('[alarm-detail] action failed', e)
    alert((e && e.message) || '操作失败')
  } finally {
    acting.value = false
  }
}

// ─── timeline 整理 ─────────
// 把 created 作为第 0 条 (告警触发), logs 在后面
const timelineRows = computed(() => {
  const out = []
  if (alarm.value?.created_at) {
    out.push({
      _key: 'created',
      action: 'created',
      from_status: null,
      to_status: 'triggered',
      user_id: null,
      user_name: '系统',
      created_at: alarm.value.created_at,
      comment: null,
    })
  }
  for (const l of logs.value) {
    out.push({ ...l, _key: 'log-' + l.id })
  }
  return out
})

// ─── helpers ─────────
const sev = computed(() => alarm.value?.severity_at_create || alarm.value?.level || 'medium')

function sevOf(a) { return a.severity_at_create || a.level || 'medium' }
const SEV_LABEL = { critical: '严重', high: '高', medium: '中', low: '低' }
function sevLabel(v) { return SEV_LABEL[v] || v }
const STATUS_LABEL = {
  triggered: '待处理', acknowledged: '已确认', processing: '处理中',
  resolved: '已恢复', closed: '已关闭', ignored: '已忽略',
}
function statusLabel(s) { return STATUS_LABEL[s] || s }
const ACTION_LABEL = {
  created: '告警触发',
  acknowledge: '认领',
  start_processing: '开始处理',
  resolve: '标记已恢复',
  close: '关闭',
  ignore: '忽略',
  reopen: '重新打开',
}
function actionLabel(a) { return ACTION_LABEL[a] || a }
const CAT_LABEL = { fault: '故障', alarm: '报警', warning: '警告', event: '事件' }
function categoryLabel(c) { return CAT_LABEL[c] || c || '故障' }

function sysName(sid) {
  if (!sid) return ''
  const s = (systems.value || []).find(x => x.id === sid)
  return s ? s.name : ''
}
function fmtShort(iso) {
  if (!iso) return ''
  const s = String(iso).replace('T', ' ')
  return s.slice(5, 16)
}
function fmtFull(iso) {
  if (!iso) return ''
  const s = String(iso).replace('T', ' ')
  return s.slice(0, 19)
}

function goDevice(id) { router.push(`/devices?focus=${id}`) }
function goRelated(id) {
  if (!id || id === alarm.value?.id) return
  router.push(`/alarm-center/detail/${id}`)
}

// ─── back nav (智能识别来源, 退化到实时告警) ─────────
const backTarget = ref({ label: '返回实时告警', path: '/alarm-center/realtime', canBack: false })
function resolveBackTarget() {
  let back = ''
  try { back = window.history.state?.back || '' } catch (_) { back = '' }
  if (typeof back !== 'string') back = ''
  if (back.startsWith('/alarm-center/history')) {
    backTarget.value = { label: '返回历史告警', path: '/alarm-center/history', canBack: true }
  } else if (back.startsWith('/alarm-center/realtime')) {
    backTarget.value = { label: '返回实时告警', path: '/alarm-center/realtime', canBack: true }
  } else if (back.startsWith('/alarm-center/overview')) {
    backTarget.value = { label: '返回告警总览', path: '/alarm-center/overview', canBack: true }
  } else if (back.startsWith('/alarm-center/detail/')) {
    backTarget.value = { label: '返回上一告警', path: '/alarm-center/realtime', canBack: true }
  } else if (back) {
    backTarget.value = { label: '返回', path: back, canBack: true }
  } else {
    backTarget.value = { label: '返回实时告警', path: '/alarm-center/realtime', canBack: false }
  }
}
function goBack() {
  if (backTarget.value.canBack) router.back()
  else router.push(backTarget.value.path)
}

// ─── lifecycle ─────────
watch(alarmId, (v) => { if (v) loadAll() })
onMounted(() => {
  resolveBackTarget()
  if (!systems.value || systems.value.length === 0) projectStore.fetchSystems?.()
  loadAll()
})
</script>

<style scoped>
.detail-head {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
}
.head-left { display: inline-flex; align-items: center; gap: 12px; flex-wrap: wrap; min-width: 0; }
.head-actions { display: inline-flex; gap: 8px; }
.btn-ghost {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 12.5px; padding: 5px 12px;
  border: 1px solid var(--border); background: var(--white);
  border-radius: 4px; cursor: pointer; color: var(--text-2);
}
.btn-ghost:hover:not(:disabled) { background: var(--bg-2, #f3f4f6); }
.btn-ghost:disabled { opacity: 0.55; cursor: not-allowed; }
.btn-back {
  display: inline-flex; align-items: center; gap: 4px;
  font-size: 12.5px; padding: 5px 12px;
  border: 1px solid var(--primary, #2563eb);
  background: var(--primary-bg, #eef4ff);
  border-radius: 4px; cursor: pointer;
  color: var(--primary, #2563eb); font-weight: 500;
  transition: background .12s ease, color .12s ease;
}
.btn-back:hover { background: var(--primary, #2563eb); color: var(--white); }
.btn-back:active { transform: translateY(1px); }
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0); } to { transform: rotate(360deg); } }

.loading-block, .error-block {
  padding: 60px 20px; text-align: center; color: var(--text-3); font-size: 13px;
}
.error-block { color: #dc2626; }

.detail-grid {
  display: grid; grid-template-columns: minmax(0, 2fr) minmax(0, 1fr);
  gap: 14px;
}
.main-col, .side-col {
  display: flex; flex-direction: column; gap: 14px; min-width: 0;
}
@media (max-width: 1100px) {
  .detail-grid { grid-template-columns: 1fr; }
}

.card {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: 8px;
  padding: 14px 16px 12px;
  min-width: 0;
}
.card-head {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; font-weight: 600; color: var(--text);
  padding-bottom: 10px; border-bottom: 1px solid var(--border-light);
  margin-bottom: 12px;
}
.card-head .head-meta {
  margin-left: auto; font-weight: 400; font-size: 11.5px; color: var(--text-3);
}

/* ─── 标题卡 ─── */
.title-card .title-row {
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  margin-bottom: 8px;
}
.title-card .title {
  font-size: 16px; font-weight: 600; color: var(--text); margin: 0; flex: 1; min-width: 0;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.sev-dot {
  display: inline-block; width: 9px; height: 9px; border-radius: 50%;
  background: #9ca3af;
}
.sev-dot.sev-critical { background: #dc2626; }
.sev-dot.sev-high     { background: #f97316; }
.sev-dot.sev-medium   { background: #1d4ed8; }
.sev-dot.sev-low      { background: #15803d; }

.status-chip {
  display: inline-block; padding: 2px 8px;
  border-radius: 10px; font-size: 11px; font-weight: 600;
  background: var(--bg-2, #f3f4f6); color: var(--text-2);
  white-space: nowrap;
}
.status-chip.st-triggered    { background: #fee2e2; color: #dc2626; }
.status-chip.st-acknowledged { background: #fed7aa; color: #ea580c; }
.status-chip.st-processing   { background: #dbeafe; color: #2563eb; }
.status-chip.st-resolved     { background: #dcfce7; color: #15803d; }
.status-chip.st-closed       { background: #e5e7eb; color: #4b5563; }
.status-chip.st-ignored      { background: #f3f4f6; color: #6b7280; }

.suppress-chip {
  font-size: 11px; padding: 2px 8px; border-radius: 10px;
  background: #f3f4f6; color: #6b7280; cursor: default;
}

.title-card .meta-row {
  display: flex; flex-wrap: wrap; gap: 14px;
  font-size: 12px; color: var(--text-2);
}
.meta-item .lbl { color: var(--text-3); margin-right: 4px; }
.meta-item code {
  background: var(--bg-2, #f3f4f6); padding: 1px 6px; border-radius: 3px;
  font-family: var(--font-num, ui-monospace); font-size: 11.5px;
}

/* ─── 基础信息 ─── */
.info-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 10px 24px;
}
.info-item .info-lbl {
  font-size: 11.5px; color: var(--text-3); margin-bottom: 2px;
}
.info-item .info-val {
  font-size: 13px; color: var(--text);
}
.info-item .info-val a { color: #3b82f6; cursor: pointer; }
.info-item .info-val a:hover { text-decoration: underline; }
.info-note { white-space: pre-wrap; color: var(--text-2); font-size: 12.5px; }

.cat-chip {
  display: inline-block; padding: 1px 8px;
  border-radius: 4px; font-size: 11.5px;
  background: var(--bg-2, #f3f4f6); color: var(--text-2);
}
.cat-chip.cat-fault   { background: #fee2e2; color: #dc2626; }
.cat-chip.cat-alarm   { background: #fed7aa; color: #ea580c; }
.cat-chip.cat-warning { background: #fef3c7; color: #ca8a04; }
.cat-chip.cat-event   { background: #e0e7ff; color: #4338ca; }

/* ─── 时间线 ─── */
.timeline { display: flex; flex-direction: column; }
.tl-row { display: flex; gap: 12px; padding: 4px 0; }
.tl-axis { display: flex; flex-direction: column; align-items: center; flex-shrink: 0; }
.tl-dot {
  width: 11px; height: 11px; border-radius: 50%; background: #9ca3af;
  margin-top: 5px;
  box-shadow: 0 0 0 3px var(--white), 0 0 0 4px var(--border-light);
}
.tl-dot.act-created      { background: #6b7280; }
.tl-dot.act-acknowledge  { background: #f97316; }
.tl-dot.act-start_processing { background: #2563eb; }
.tl-dot.act-resolve      { background: #22c55e; }
.tl-dot.act-close        { background: #6b7280; }
.tl-dot.act-ignore       { background: #9ca3af; }
.tl-line {
  width: 2px; flex: 1; background: var(--border-light); margin-top: 4px; min-height: 18px;
}
.tl-body { flex: 1; min-width: 0; padding-bottom: 14px; }
.tl-head {
  display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap;
}
.tl-act { font-size: 13px; font-weight: 600; color: var(--text); }
.tl-trans { font-size: 11.5px; color: var(--text-3); }
.tl-meta {
  font-size: 11.5px; color: var(--text-3);
  display: flex; gap: 4px; margin-top: 2px;
}
.tl-meta .dot-sep { color: var(--text-3); }
.tl-comment {
  margin-top: 6px; padding: 6px 10px;
  background: var(--bg-2, #f8fafc);
  border-left: 2px solid var(--border);
  border-radius: 0 4px 4px 0;
  font-size: 12.5px; color: var(--text-2); white-space: pre-wrap;
}

/* ─── 关联告警 table ─── */
.rel-table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
.rel-table thead th {
  text-align: left; font-weight: 500; font-size: 11.5px; color: var(--text-3);
  padding: 6px 10px; border-bottom: 1px solid var(--border-light);
}
.rel-table .th-status { width: 90px; }
.rel-table .th-time { width: 110px; }
.rel-table tbody td {
  padding: 7px 10px; border-bottom: 1px solid var(--border-light);
}
.rel-table tbody tr:last-child td { border-bottom: none; }
.rel-table tbody tr { cursor: pointer; }
.rel-table tbody tr:hover { background: var(--bg-2, #f8fafc); }
.rel-msg {
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  max-width: 320px;
}
.cell-time { font-family: var(--font-num, ui-monospace); color: var(--text-2); }

/* ─── ops 操作面板 ─── */
.ops-current {
  display: flex; align-items: center; gap: 8px;
  font-size: 12.5px; color: var(--text-2);
  padding-bottom: 12px; border-bottom: 1px dashed var(--border-light); margin-bottom: 12px;
}
.ops-readonly { padding: 18px 0 6px; }
.ops-note-wrap { margin-bottom: 12px; }
.ops-lbl { font-size: 11.5px; color: var(--text-3); margin-bottom: 4px; display: block; }
.ops-note {
  width: 100%; box-sizing: border-box;
  font-size: 12.5px; padding: 7px 10px;
  border: 1px solid var(--border); border-radius: 4px;
  background: var(--white); color: var(--text); resize: vertical;
  font-family: inherit;
}
.ops-note:focus { outline: none; border-color: #3b82f6; }
.ops-actions { display: flex; flex-direction: column; gap: 7px; }
.ops-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  font-size: 13px; padding: 8px 12px;
  border: 1px solid var(--border); background: var(--white);
  border-radius: 4px; cursor: pointer; color: var(--text-2);
  width: 100%; transition: all 120ms ease;
}
.ops-btn:hover:not(:disabled) { background: var(--bg-2, #f3f4f6); }
.ops-btn:disabled { opacity: 0.55; cursor: not-allowed; }
.ops-btn.ops-primary { border-color: #3b82f6; color: #3b82f6; }
.ops-btn.ops-primary:hover:not(:disabled) { background: rgba(59, 130, 246, 0.08); }
.ops-btn.ops-success { border-color: #22c55e; color: #15803d; }
.ops-btn.ops-success:hover:not(:disabled) { background: rgba(34, 197, 94, 0.08); }
.ops-btn.ops-warn { border-color: #f59e0b; color: #b45309; }
.ops-btn.ops-warn:hover:not(:disabled) { background: rgba(245, 158, 11, 0.08); }

.empty-tip {
  padding: 20px 8px; text-align: center;
  font-size: 12.5px; color: var(--text-3);
}

/* ─── 快捷跳转 ─── */
.link-list { display: flex; flex-direction: column; gap: 4px; }
.quick-link {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 8px; border-radius: 4px;
  font-size: 12.5px; color: var(--text-2); cursor: pointer;
}
.quick-link:hover { background: var(--bg-2, #f3f4f6); color: #3b82f6; }
</style>
