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
          <button class="ctrl ctrl-ghost" :disabled="restarting"
                  @click="restartGateway" title="远程重启网关容器">
            <RefreshCw :size="14" :class="{ spinning: restarting }" />
            {{ restarting ? '重启中…' : '重启网关' }}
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

    <!-- 配对码面板: 仅 pending 态显示 -->
    <div v-else-if="isPending" class="pc-panel" :class="{ 'pc-expired': pcExpired }">
      <div class="pc-head">
        <span class="badge" :class="pcExpired ? 'badge-err' : 'badge-warn'">
          {{ pcExpired ? '配对码已过期' : '等待配对' }}
        </span>
        <span class="pc-meta">
          <template v-if="!pcExpired">剩余 <strong class="num">{{ pcCountdown }}</strong></template>
          <template v-else>请点下方"刷新配对码"生成新码</template>
        </span>
      </div>
      <div class="pc-body">
        <div class="pc-code-box">
          <div class="pc-code-label">配对码</div>
          <div class="pc-code-value" :class="{ 'pc-code-dim': pcExpired }">{{ pairingCode.code }}</div>
          <div class="pc-actions">
            <button v-if="!pcExpired" class="ctrl ctrl-primary" @click="copyPairingCode">
              <Copy :size="14" /> {{ copied ? '已复制' : '复制' }}
            </button>
            <button class="ctrl ctrl-ghost" @click="regeneratePairing" :disabled="regenerating">
              <RefreshCw :size="14" /> {{ regenerating ? '刷新中…' : '刷新配对码' }}
            </button>
          </div>
        </div>
        <div class="pc-instructions">
          <h4>现场配对步骤</h4>
          <ol>
            <li>在网关机上执行 <code>./install.sh</code>(Linux) 或 <code>.\install.ps1</code>(Windows)</li>
            <li>脚本提示"配对码?"时,输入上方 8 位短码</li>
            <li>脚本自动换取 API Key 并写入 <code>.env</code>, 网关启动即完成注册</li>
          </ol>
          <p class="hint-sm">⚠ 配对码只能兑换一次,过期或已发错可点"刷新配对码"生成新码。</p>
        </div>
      </div>
    </div>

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
            <span class="info-label">
              运行状态
              <GatewayStatusHelp :thresholds="thresholds" :show-pending="!!pairingCode" />
            </span>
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
      <table v-data-table="'gateway-detail'" v-else class="t">
        <thead>
          <tr>
            <th class="col-idx">#</th>
            <th>类型</th>
            <th>驱动</th>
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
            <td>{{ t.type_name || '—' }}</td>
            <td class="col-name">{{ t.driver_display_name || t.driver_name }}</td>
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
              <!-- 运行控制 -->
              <button v-if="['stopped','failed','rolled_back','port_conflict'].includes(t.status)"
                      class="ctrl ctrl-sm ctrl-ghost" @click="driverAction(t, 'start')"
                      :disabled="actingTarget === t.id" title="启动">
                <Play :size="12" /> 启动
              </button>
              <button v-if="['running','active','installed'].includes(t.status)"
                      class="ctrl ctrl-sm ctrl-ghost" @click="driverAction(t, 'stop')"
                      :disabled="actingTarget === t.id" title="停止">
                <Square :size="12" /> 停止
              </button>
              <button class="ctrl ctrl-sm ctrl-ghost" @click="driverAction(t, 'restart')"
                      :disabled="actingTarget === t.id" title="重启">
                <RefreshCw :size="12" /> 重启
              </button>
              <!-- 版本操作 -->
              <button class="ctrl ctrl-sm ctrl-ghost" @click="openAssignDialog(t)" title="切换版本">
                <GitBranch :size="12" /> 换版本
              </button>
              <button v-if="['failed','rolled_back','port_conflict'].includes(t.status)"
                      class="ctrl ctrl-sm ctrl-ghost" @click="retryTarget(t)" title="重新装机">
                <RotateCcw :size="12" /> 重试
              </button>
              <button class="ctrl ctrl-sm ctrl-warn" @click="unassignTarget(t)"
                      title="暂停 (保留指派历史, 可后续重新激活)">
                <PauseCircle :size="12" /> 暂停
              </button>
            </td>
          </tr>
        </tbody>
      </table>

      <!-- G-020 阶 2: 已停用历史 (含 staged 草稿 + 暂停的版本) -->
      <div v-if="historyTargets.length > 0" class="history-section">
        <button class="history-toggle" @click="historyExpanded = !historyExpanded">
          <ChevronDown v-if="historyExpanded" :size="14" />
          <ChevronRight v-else :size="14" />
          <span>已停用历史</span>
          <span class="history-count">({{ historyTargets.length }})</span>
        </button>
        <table v-if="historyExpanded" class="t history-table">
          <thead>
            <tr>
              <th class="col-idx">#</th>
              <th>类型</th>
              <th>驱动</th>
              <th>版本</th>
              <th>状态</th>
              <th>停用时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(h, i) in historyTargets" :key="h.id" class="history-row">
              <td class="col-idx mono">{{ i + 1 }}</td>
              <td>{{ h.type_name }}</td>
              <td class="col-name">{{ h.driver_name }}</td>
              <td class="mono">{{ fmtVer(h.version) }}</td>
              <td>
                <span v-if="h.status === 'staged'" class="badge badge-muted">草稿</span>
                <span v-else class="badge badge-muted">已停用</span>
              </td>
              <td class="muted">{{ fmtTime(h.deactivated_at) || (h.status === 'staged' ? '从未启用' : '—') }}</td>
              <td class="col-ops">
                <button class="ctrl ctrl-sm ctrl-primary" @click="activateHistory(h)" title="激活此版本">
                  <Zap :size="12" /> 激活
                </button>
                <button class="ctrl ctrl-sm ctrl-danger" @click="removeHistory(h)" title="永久删除此指派记录">
                  <Trash2 :size="12" /> 删除
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Tab: 通信日志 -->
    <div v-else-if="activeTab === 'commlog'" class="panel panel-fill">
      <div class="commlog-toolbar">
        <label style="font-size:13px; color:var(--text-2)">选择驱动:</label>
        <select v-model="logDriverName" class="ctrl" style="min-width:220px">
          <option v-if="!gateway?.targets?.length" :value="''">该网关暂无指派驱动</option>
          <option v-for="t in (gateway?.targets || [])" :key="t.id" :value="t.driver_name">
            {{ t.type_name }} · {{ t.driver_display_name || t.driver_name }}
          </option>
          <!-- G-024 S4.4: 网关全局选项 — 不关联具体设备的网关 ↔ 平台流量
               (心跳/sync/陌生访问 push 等). 后端按 driver_name=__gateway_global__ 特殊值
               过滤 device_id IS NULL 的记录 -->
          <option :value="'__gateway_global__'" v-if="gateway?.targets?.length">
            网关全局 (心跳 / sync / 陌生访问)
          </option>
        </select>
      </div>
      <div class="commlog-body">
        <CommLogPanel v-if="logDriverName && saId" :edge-sa-id="saId" :driver-name="logDriverName" />
        <div v-else class="muted" style="padding:24px; text-align:center">
          请选择驱动查看通信日志。
        </div>
      </div>
    </div>

    <!-- 指派/换版本弹窗 (三级: 类型 → 驱动 → 版本) -->
    <div v-if="assignDialog.visible" class="dialog-mask" @click.self="assignDialog.visible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ assignDialog.mode === 'new'
            ? '指派新驱动'
            : `切换版本：${assignDialog.typeName} · ${assignDialog.driverDisplayName}` }}</h3>
          <button class="dialog-close" @click="assignDialog.visible = false">
            <X :size="16" />
          </button>
        </div>
        <div class="dialog-body">
          <!-- ① 驱动类型 -->
          <div v-if="assignDialog.mode === 'new'" class="field">
            <label>① 驱动类型 *</label>
            <select v-model="assignDialog.typeId" class="ctrl ctrl-full" @change="onTypeChange">
              <option :value="null">请选择驱动类型</option>
              <option v-for="t in availableTypes" :key="t.id" :value="t.id">{{ t.name }}</option>
            </select>
          </div>

          <!-- switch 模式: 类型/驱动只读展示 -->
          <div v-if="assignDialog.mode === 'switch'" class="field readonly-line">
            <label>类型 / 驱动</label>
            <div class="mono">{{ assignDialog.typeName }} · {{ assignDialog.driverDisplayName }}</div>
          </div>

          <!-- ② 驱动 (仅 new 模式;选了类型才出现) -->
          <div v-if="assignDialog.mode === 'new' && assignDialog.typeId" class="field">
            <label>② 驱动 *</label>
            <select v-model="assignDialog.driverId" class="ctrl ctrl-full" @change="onDriverChange">
              <option :value="null">请选择驱动</option>
              <option v-for="d in availableDriversForType" :key="d.id" :value="d.id">{{ d.name }}</option>
            </select>
            <div v-if="assignDialog.driverId && existingTargetForDriver(assignDialog.driverId)"
                 class="warn-tip">
              ⚠ 该网关已指派此驱动 (当前版本
              v{{ fmtVer(existingTargetForDriver(assignDialog.driverId).desired_version) }}),
              继续会替换为新选择的版本。
            </div>
          </div>

          <!-- ③ 版本 -->
          <div class="field" v-if="assignDialog.driverId">
            <label>③ 驱动版本 *</label>
            <div v-if="assignableVersions.length === 0" class="muted-tip">
              {{ assignDialog.mode === 'switch'
                ? '当前驱动下无其他可切换版本,请先到「驱动仓库」上传新版本。'
                : '当前驱动下无可用版本。' }}
            </div>
            <select v-else v-model="assignDialog.versionId" class="ctrl ctrl-full">
              <option v-for="v in assignableVersions" :key="v.id" :value="v.id">
                v{{ fmtVer(v.version) }}{{ v.description ? ` — ${v.description}` : '' }}
              </option>
            </select>
          </div>

          <!-- 所选版本详情 -->
          <div v-if="selectedVersion" class="field">
            <label>版本详情</label>
            <div class="driver-detail">
              <div><span class="muted">Spring 端口:</span> {{ selectedVersion.spring_port || '—' }}</div>
              <div><span class="muted">描述:</span> {{ selectedVersion.description || '—' }}</div>
              <div><span class="muted">SHA256:</span>
                <span class="mono" style="font-size: 11px">{{ (selectedVersion.sha256 || '').slice(0, 24) }}...</span>
              </div>
              <div><span class="muted">文件大小:</span> {{ fmtSize(selectedVersion.file_size) }}</div>
              <div v-if="selectedVersion.device_models && selectedVersion.device_models.length">
                <span class="muted">适用设备:</span> {{ selectedVersion.device_models.join(', ') }}
              </div>
            </div>
          </div>

          <!-- G-020 阶 2: 立即启用开关 -->
          <div class="field activate-toggle">
            <label class="checkbox-line">
              <input type="checkbox" v-model="assignActivateNow" />
              <span class="checkbox-text">
                立即启用
                <span class="muted-tip-inline">
                  {{ assignActivateNow
                    ? '勾选: 提交后立即生效, 旧版本自动暂停'
                    : '不勾选: 仅存为草稿, 不影响当前运行的驱动 (可后续在历史区激活)' }}
                </span>
              </span>
            </label>
          </div>
        </div>
        <div class="dialog-footer">
          <button class="ctrl ctrl-ghost" @click="assignDialog.visible = false">取消</button>
          <button class="ctrl ctrl-primary" :disabled="!canAssign" @click="submitAssign">
            {{ assignDialog.mode === 'new'
              ? (assignActivateNow ? '指派并启用' : '仅指派 (草稿)')
              : (assignActivateNow ? '切换版本' : '加入草稿') }}
          </button>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '../api'
import { RotateCcw, Power, PowerOff, RefreshCw, Plus, X, GitBranch, Trash2, Copy, Play, Square, PauseCircle, ChevronDown, ChevronRight, Zap } from 'lucide-vue-next'
import { gatewayRuntimeStatus, gatewayStatusLabel, gatewayStatusClass } from '../utils/gatewayStatus'
import GatewayStatusHelp from '../components/GatewayStatusHelp.vue'
import CommLogPanel from '../components/CommLogPanel.vue'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

const route = useRoute()
const saId = computed(() => Number(route.params.id))

const loading = ref(true)
const gateway = ref(null)
const projects = ref([])
const allDrivers = ref([])  // 所有可选的驱动(从 /api/drivers 拉)
// G-020 阶 2: 槽位历史 — { [type_id]: HistoryTarget[] } (过滤掉 is_active 那行)
const historyByType = ref({})
const historyExpanded = ref(false)
// G-020 阶 2: 指派弹窗"立即启用"开关 (默认勾选 = 现有行为, 不勾创建 staged 草稿)
const assignActivateNow = ref(true)
const pairingCode = ref(null)  // 若为 pending 态 SA, 这里存活动/过期的配对码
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

// 每秒心跳驱动倒计时
const clockNow = ref(Date.now())
setInterval(() => { clockNow.value = Date.now() }, 1000)

function parseTimeUtcLocal(s) {
  if (!s) return null
  const hasTz = /[zZ]|[+-]\d{2}:?\d{2}$/.test(s)
  return new Date(hasTz ? s : s + 'Z')
}

const isPending = computed(() => !!pairingCode.value)
const pcExpired = computed(() => {
  if (!pairingCode.value) return false
  const exp = parseTimeUtcLocal(pairingCode.value.expires_at)?.getTime() || 0
  return exp < clockNow.value
})
const pcCountdown = computed(() => {
  if (!pairingCode.value) return '—'
  const exp = parseTimeUtcLocal(pairingCode.value.expires_at)?.getTime() || 0
  const left = Math.max(0, Math.floor((exp - clockNow.value) / 1000))
  const m = Math.floor(left / 60), s = left % 60
  return `${m}:${String(s).padStart(2, '0')}`
})

const copied = ref(false)
async function copyPairingCode() {
  try {
    await navigator.clipboard.writeText(pairingCode.value.code)
    copied.value = true
    setTimeout(() => { copied.value = false }, 1500)
  } catch (e) { alert('复制失败,请手动复制: ' + pairingCode.value.code) }
}

const restarting = ref(false)
async function restartGateway() {
  if (!gateway.value) return
  if (!confirm(`确定重启网关 "${gateway.value.name}"?\n\n` +
               '容器会退出并由 Docker 自动拉起,' +
               '过程中该网关短暂离线 (通常 5-15 秒)。\n' +
               '所有已装驱动会被 driver_sync 重新校验后重新启动。')) return
  restarting.value = true
  try {
    await api.post(`/api/edges/${saId.value}/ops/restart`, {})
    // 给容器足够时间重启再重新加载状态
    setTimeout(reload, 8000)
  } catch (e) {
    alert('重启失败: ' + (e.message || '未知错误'))
  } finally {
    // 按钮锁 15 秒, 防止连点
    setTimeout(() => { restarting.value = false }, 15000)
  }
}

const regenerating = ref(false)
async function regeneratePairing() {
  if (!confirm('确定刷新配对码?\n旧配对码将立即作废,需把新的短码告诉现场操作员。')) return
  regenerating.value = true
  try {
    const r = await api.post(`/api/admin/service-accounts/${saId.value}/regenerate-pairing`, {})
    pairingCode.value = r
  } catch (e) {
    alert('刷新失败: ' + (e.message || '未知错误'))
  } finally {
    regenerating.value = false
  }
}
const activeTab = ref('basic')

const assignDialog = reactive({
  visible: false,
  mode: 'new',        // 'new' | 'switch'
  typeId: null,
  typeName: '',
  typeSlug: '',       // 兼容旧 PUT /api/edges/:sa/targets/:slug 路径参数
  driverId: null,
  driverDisplayName: '',
  versionId: null,
})

const tabs = [
  { key: 'basic', label: '基本信息' },
  { key: 'drivers', label: '驱动' },
  { key: 'commlog', label: '通信日志' },
]

// 通信日志 Tab 的驱动选择 (默认选第一个 target 的 driver_name)
const logDriverName = ref('')
watch(() => gateway.value?.targets, (ts) => {
  if (!logDriverName.value && ts && ts.length > 0) {
    logDriverName.value = ts[0].driver_name
  }
}, { immediate: true })

const breadcrumbs = computed(() => [
  { label: 'NetFlex', to: '/' },
  { label: '网关管理' },
  { label: '网关列表', to: '/gateways' },
  { label: gateway.value?.name || `网关 #${saId.value}` },
])

async function reload(silent = false) {
  if (!silent) loading.value = true
  try {
    const [edges, projs, drvRes, pairing] = await Promise.all([
      api.get('/api/edges'),
      api.get('/api/projects').catch(() => []),
      api.get('/api/drivers?page_size=500').catch(() => ({ items: [] })),
      api.get(`/api/admin/service-accounts/${saId.value}/pairing-code`).catch(() => null),
    ])
    const all = Array.isArray(edges) ? edges : (edges?.items || [])
    gateway.value = all.find(g => g.id === saId.value) || null
    projects.value = Array.isArray(projs) ? projs : (projs?.items || [])
    pairingCode.value = pairing && !pairing.error ? pairing : null

    // /api/drivers 按 driver 聚合 (type→driver), 每个 aggRow 一个 driver_id
    // 按 driver_id 拉各自的版本列表,避免同类型下多个 driver 相互污染
    const aggRows = drvRes?.items || (Array.isArray(drvRes) ? drvRes : [])
    const nestedPromises = aggRows.map(row =>
      row.driver_id
        ? api.get(`/api/drivers/by-id/${row.driver_id}/versions`)
             .catch(() => ({ versions: [] }))
        : Promise.resolve({ versions: [] })
    )
    const nested = await Promise.all(nestedPromises)
    const flat = []
    nested.forEach((res, i) => {
      const row = aggRows[i]
      ;(res.versions || []).forEach(v => {
        flat.push({
          id: v.id,                         // version_id, 指派 API body 作 desired_driver_id
          name: row.type_slug,               // 槽位 slug, 兼容旧后端 PUT/DELETE 路径参数
          driver_id: row.driver_id,
          driver_display_name: row.name,
          type_id: row.type_id,
          type_name: row.type_name,
          version: v.version,
          description: v.description,
          spring_port: row.spring_port || v.spring_port,
          device_models: row.device_models || [],
          sha256: v.sha256,
          file_size: v.file_size,
        })
      })
    })
    allDrivers.value = flat

    // G-020 阶 2: 拉每个驱动类型的 slot history (含 staged / 已停用)
    // type_id 来源: active targets + allDrivers 涵盖该网关曾经/可能指派的所有类型
    const typeIds = new Set()
    ;(gateway.value?.targets || []).forEach(t => typeIds.add(t.type_id))
    flat.forEach(d => typeIds.add(d.type_id))
    const histPromises = Array.from(typeIds).map(typeId =>
      api.get(`/api/edges/${saId.value}/slots/${typeId}/history`)
         .catch(() => ({ items: [] }))
         .then(res => ({ typeId, items: res?.items || [] }))
    )
    const histResults = await Promise.all(histPromises)
    const byType = {}
    histResults.forEach(({ typeId, items }) => {
      // 过滤 is_active 的行 (那条已经在 gateway.targets 里, 别重复)
      byType[typeId] = items.filter(t => !t.is_active)
    })
    historyByType.value = byType
  } catch (e) {
    console.error('reload gateway failed', e)
    gateway.value = null
  } finally {
    if (!silent) loading.value = false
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

// 打开指派弹窗 (new 模式从空开始; switch 模式锁定 type+driver 换版本)
function openAssignDialog(target = null) {
  assignActivateNow.value = true   // G-020 阶 2: 每次打开默认勾选"立即启用"
  if (target) {
    assignDialog.mode = 'switch'
    assignDialog.typeId = target.type_id
    assignDialog.typeName = target.type_name
    assignDialog.typeSlug = target.driver_name   // 当前模型里 target.driver_name = type.slug
    assignDialog.driverId = target.driver_id
    assignDialog.driverDisplayName = target.driver_display_name
    assignDialog.versionId = null
    setTimeout(() => {
      const alts = assignableVersions.value
      if (alts.length > 0) assignDialog.versionId = alts[0].id
    }, 0)
  } else {
    assignDialog.mode = 'new'
    assignDialog.typeId = null
    assignDialog.typeName = ''
    assignDialog.typeSlug = ''
    assignDialog.driverId = null
    assignDialog.driverDisplayName = ''
    assignDialog.versionId = null
  }
  assignDialog.visible = true
}

function onTypeChange() {
  assignDialog.driverId = null
  assignDialog.driverDisplayName = ''
  assignDialog.versionId = null
  const t = availableTypes.value.find(x => x.id === assignDialog.typeId)
  assignDialog.typeName = t?.name || ''
  assignDialog.typeSlug = t?.slug || ''
}

function onDriverChange() {
  const d = availableDriversForType.value.find(x => x.id === assignDialog.driverId)
  assignDialog.driverDisplayName = d?.name || ''
  // 自动选第一个可用版本
  setTimeout(() => {
    const alts = assignableVersions.value
    assignDialog.versionId = alts.length > 0 ? alts[0].id : null
  }, 0)
}

// 所有驱动类型 (从 allDrivers 去重)
const availableTypes = computed(() => {
  const m = new Map()
  allDrivers.value.forEach(d => {
    if (d.type_id && !m.has(d.type_id)) {
      m.set(d.type_id, { id: d.type_id, name: d.type_name, slug: d.name })
    }
  })
  return [...m.values()].sort((a, b) => (a.name || '').localeCompare(b.name || ''))
})

// 选定类型下的驱动 (去重)
const availableDriversForType = computed(() => {
  if (!assignDialog.typeId) return []
  const m = new Map()
  allDrivers.value
    .filter(d => d.type_id === assignDialog.typeId)
    .forEach(d => {
      if (d.driver_id && !m.has(d.driver_id)) {
        m.set(d.driver_id, { id: d.driver_id, name: d.driver_display_name })
      }
    })
  return [...m.values()].sort((a, b) => (a.name || '').localeCompare(b.name || ''))
})

// 选定驱动下的可用版本 (按版本倒序;switch 模式排除当前 active 版本)
const assignableVersions = computed(() => {
  if (!assignDialog.driverId) return []
  const list = allDrivers.value
    .filter(d => d.driver_id === assignDialog.driverId)
    .sort((a, b) => (b.version || '').localeCompare(a.version || ''))
  if (assignDialog.mode === 'switch') {
    const current = gateway.value?.targets.find(t => t.driver_id === assignDialog.driverId)
    return list.filter(v => v.id !== current?.version_id && v.id !== current?.desired_driver_id)
  }
  return list
})

// 当前选中的版本详情
const selectedVersion = computed(() => {
  if (!assignDialog.versionId) return null
  return allDrivers.value.find(d => d.id === assignDialog.versionId)
})

// 某驱动的描述 (用于列表的 desc 列兜底)
function driverDesc(name) {
  const d = allDrivers.value.find(x => x.name === name)
  return d?.description || null
}
function driverVersionDesc(versionId) {
  const d = allDrivers.value.find(x => x.id === versionId)
  return d?.description || null
}

// 该网关下是否已对此 driver_id 有 active 指派
function existingTargetForDriver(driverId) {
  if (!gateway.value) return null
  return gateway.value.targets.find(t => t.driver_id === driverId)
}

const canAssign = computed(() =>
  assignDialog.typeId && assignDialog.driverId && assignDialog.versionId
)

async function submitAssign() {
  if (!canAssign.value) return
  try {
    if (assignActivateNow.value) {
      // G-020 阶 2: 立即启用 = 现有 PUT 兼容层 (旧 active 自动 deactivate, 新行 active)
      const slug = assignDialog.typeSlug
      await api.put(`/api/edges/${saId.value}/targets/${encodeURIComponent(slug)}`, {
        desired_driver_id: assignDialog.versionId,
        driver_id: assignDialog.driverId,
      })
    } else {
      // G-020 阶 2: 仅指派 (staged 草稿) = slot_assign + activate=false
      await api.post(`/api/edges/${saId.value}/slots/${assignDialog.typeId}/assign`, {
        driver_id: assignDialog.driverId,
        version_id: assignDialog.versionId,
        activate: false,
      })
    }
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

const actingTarget = ref(null)  // 正在执行 start/stop/restart 的 target id
async function driverAction(t, action) {
  const labels = { start: '启动', stop: '停止', restart: '重启' }
  const label = labels[action] || action
  if (action === 'stop' && !confirm(`确定停止 "${t.driver_display_name || t.driver_name}" 吗？`)) return
  actingTarget.value = t.id
  try {
    const r = await api.post(
      `/api/edges/${saId.value}/targets/${encodeURIComponent(t.driver_name)}/${action}`,
      {},
    )
    // 边缘返回 status 会被云端写入 DB; 刷一下 reload
    await reload()
  } catch (e) {
    alert(`${label}失败：${e.message || '未知错误'}`)
  } finally {
    actingTarget.value = null
  }
}

async function unassignTarget(t) {
  // G-020 阶 2: "取消" → "暂停", 语义保留为 deactivate (不删历史)
  const msg = `确定要暂停驱动「${t.driver_display_name || t.driver_name}」吗？\n\n暂停后：\n• 该版本指派关系保留在历史中，可随时重新激活\n• 边缘网关将在下次同步时停止该驱动 JVM\n• 该槽位变为「未指派」状态`
  if (!confirm(msg)) return
  try {
    await api.delete(`/api/edges/${saId.value}/targets/${encodeURIComponent(t.driver_name)}`)
    await reload()
  } catch (e) {
    alert(`暂停失败：${e.message || '未知错误'}`)
  }
}

// G-020 阶 2: 历史区相关
const typeIdToName = computed(() => {
  const map = {}
  allDrivers.value.forEach(d => { map[d.type_id] = d.type_name })
  return map
})

const historyTargets = computed(() => {
  const all = []
  Object.entries(historyByType.value).forEach(([typeId, items]) => {
    items.forEach(t => {
      all.push({
        ...t,
        type_id: Number(typeId),
        type_name: typeIdToName.value[Number(typeId)] || '—',
      })
    })
  })
  return all.sort((a, b) => {
    const ta = a.deactivated_at ? new Date(a.deactivated_at).getTime() : 0
    const tb = b.deactivated_at ? new Date(b.deactivated_at).getTime() : 0
    return tb - ta
  })
})

async function activateHistory(t) {
  try {
    await api.post(`/api/edges/${saId.value}/slots/${t.type_id}/activate/${t.id}`)
    await reload()
  } catch (e) {
    alert(`激活失败：${e.message || '未知错误'}`)
  }
}

async function removeHistory(t) {
  if (!confirm(`确定要永久删除指派记录「${t.driver_name} ${fmtVer(t.version)}」吗？\n\n删除后:\n• 该指派记录从历史中消失 (软删, 不可在 UI 恢复)\n• 若该版本驱动文件还要用, 可重新「指派新驱动」`)) return
  try {
    await api.delete(`/api/edges/${saId.value}/slots/${t.type_id}/targets/${t.id}`)
    await reload()
  } catch (e) {
    alert(`删除失败：${e.message || '未知错误'}`)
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
  return gatewayRuntimeStatus(g?.last_used_at, thresholds, { pendingPairing: !!pairingCode.value }, clockNow.value)
}

const statusLabel = gatewayStatusLabel
const statusClass = gatewayStatusClass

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

let pollTimer = null
onMounted(() => {
  loadThresholds()
  reload()
  pollTimer = setInterval(() => reload(true), 3000)
})
onUnmounted(() => { if (pollTimer) clearInterval(pollTimer) })
</script>

<style scoped>
/* ═══ 配对码面板 ═══ */
.pc-panel {
  background: linear-gradient(135deg, #eef2ff 0%, #fdf4ff 100%);
  border: 1px solid #c7d2fe;
  border-radius: var(--radius-md);
  padding: 16px 20px;
  margin-bottom: 16px;
}
.pc-panel.pc-expired {
  background: var(--danger-bg);
  border-color: var(--danger);
}
.pc-head {
  display: flex; align-items: center; gap: 12px; margin-bottom: 12px;
}
.pc-meta { font-size: 13px; color: var(--text-2); }
.pc-meta .num { color: #312e81; font-size: 15px; font-family: var(--font-num); }
.pc-expired .pc-meta, .pc-expired .pc-meta .num { color: var(--danger); }

.pc-body { display: flex; gap: 20px; align-items: flex-start; flex-wrap: wrap; }
.pc-code-box {
  flex: 0 0 auto;
  background: rgba(255,255,255,0.7); padding: 16px 20px;
  border-radius: var(--radius-sm); text-align: center; min-width: 260px;
}
.pc-code-label { font-size: 11px; color: #6366f1; letter-spacing: 1px; margin-bottom: 6px; }
.pc-code-value {
  font-family: var(--font-num); font-size: 28px; font-weight: 700;
  letter-spacing: 4px; color: #312e81; margin-bottom: 12px; user-select: all;
}
.pc-code-value.pc-code-dim { color: var(--text-3); text-decoration: line-through; }
.pc-actions { display: flex; gap: 6px; justify-content: center; }

.pc-instructions { flex: 1; min-width: 280px; }
.pc-instructions h4 { font-size: 13px; font-weight: 600; margin: 0 0 6px; color: var(--text-2); }
.pc-instructions ol { margin: 0 0 6px 20px; padding: 0; font-size: 13px; line-height: 1.7; color: var(--text-2); }
.pc-instructions code {
  padding: 1px 5px; background: rgba(255,255,255,0.6);
  border: 1px solid var(--border-light); border-radius: 3px;
  font-family: var(--font-num); font-size: 12px;
}
.pc-instructions .hint-sm { font-size: 12px; color: var(--text-3); margin: 0; }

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

.spinning { animation: spin 1s linear infinite; }
@keyframes spin { from { transform: rotate(0) } to { transform: rotate(360deg) } }

/* 通信日志 Tab 占满剩余高度 */
.panel.panel-fill {
  padding: 0;
  display: flex; flex-direction: column;
  height: 100%;
}
.commlog-toolbar {
  display: flex; align-items: center; gap: 12px;
  padding: 12px 20px;
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.commlog-body {
  flex: 1; min-height: 0;
  padding: 12px 20px;
  display: flex; flex-direction: column;
  overflow: hidden;
}
.commlog-body :deep(.comm-log-panel) {
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
}
.commlog-body :deep(.log-list-wrap) {
  max-height: none !important;
  flex: 1; min-height: 0;
  overflow-y: auto;
}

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
.status-dot.warn { background: #eab308; }
.status-dot.warn2 { background: #f97316; }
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
.ctrl-warn {
  color: #d97706;
}
.ctrl-warn:hover:not(:disabled) {
  background: rgba(245, 158, 11, 0.08);
  border-color: #f59e0b;
}

/* G-020 阶 2: 历史区 */
.history-section {
  margin-top: 20px;
  border-top: 1px dashed var(--border-light);
  padding-top: 12px;
}
.history-toggle {
  display: inline-flex; align-items: center; gap: 6px;
  background: none; border: none; cursor: pointer;
  font-size: 13px; color: var(--text-2); font-weight: 500;
  padding: 4px 8px; border-radius: 4px;
}
.history-toggle:hover { background: var(--surface-hover); color: var(--text-1); }
.history-count { color: var(--text-3); font-weight: normal; }
.history-table { margin-top: 8px; }
.history-row td { background: rgba(0, 0, 0, 0.015); }
.history-row .col-name { color: var(--text-2); }

/* G-020 阶 2: 指派弹窗"立即启用"开关 */
.activate-toggle { padding-top: 8px; border-top: 1px dashed var(--border-light); }
.checkbox-line {
  display: flex; align-items: flex-start; gap: 8px;
  cursor: pointer; padding: 4px;
}
.checkbox-line input[type="checkbox"] {
  margin-top: 3px; flex-shrink: 0;
  width: 14px; height: 14px; cursor: pointer;
}
.checkbox-text { font-size: 13px; color: var(--text-1); }
.muted-tip-inline {
  display: block; font-size: 12px; color: var(--text-3);
  font-weight: normal; margin-top: 3px; line-height: 1.5;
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
