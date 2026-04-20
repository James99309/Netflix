<!--
  网关详情 — G-010
  Tab: 基本信息 ✓ / 驱动 ✓(含指派/换版/取消) / 告警 (占位) / 通信日志 (占位) / 系统信息 (占位)

  驱动 Tab 业务规则（用户 2026-04-20 明确）:
    - 同一网关下同一 driver_name (驱动类型) 只能有一个指派 (DB UniqueConstraint)
    - 换版本 = 改 DriverTarget.desired_driver_id 到同 name 的其他版本
    - 后指派自动替代前一个 (driver_sync 自动停旧启新)
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="breadcrumbs" />

      <div class="header-bar" v-if="gateway">
        <div class="header-main">
          <h2 class="h-title">{{ gateway.name }}</h2>
          <span class="status-dot" :class="statusClass(runtimeStatus(gateway))"></span>
          <span class="status-text">{{ statusLabel(runtimeStatus(gateway)) }}</span>
          <span v-if="!gateway.enabled" class="badge badge-muted">已禁用</span>
        </div>
        <div class="header-actions">
          <button class="ctrl ctrl-ghost" @click="reload" title="刷新">
            <RotateCcw :size="14" />
            刷新
          </button>
          <button v-if="gateway.enabled" class="ctrl ctrl-ghost" @click="toggleEnabled(false)" title="禁用后云端会拒绝该网关的所有 API 请求">
            <PowerOff :size="14" />
            禁用
          </button>
          <button v-else class="ctrl ctrl-primary" @click="toggleEnabled(true)" title="启用网关">
            <Power :size="14" />
            启用
          </button>
          <button class="ctrl ctrl-ghost" :disabled="true" title="重启网关容器（待 G-013 网关 Web 管理接口支持）">
            <RefreshCw :size="14" />
            重启 (开发中)
          </button>
        </div>
      </div>

      <div class="tabs-bar">
        <div
          v-for="tab in tabs"
          :key="tab.key"
          class="tab"
          :class="{ active: activeTab === tab.key }"
          @click="activeTab = tab.key"
        >
          {{ tab.label }}
          <span v-if="tab.disabled" class="muted tab-sub">(开发中)</span>
        </div>
      </div>
    </template>

    <div v-if="loading" class="center muted" style="padding: 40px">加载中...</div>
    <div v-else-if="!gateway" class="center muted" style="padding: 40px">网关不存在</div>

    <!-- Tab 1: 基本信息 -->
    <div v-else-if="activeTab === 'basic'" class="panel">
      <div class="info-section">
        <h3 class="section-title">身份信息</h3>
        <div class="info-grid">
          <div class="info-item">
            <span class="info-label">网关 ID</span>
            <span class="info-value mono">{{ gateway.id }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">网关名称</span>
            <span class="info-value">{{ gateway.name }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">所属项目</span>
            <span class="info-value">{{ projectName(gateway.project_id) || '—' }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">角色</span>
            <span class="info-value mono">{{ gateway.role }}</span>
          </div>
        </div>
      </div>

      <div class="info-section">
        <h3 class="section-title">运行状态</h3>
        <div class="info-grid">
          <div class="info-item">
            <span class="info-label">运行状态</span>
            <span class="info-value">
              <span class="status-dot" :class="statusClass(runtimeStatus(gateway))"></span>
              {{ statusLabel(runtimeStatus(gateway)) }}
            </span>
          </div>
          <div class="info-item">
            <span class="info-label">启用状态</span>
            <span class="info-value">
              <span v-if="gateway.enabled" class="badge badge-ok">已启用</span>
              <span v-else class="badge badge-muted">已禁用</span>
            </span>
          </div>
          <div class="info-item">
            <span class="info-label">最近心跳时间</span>
            <span class="info-value mono">{{ fmtTime(gateway.last_used_at) }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">最近来源 IP</span>
            <span class="info-value mono" title="Docker 部署下通常是桥接网关 IP，非网关真实 IP。详见 G-015">
              {{ gateway.last_used_ip || '—' }}
              <span v-if="isBridgeIp(gateway.last_used_ip)" class="muted" style="font-size: 11px;">(Docker 网络)</span>
            </span>
          </div>
        </div>
      </div>

      <div class="info-section">
        <h3 class="section-title">驱动摘要</h3>
        <div class="info-grid">
          <div class="info-item">
            <span class="info-label">指派驱动数</span>
            <span class="info-value mono">{{ gateway.targets.length }}</span>
          </div>
          <div class="info-item">
            <span class="info-label">驱动汇总状态</span>
            <span class="info-value">
              <span v-if="gateway.targets.length === 0" class="muted">—</span>
              <span v-else-if="driverStatusAgg === 'all_running'" class="badge badge-ok">全部运行</span>
              <span v-else-if="driverStatusAgg === 'partial_issue'" class="badge badge-warn">部分异常</span>
              <span v-else-if="driverStatusAgg === 'all_stopped'" class="badge badge-err">全部停止</span>
              <span v-else class="badge badge-muted">混合</span>
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- Tab 2: 驱动列表 (支持 增/删/改/查/重试) -->
    <div v-else-if="activeTab === 'drivers'" class="panel">
      <div class="tab-toolbar">
        <div class="muted" style="font-size: 13px">
          共 {{ gateway.targets.length }} 个指派
        </div>
        <button class="ctrl ctrl-primary" @click="openAssignDialog()">
          <Plus :size="14" />
          指派新驱动
        </button>
      </div>

      <div v-if="gateway.targets.length === 0" class="center muted" style="padding: 40px">
        该网关暂无指派驱动，点击右上角「指派新驱动」开始
      </div>
      <table v-else class="t">
        <thead>
          <tr>
            <th class="col-idx">#</th>
            <th>驱动类型</th>
            <th title="管理员为本网关指派的目标版本（desired_version）">指派版本</th>
            <th>当前版本</th>
            <th>版本描述</th>
            <th>状态</th>
            <th>端口</th>
            <th>错误</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(t, i) in gateway.targets" :key="t.id">
            <td class="col-idx mono">{{ i + 1 }}</td>
            <td class="col-name mono">{{ t.driver_name }}</td>
            <td class="mono">{{ fmtVer(t.desired_version) }}</td>
            <td class="mono">{{ fmtVer(t.applied_version) }}</td>
            <td class="col-desc muted">{{ driverVersionDesc(t.desired_driver_id) || driverDesc(t.driver_name) || '—' }}</td>
            <td>
              <span class="status-dot" :class="driverStatusClass(t.status)"></span>
              {{ driverStatusLabel(t.status) }}
            </td>
            <td class="mono">{{ t.applied_spring_port || '—' }}</td>
            <td class="muted err-cell" :title="t.last_error || ''">{{ t.last_error || '—' }}</td>
            <td class="col-ops">
              <button class="ctrl ctrl-sm ctrl-ghost" @click="openAssignDialog(t)" title="切换版本">
                <GitBranch :size="12" />
                换版本
              </button>
              <button v-if="['failed','rolled_back','port_conflict'].includes(t.status)"
                      class="ctrl ctrl-sm ctrl-ghost" @click="retryTarget(t)" title="重新装机">
                <RotateCcw :size="12" />
                重试
              </button>
              <button class="ctrl ctrl-sm ctrl-danger" @click="unassignTarget(t)" title="取消指派">
                <Trash2 :size="12" />
                取消
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Tab 3/4/5: 占位 -->
    <div v-else-if="activeTab === 'alarms'" class="panel center muted" style="padding: 40px">
      告警 Tab 开发中 (将展示活跃告警 + 历史告警)
    </div>
    <div v-else-if="activeTab === 'commlog'" class="panel center muted" style="padding: 40px">
      通信日志 Tab 开发中 (将复用 CommLogPanel 组件，按本网关过滤)
    </div>
    <div v-else-if="activeTab === 'system'" class="panel center muted" style="padding: 40px">
      系统信息 Tab 开发中 (依赖 G-013 网关侧上报自身健康)
    </div>

    <!-- 指派/换版本弹窗 -->
    <div v-if="assignDialog.visible" class="dialog-mask" @click.self="assignDialog.visible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ assignDialog.mode === 'new' ? '指派新驱动' : `切换版本：${assignDialog.driverName}` }}</h3>
          <button class="dialog-close" @click="assignDialog.visible = false">
            <X :size="16" />
          </button>
        </div>
        <div class="dialog-body">
          <!-- 选驱动类型（仅新建时显示） -->
          <div v-if="assignDialog.mode === 'new'" class="field">
            <label>驱动类型 *</label>
            <select v-model="assignDialog.driverName" class="ctrl ctrl-full" @change="onDriverNameChange">
              <option :value="''">请选择驱动类型</option>
              <option v-for="name in driverNames" :key="name" :value="name">
                {{ name }}{{ driverDesc(name) ? ` — ${driverDesc(name)}` : '' }}
              </option>
            </select>
            <div v-if="assignDialog.driverName && existingTargetFor(assignDialog.driverName)" class="warn-tip">
              ⚠ 该网关已指派此驱动类型 (当前版本
              {{ existingTargetFor(assignDialog.driverName).desired_version }})，
              继续操作会替换为新选择的版本。
            </div>
          </div>

          <!-- 选版本（过滤后的可用版本；换版本模式下排除当前版本，新指派模式下排除已指派版本） -->
          <div class="field" v-if="assignDialog.driverName">
            <label>驱动版本 *</label>
            <div v-if="availableVersions.length === 0" class="muted-tip">
              {{ assignDialog.mode === 'switch'
                ? '当前驱动类型下无其他可切换版本，请先到「驱动仓库」上传新版本。'
                : '当前驱动类型下无可用版本。' }}
            </div>
            <select v-else v-model="assignDialog.driverId" class="ctrl ctrl-full">
              <option v-for="v in availableVersions" :key="v.id" :value="v.id">
                v{{ v.version }}
              </option>
            </select>
            <div v-if="selectedDriver && selectedDriver.spring_port" class="muted" style="font-size:11px;margin-top:4px">
              驱动内部端口: {{ selectedDriver.spring_port }}
            </div>
          </div>

          <!-- 所选版本的详情 -->
          <div v-if="selectedDriver" class="field">
            <label>版本详情</label>
            <div class="driver-detail">
              <div><span class="muted">描述：</span>{{ selectedDriver.description || '—' }}</div>
              <div><span class="muted">SHA256：</span><span class="mono" style="font-size: 11px">{{ (selectedDriver.sha256 || '').slice(0, 24) }}...</span></div>
              <div><span class="muted">文件大小：</span>{{ fmtSize(selectedDriver.file_size) }}</div>
              <div v-if="selectedDriver.device_models && selectedDriver.device_models.length">
                <span class="muted">适用设备：</span>{{ selectedDriver.device_models.join(', ') }}
              </div>
            </div>
          </div>
        </div>
        <div class="dialog-footer">
          <button class="ctrl ctrl-ghost" @click="assignDialog.visible = false">取消</button>
          <button class="ctrl ctrl-primary" :disabled="!canAssign" @click="submitAssign">
            {{ assignDialog.mode === 'new' ? '指派' : '切换版本' }}
          </button>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'
import { RotateCcw, Power, PowerOff, RefreshCw, Plus, X, GitBranch, Trash2 } from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

const route = useRoute()
const saId = computed(() => Number(route.params.id))

const loading = ref(true)
const gateway = ref(null)
const projects = ref([])
const allDrivers = ref([])  // 所有可选的驱动(从 /api/drivers 拉)
const activeTab = ref('basic')

const assignDialog = reactive({
  visible: false,
  mode: 'new',        // 'new' | 'switch'
  driverName: '',
  driverId: null,
})

const tabs = [
  { key: 'basic', label: '基本信息' },
  { key: 'drivers', label: '驱动' },
  { key: 'alarms', label: '告警', disabled: true },
  { key: 'commlog', label: '通信日志', disabled: true },
  { key: 'system', label: '系统信息', disabled: true },
]

const breadcrumbs = computed(() => [
  { label: 'NetFlex', to: '/' },
  { label: '网关管理' },
  { label: '网关列表', to: '/gateways' },
  { label: gateway.value?.name || `网关 #${saId.value}` },
])

async function reload() {
  loading.value = true
  try {
    const [edges, projs, drvRes] = await Promise.all([
      api.get('/api/edges'),
      api.get('/api/projects').catch(() => []),
      api.get('/api/drivers?page_size=500').catch(() => ({ items: [] })),
    ])
    const all = Array.isArray(edges) ? edges : (edges?.items || [])
    gateway.value = all.find(g => g.id === saId.value) || null
    projects.value = Array.isArray(projs) ? projs : (projs?.items || [])

    // /api/drivers 是按 name 聚合的, 不含 version 列表。扁平化: 对每个 name 拉 /api/drivers/name/:name/targets 得到各版本
    const aggRows = drvRes?.items || (Array.isArray(drvRes) ? drvRes : [])
    const nestedPromises = aggRows.map(row =>
      api.get(`/api/drivers/name/${encodeURIComponent(row.name)}/targets`)
         .catch(() => ({ versions: [] }))
    )
    const nested = await Promise.all(nestedPromises)
    const flat = []
    nested.forEach((res, i) => {
      (res.versions || []).forEach(v => {
        flat.push({
          id: v.id,
          name: aggRows[i].name,
          version: v.version,
          description: v.description,
          spring_port: aggRows[i].spring_port,
          device_models: aggRows[i].device_models || [],
          sha256: v.sha256,
          file_size: v.file_size,
        })
      })
    })
    allDrivers.value = flat
  } catch (e) {
    console.error('reload gateway failed', e)
    gateway.value = null
  } finally {
    loading.value = false
  }
}

async function toggleEnabled(enabled) {
  if (!gateway.value) return
  const action = enabled ? '启用' : '禁用'
  const msg = `确定要${action}网关 "${gateway.value.name}" 吗？` + (!enabled ? '\n禁用后云端会拒绝该网关的所有 API 请求。' : '')
  if (!confirm(msg)) return
  try {
    await api.patch(`/api/admin/service-accounts/${gateway.value.id}`, { enabled })
    await reload()
  } catch (e) {
    alert(`${action}失败：${e.message || '未知错误'}`)
  }
}

// 打开指派弹窗（新指派 or 换版本）
function openAssignDialog(target = null) {
  if (target) {
    // 换版本模式: 默认选第一个可用的其他版本
    assignDialog.mode = 'switch'
    assignDialog.driverName = target.driver_name
    assignDialog.driverId = null
    setTimeout(() => {
      const alts = availableVersions.value
      if (alts.length > 0) assignDialog.driverId = alts[0].id
    }, 0)
  } else {
    // 新指派模式
    assignDialog.mode = 'new'
    assignDialog.driverName = ''
    assignDialog.driverId = null
  }
  assignDialog.visible = true
}

function onDriverNameChange() {
  // 选新类型时,自动选择第一个可用版本（去掉"请选择版本"占位）
  setTimeout(() => {
    const alts = availableVersions.value
    assignDialog.driverId = alts.length > 0 ? alts[0].id : null
  }, 0)
}

// 所有驱动类型（name 唯一）
const driverNames = computed(() => {
  const s = new Set()
  allDrivers.value.forEach(d => s.add(d.name))
  return [...s].sort()
})

// 某类型下的所有版本
function versionsForName(name) {
  return allDrivers.value
    .filter(d => d.name === name)
    .sort((a, b) => b.version.localeCompare(a.version))
}

// 某类型的描述（来自 drivers.description，作为兜底）
function driverDesc(name) {
  const d = allDrivers.value.find(x => x.name === name)
  return d?.description || null
}

// 某具体版本的描述（用于列表中"版本描述"列）
function driverVersionDesc(driverId) {
  const d = allDrivers.value.find(x => x.id === driverId)
  return d?.description || null
}

// 该网关已有的同 name 指派
function existingTargetFor(name) {
  if (!gateway.value) return null
  return gateway.value.targets.find(t => t.driver_name === name)
}

// 根据模式过滤可用版本
// - 换版本模式: 排除当前指派的版本（换到其他版本）
// - 新指派模式: 若已有同类型指派，排除该已指派的版本（避免重复指派同版本）
const availableVersions = computed(() => {
  if (!assignDialog.driverName) return []
  const all = versionsForName(assignDialog.driverName)
  const existing = existingTargetFor(assignDialog.driverName)
  const excludeId = existing?.desired_driver_id
  return all.filter(v => v.id !== excludeId)
})

// 当前选中的驱动版本详情
const selectedDriver = computed(() => {
  if (!assignDialog.driverId) return null
  return allDrivers.value.find(d => d.id === assignDialog.driverId)
})

const canAssign = computed(() => assignDialog.driverName && assignDialog.driverId)

async function submitAssign() {
  if (!canAssign.value) return
  const name = assignDialog.driverName
  const drvId = assignDialog.driverId
  try {
    await api.put(`/api/edges/${saId.value}/targets/${encodeURIComponent(name)}`, {
      desired_driver_id: drvId,
    })
    assignDialog.visible = false
    await reload()
  } catch (e) {
    alert(`操作失败：${e.message || '未知错误'}`)
  }
}

async function retryTarget(t) {
  try {
    await api.post(`/api/edges/${saId.value}/targets/${encodeURIComponent(t.driver_name)}/retry`)
    await reload()
  } catch (e) {
    alert(`重试失败：${e.message || '未知错误'}`)
  }
}

async function unassignTarget(t) {
  if (!confirm(`确定取消指派驱动 "${t.driver_name}" 吗？\n网关下次同步时会自动停止并卸载该驱动。`)) return
  try {
    await api.delete(`/api/edges/${saId.value}/targets/${encodeURIComponent(t.driver_name)}`)
    await reload()
  } catch (e) {
    alert(`取消指派失败：${e.message || '未知错误'}`)
  }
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

function fmtVer(v) {
  if (!v) return '—'
  return v.startsWith('v') ? v : `v${v}`
}

function fmtSize(bytes) {
  if (!bytes) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

function isBridgeIp(ip) {
  if (!ip) return false
  return /^172\.(1[6-9]|2[0-9]|3[01])\./.test(ip)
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

function driverStatusLabel(s) {
  return {
    pending: '待装',
    installed: '已安装',
    running: '运行中',
    active: '运行中',
    starting: '启动中',
    downloading: '下载中',
    installing: '安装中',
    failed: '失败',
    port_conflict: '端口冲突',
    rolled_back: '已回滚',
    stopped: '已停用',
  }[s] || s
}

function driverStatusClass(s) {
  if (['running', 'active', 'installed'].includes(s)) return 'ok'
  if (['failed', 'port_conflict', 'rolled_back'].includes(s)) return 'err'
  if (['pending', 'starting', 'downloading', 'installing'].includes(s)) return 'warn'
  return 'muted'
}

const driverStatusAgg = computed(() => {
  if (!gateway.value || gateway.value.targets.length === 0) return 'none'
  const ts = gateway.value.targets
  const running = ts.filter(t => ['running', 'active'].includes(t.status)).length
  const stopped = ts.filter(t => ['stopped'].includes(t.status)).length
  const issue = ts.filter(t => ['failed', 'port_conflict', 'rolled_back'].includes(t.status)).length
  if (running === ts.length) return 'all_running'
  if (stopped === ts.length) return 'all_stopped'
  if (issue > 0) return 'partial_issue'
  return 'mixed'
})

onMounted(reload)
</script>

<style scoped>
.header-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 0 8px 0;
  border-bottom: 1px solid var(--border);
  gap: 12px;
  flex-wrap: wrap;
}
.header-main {
  display: flex;
  align-items: center;
  gap: 12px;
}
.h-title {
  font-size: 18px;
  font-weight: 600;
  margin: 0;
  color: var(--text);
}
.status-text {
  font-size: 13px;
  color: var(--text-2);
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.tabs-bar {
  display: flex;
  gap: 0;
  border-bottom: 1px solid var(--border);
  margin-top: 8px;
}
.tab {
  padding: 10px 16px;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  color: var(--text-2);
  font-size: 13px;
  font-weight: 500;
  user-select: none;
}
.tab:hover { color: var(--text); }
.tab.active {
  color: var(--text);
  border-bottom-color: var(--accent);
}
.tab-sub { font-size: 12px; }

.panel { padding: 20px; }

.tab-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.info-section { margin-bottom: 24px; }
.section-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--text);
  margin: 0 0 12px 0;
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border);
}
.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px 24px;
}
.info-item {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
  min-height: 28px;
}
.info-label {
  color: var(--text-3);
  min-width: 100px;
  flex-shrink: 0;
  font-weight: 400;
}
.info-value {
  color: var(--text);
  font-weight: 500;
  word-break: break-all;
}

.t {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}
.t thead th {
  background: var(--surface);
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
.t tbody tr:hover { background: var(--surface); }
.col-idx { width: 48px; color: var(--text-3); }
.col-name { font-weight: 500; }
.col-desc { max-width: 200px; }
.col-ops { white-space: nowrap; }
.col-ops .ctrl { margin-right: 4px; }

.muted { color: var(--text-3); }
.center { text-align: center; }
.mono { font-family: monospace; }
.err-cell { max-width: 240px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; cursor: help; }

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
.ctrl-danger {
  color: #dc2626;
}
.ctrl-danger:hover:not(:disabled) {
  background: rgba(239, 68, 68, 0.08);
  border-color: #ef4444;
}

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.4);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--bg);
  border-radius: 8px;
  width: 560px;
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
.warn-tip {
  margin-top: 6px;
  padding: 8px 10px;
  background: rgba(245, 158, 11, 0.08);
  border: 1px solid rgba(245, 158, 11, 0.3);
  border-radius: 4px;
  font-size: 12px;
  color: #d97706;
}
.muted-tip {
  padding: 10px 12px;
  background: var(--surface);
  border-radius: 4px;
  font-size: 12px;
  color: var(--text-3);
  line-height: 1.6;
}
.driver-detail {
  background: var(--surface);
  padding: 10px 12px;
  border-radius: 4px;
  font-size: 12px;
  line-height: 1.8;
}
</style>
