<template>
  <div class="comm-log-panel">
    <div class="comm-toolbar">
      <div class="toolbar-group">
        <span class="tg-label">时段</span>
        <button v-for="r in RANGES" :key="r.key"
                :class="['range-btn', { active: range === r.key }]"
                @click="range = r.key">
          {{ r.label }}
        </button>
      </div>
      <div class="toolbar-group">
        <span class="tg-label">链路</span>
        <button v-for="f in LINK_FILTERS" :key="f.key"
                :class="['chip', { active: linkFilter === f.key }]"
                @click="linkFilter = f.key">
          {{ f.label }}
        </button>
      </div>
      <div class="toolbar-group">
        <span class="tg-label">方向</span>
        <button :class="['chip', { active: dirFilter === 'all' }]" @click="dirFilter = 'all'">全部</button>
        <button :class="['chip dir-send', { active: dirFilter === 'send' }]" @click="dirFilter = 'send'">↑ 发送</button>
        <button :class="['chip dir-recv', { active: dirFilter === 'recv' }]" @click="dirFilter = 'recv'">↓ 接收</button>
      </div>
      <div class="toolbar-group">
        <span class="tg-label">协议</span>
        <button :class="['chip', { active: protoFilter === 'all' }]" @click="protoFilter = 'all'">全部</button>
        <button :class="['chip', { active: protoFilter === 'http' }]" @click="protoFilter = 'http'">HTTP</button>
        <button :class="['chip', { active: protoFilter === 'udp' }]" @click="protoFilter = 'udp'">UDP</button>
      </div>
      <div class="toolbar-group right">
        <span class="count-label">{{ filteredRows.length }} / {{ rows.length }}</span>
        <button class="btn-mini" @click="load" :disabled="loading">
          <RefreshCw :size="14" :class="{ spinning: loading }" />
          刷新
        </button>
      </div>
    </div>

    <div class="log-list-wrap">
      <div class="empty-inline" v-if="loading && rows.length === 0">加载中…</div>
      <div class="empty-inline" v-else-if="!rows.length">
        该时段内暂无通信日志。先让驱动/设备产生通信再刷新。
      </div>
      <div class="empty-inline" v-else-if="!filteredRows.length">
        当前过滤下无匹配日志。
      </div>
      <div v-else class="log-list">
        <div v-for="r in filteredRows" :key="r.id"
             :class="['log-row', 'dir-' + r.direction, { 'has-err': isError(r) }]">
          <div class="row-head" @click="toggleRow(r.id)">
            <span class="ts mono">{{ formatTs(r.ts) }}</span>
            <span class="link-tag">
              <span class="endpoint-tag" :class="r.source">{{ TAG_CN[r.source] }}</span>
              <span class="arrow">{{ r.direction === 'send' ? '→' : '←' }}</span>
              <span class="endpoint-tag" :class="r.target">{{ TAG_CN[r.target] }}</span>
            </span>
            <span class="proto-badge" :class="r.protocol">{{ r.protocol.toUpperCase() }}</span>
            <span class="endpoint" :title="r.endpoint">{{ r.endpoint }}</span>
            <span class="intent" :title="getIntent(r.endpoint)">{{ getIntent(r.endpoint) }}</span>
            <span v-if="r.status_code != null" class="status-code" :class="statusClass(r.status_code)">{{ r.status_code }}</span>
            <span v-if="r.payload_size != null" class="size mono">{{ fmtSize(r.payload_size) }}</span>
            <span v-if="r.device_code" class="devcode mono" :title="`设备 ${r.device_code}`">
              {{ r.device_code.slice(0, 8) }}…
            </span>
            <span class="expand-toggle">{{ collapsed[r.id] ? '+' : '−' }}</span>
          </div>
          <div v-if="!collapsed[r.id]" class="row-body">
            <div v-if="r.error" class="err-line">⚠ {{ r.error }}</div>
            <pre class="payload-text" v-if="r.payload">{{ formatPayload(r.payload) }}</pre>
            <div v-else class="payload-empty">(空)</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { RefreshCw } from 'lucide-vue-next'

const props = defineProps({
  edgeSaId: { type: Number, required: true },
  driverName: { type: String, required: true },
})

const RANGES = [
  { key: '10min', label: '10 分钟', seconds: 600 },
  { key: '1h',    label: '1 小时',  seconds: 3600 },
  { key: '24h',   label: '24 小时', seconds: 86400 },
]

const LINK_FILTERS = [
  { key: 'all',       label: '全部' },
  { key: 'dev-edge',  label: '设备↔网关' },
  { key: 'edge-plat', label: '网关↔平台' },
]

const TAG_CN = {
  device: '设备',
  edge: '网关',
  platform: '平台',
  driver: '驱动',
}

// 通信日志业务含义字典:把 endpoint (HTTP path 或 UDP 标记) 翻成中文,
// 帮助读懂"这条记录代表什么动作"。新增 endpoint 时在这里补一行即可。
// 动态 path 需 normalize 后查表 (见 normalizeEndpoint)。
const INTENT_MAP = {
  // ── 驱动 → 网关 (/connect/*, 老 NetFlex 私有协议)
  '/connect/getDriveParamAlarmInfo': '驱动启动 / 未知设备首帧 — 查白名单 + 拉参数字典 + 告警字典',
  '/connect/getAllDevIds': '驱动周期同步 — 拉当前设备清单 (ip/code/devId)',
  '/connect/updateDriveStatus': '驱动报设备在线/离线状态',
  '/connect/updateDriveInfo': '驱动推设备参数值 (频率 / 音量 / 告警 etc)',
  '/connect/updateDeviceBasicInfo': '驱动推设备 SN/MN 基本信息',

  // ── 设备 → 驱动 (UDP)
  'udp_frame': '设备给驱动 :30000 的 UDP 原始报文 (心跳/状态/告警等)',

  // ── 网关 ↔ 平台 (HTTP, normalize 后)
  'POST /api/devices/by-code/{code}/params': '上云设备参数 (网关→平台)',
  'PATCH /api/devices/by-code/{code}': '上云设备状态 / IP / active_time (网关→平台)',
  'POST /api/devices': '上云新建设备 (网关→平台,陌生设备转正)',
  'POST /api/comm-logs/batch': '上云批量通信日志 (网关→平台,每 20s 一批)',
  'POST /api/edge-rejected-attempts/batch': '上云陌生访问设备列表 (网关→平台,每 60s 全量 push)',
  'POST /api/edges/{id}/heartbeat': '网关心跳 (网关→平台)',
  'POST /api/drivers/me/report-status': '汇报驱动运行状态 (网关→平台)',
  'GET /api/devices': '拉设备清单 (device_sync, 每 30s)',
  'GET /api/edges/me/driver-bindings': '拉驱动绑定 (driver_sync, 每 60s)',
  'GET /api/drivers/me/file': '下载驱动 ZIP 包',

  // ── 平台主动控制类 (平台→网关 透传/控制)
  'PATCH /api/admin/rejected-attempts/{id}/status': '陌生访问审核 (转正/屏蔽,平台→网关)',
  'PATCH /api/admin/rejected-attempts/{id}/viewed': '标记陌生访问已读 (平台→网关)',
  'DELETE /api/admin/rejected-attempts/{id}': '删除陌生访问记录 (平台→网关)',
}

function normalizeEndpoint(ep) {
  if (!ep) return ''
  return ep
    .replace(/\/by-code\/[0-9a-f]{32}/gi, '/by-code/{code}')
    .replace(/\/edges\/\d+/g, '/edges/{id}')
    .replace(/\/admin\/rejected-attempts\/\d+/g, '/admin/rejected-attempts/{id}')
    .replace(/\/devices\/\d+(?!\/)/g, '/devices/{id}')
    .replace(/\?.+$/, '')
}

function getIntent(endpoint) {
  if (!endpoint) return ''
  const norm = normalizeEndpoint(endpoint)
  if (INTENT_MAP[norm]) return INTENT_MAP[norm]
  // Fallback: 按前缀做粗粒度归类, 至少让用户知道在哪个领域
  if (norm.startsWith('/connect/')) return '驱动私有协议 (未分类)'
  if (norm.includes('/sync/')) return '网关 sync_log 重试动作'
  if (norm.match(/^(GET|POST|PATCH|DELETE|PUT)\s+\/api\//)) return '平台 API (未分类)'
  return ''
}

const range = ref('10min')
const linkFilter = ref('all')
const dirFilter = ref('all')
const protoFilter = ref('all')
// 默认所有行都展开(payload 直接可见);点击 header 折叠某行
const collapsed = ref({})
const rows = ref([])
const loading = ref(false)

async function load() {
  const r = RANGES.find(x => x.key === range.value) || RANGES[0]
  const since = new Date(Date.now() - r.seconds * 1000).toISOString()
  loading.value = true
  try {
    const data = await api.get(
      `/api/edges/${props.edgeSaId}/targets/${encodeURIComponent(props.driverName)}/comm-logs?since=${encodeURIComponent(since)}&limit=500`
    )
    rows.value = data?.items || []
  } catch (e) {
    console.error('[CommLogPanel] load failed', e)
    rows.value = []
  } finally {
    loading.value = false
  }
}

const filteredRows = computed(() => {
  return rows.value.filter(r => {
    // link filter
    if (linkFilter.value !== 'all') {
      const pair = `${r.source}-${r.target}`
      const reverse = `${r.target}-${r.source}`
      const wanted = linkFilter.value === 'dev-edge'
        ? ['device-edge', 'edge-device']
        : ['edge-platform', 'platform-edge']
      if (!wanted.includes(pair) && !wanted.includes(reverse)) return false
    }
    if (dirFilter.value !== 'all' && r.direction !== dirFilter.value) return false
    if (protoFilter.value !== 'all' && r.protocol !== protoFilter.value) return false
    return true
  })
})

function toggleRow(id) {
  collapsed.value[id] = !collapsed.value[id]
}

function isError(r) {
  if (r.error) return true
  if (r.status_code != null && r.status_code >= 400) return true
  return false
}

function statusClass(code) {
  if (code >= 500) return 'st-5xx'
  if (code >= 400) return 'st-4xx'
  if (code >= 300) return 'st-3xx'
  return 'st-2xx'
}

function formatTs(ts) {
  if (!ts) return '—'
  const d = new Date(ts)
  if (isNaN(d.getTime())) return ts
  // 强制按服务器时区 (Asia/Shanghai = UTC+8) 显示, 不随浏览器变
  const parts = new Intl.DateTimeFormat('zh-CN', {
    timeZone: 'Asia/Shanghai',
    hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false,
  }).formatToParts(d)
  const get = (t) => (parts.find(p => p.type === t) || {}).value || '00'
  const ms = String(d.getMilliseconds()).padStart(3, '0')
  return `${get('hour')}:${get('minute')}:${get('second')}.${ms}`
}

function fmtSize(n) {
  if (n == null) return ''
  if (n < 1024) return n + 'B'
  return (n / 1024).toFixed(1) + 'K'
}

function formatPayload(p) {
  if (!p) return '(空)'
  // Try to pretty-print JSON
  try {
    const obj = JSON.parse(p)
    return JSON.stringify(obj, null, 2)
  } catch {
    return p
  }
}

watch([range, () => props.driverName], () => load())

onMounted(load)
</script>

<style scoped>
.comm-log-panel {
  padding: 12px 16px 16px;
  background: var(--surface);
  border-radius: var(--radius-sm);
  margin: 4px 0 8px;
}

.comm-toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 16px 20px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--border-light);
  align-items: center;
}
.toolbar-group { display: inline-flex; align-items: center; gap: 4px; }
.toolbar-group.right { margin-left: auto; gap: 10px; }
.tg-label { font-size: 12px; color: var(--text-3); margin-right: 6px; }
.count-label { font-size: 12px; color: var(--text-3); font-family: var(--font-num); }

.chip, .range-btn {
  padding: 3px 10px;
  font-size: 12px;
  border: 1px solid var(--border);
  background: var(--white);
  color: var(--text-2);
  border-radius: 12px;
  cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.chip:hover, .range-btn:hover { background: var(--surface); }
.chip.active, .range-btn.active {
  background: var(--accent);
  color: var(--white);
  border-color: var(--accent);
}
.chip.dir-send.active { background: #3b82f6; border-color: #3b82f6; }
.chip.dir-recv.active { background: #10b981; border-color: #10b981; }

.btn-mini {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 10px;
  font-size: 12px;
  border: 1px solid var(--border);
  background: var(--white);
  color: var(--text);
  border-radius: 6px;
  cursor: pointer;
  font-family: var(--font-cn);
}
.btn-mini:hover:not(:disabled) { background: var(--surface-hover); }
.btn-mini:disabled { opacity: 0.5; cursor: not-allowed; }
.spinning { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0); } to { transform: rotate(360deg); } }

.log-list-wrap {
  max-height: 420px;
  overflow-y: auto;
  margin-top: 10px;
}
.log-list { display: flex; flex-direction: column; gap: 3px; }

.empty-inline {
  padding: 40px 20px; text-align: center;
  color: var(--text-3); font-size: 13px;
}

.log-row {
  border-left: 3px solid var(--border);
  background: var(--white);
  border-radius: 0 4px 4px 0;
  padding: 6px 10px 6px 12px;
  transition: background var(--duration) var(--ease);
}
.log-row:hover { background: var(--surface-hover); }
.log-row.dir-send { border-left-color: #3b82f6; }
.log-row.dir-recv { border-left-color: #10b981; }
.log-row.has-err { border-left-color: var(--danger); background: var(--danger-bg); }
.log-row.has-err:hover { background: var(--danger-bg); opacity: 0.9; }

.row-head {
  display: grid;
  /* 9 列: ts / link / proto / endpoint / intent / status / size / devcode / toggle */
  grid-template-columns: 96px auto auto auto 1fr auto auto auto 16px;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  line-height: 1.4;
  cursor: pointer;
}
.expand-toggle {
  color: var(--text-3);
  font-family: var(--font-num);
  font-size: 14px;
  font-weight: 700;
  text-align: center;
  user-select: none;
}
.devcode {
  font-size: 11px;
  color: var(--text-3);
  font-family: var(--font-num);
}
.err-line {
  font-size: 12px;
  color: var(--danger);
  padding: 4px 0;
  font-weight: 500;
}
.payload-empty {
  font-size: 11px;
  color: var(--text-3);
  padding: 4px 8px;
  font-style: italic;
}

.ts { color: var(--text-3); font-family: var(--font-num); }
.mono { font-family: var(--font-num); }

.link-tag { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; }
.endpoint-tag {
  padding: 1px 8px; border-radius: 8px;
  font-size: 11px; font-weight: 600;
}
.endpoint-tag.device { background: #e0e7ff; color: #4338ca; }
.endpoint-tag.driver { background: #fef3c7; color: #a16207; }
.endpoint-tag.edge   { background: #dcfce7; color: #15803d; }
.endpoint-tag.platform { background: #fce7f3; color: #be185d; }
.arrow { color: var(--text-3); font-weight: 600; }

.proto-badge {
  padding: 1px 6px; border-radius: 4px;
  font-size: 10px; font-weight: 600;
  background: var(--surface);
  color: var(--text-3);
}
.proto-badge.http { background: #dbeafe; color: #1e40af; }
.proto-badge.udp  { background: #fce7f3; color: #9d174d; }

.endpoint {
  font-family: var(--font-num);
  font-size: 12px;
  color: var(--text-2);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
  max-width: 360px;
}

.intent {
  font-size: 11px;
  color: var(--text-3);
  font-style: italic;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}

.status-code {
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
  font-family: var(--font-num);
}
.status-code.st-2xx { background: var(--success-bg); color: var(--success); }
.status-code.st-3xx { background: #fef3c7; color: #a16207; }
.status-code.st-4xx { background: var(--danger-bg); color: var(--danger); }
.status-code.st-5xx { background: var(--danger-bg); color: var(--danger); }

.size { color: var(--text-3); font-size: 11px; }

.row-body {
  margin-top: 4px;
  padding: 0 2px;
  font-size: 12px;
}
.kv { display: flex; gap: 8px; padding: 2px 0; }
.kv .k { color: var(--text-3); min-width: 40px; }
.kv .v { color: var(--text); word-break: break-all; flex: 1; }
.kv.err .v { color: var(--danger); }

.payload-text {
  margin: 0;
  padding: 6px 10px;
  background: var(--bg);
  border-radius: 4px;
  border: 1px solid var(--border-light);
  font-family: var(--font-num);
  font-size: 11px;
  line-height: 1.5;
  max-height: 240px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-all;
  color: var(--text-2);
}
</style>
