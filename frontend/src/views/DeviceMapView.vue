<template>
  <div class="device-map-view">
    <div class="header">
      <h2>设备地图</h2>
      <button class="icon-mgr-btn" @click="iconDrawerOpen = true">
        <span>🎨</span> 图标资源管理
      </button>
    </div>

    <!-- 顶部统计卡 (T15) -->
    <div class="stats-row">
      <div
        class="stat-card clickable"
        :class="{ active: mode === 'device' && deviceStatusFilter === 'all' }"
        @click="goDeviceMode('all')"
      >
        <div class="label">应标定</div>
        <div class="value">{{ stats.total }}</div>
      </div>
      <div
        class="stat-card clickable"
        :class="{ active: mode === 'device' && deviceStatusFilter === 'tagged' }"
        @click="goDeviceMode('tagged')"
      >
        <div class="label">已标定</div>
        <div class="value">{{ stats.tagged }}</div>
      </div>
      <div
        class="stat-card clickable"
        :class="{ active: mode === 'device' && deviceStatusFilter === 'untagged' }"
        @click="goDeviceMode('untagged')"
      >
        <div class="label">未标定</div>
        <div class="value">{{ stats.untagged }}</div>
      </div>
      <div
        class="stat-card clickable"
        :class="{ active: mode === 'device' && deviceStatusFilter === 'rate' }"
        @click="goDeviceMode('rate')"
      >
        <div class="label">标定率</div>
        <div class="value">{{ ratePct }}%</div>
      </div>
    </div>

    <!-- Tab 切换 -->
    <div class="mode-tabs">
      <button :class="{active: mode === 'floor'}" @click="mode = 'floor'">楼层标定</button>
      <button :class="{active: mode === 'device'}" @click="mode = 'device'">设备视角</button>
      <button :class="{active: mode === 'outdoor'}" @click="mode = 'outdoor'">室外 GPS</button>
      <button :class="{active: mode === 'beacon'}" @click="mode = 'beacon'">蓝牙节点</button>
      <button :class="{active: mode === 'overview'}" @click="mode = 'overview'">已标定全览</button>
    </div>

    <!-- 模式 B: 设备视角 (T14) -->
    <div v-if="mode === 'device'" class="device-mode">
      <!-- 筛选工具栏 -->
      <div class="filter-bar">
        <select v-model="filterCalibration" class="filter-select">
          <option value="">全部状态</option>
              <option value="__tagged__">已标定 (任意)</option>
          <option value="untagged">未标定</option>
          <option value="indoor">室内已定</option>
          <option value="outdoor">室外已定</option>
          <option value="both">双标定</option>
        </select>
        <select v-model="filterOnline" class="filter-select">
          <option value="">全部在线</option>
          <option value="online">在线</option>
          <option value="offline">离线</option>
        </select>
        <select v-model="filterType" class="filter-select">
          <option value="">全部类型</option>
          <option v-for="t in deviceTypeOptions" :key="t" :value="t">{{ t }}</option>
        </select>
        <input
          v-model="filterKeyword"
          class="filter-input"
          placeholder="搜索设备名..."
          type="text"
        />
        <button class="refresh-btn" @click="loadDevices" :disabled="devicesLoading">
          {{ devicesLoading ? '加载中...' : '刷新' }}
        </button>
      </div>

      <!-- 表格 -->
      <div class="table-wrap">
        <table v-if="filteredDevices.length > 0" class="device-table">
          <thead>
            <tr>
              <th><input type="checkbox" v-model="selectAll" @change="toggleSelectAll" /></th>
              <th>图标</th>
              <th>设备名</th>
              <th>类型</th>
              <th>项目</th>
              <th>区域 · 楼层</th>
              <th>标定状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in pagedDevices" :key="d.id">
              <td><input type="checkbox" v-model="selectedIds" :value="d.id" /></td>
              <td>
                <IconAssetThumb
                  v-if="d.icon_asset"
                  :asset="d.icon_asset"
                  :size="28"
                  :color="d.display_color"
                />
                <span v-else class="no-icon">—</span>
              </td>
              <td class="td-name">{{ d.name }}</td>
              <td>{{ d.type || d.device_type || '—' }}</td>
              <td class="td-muted">{{ d.project_name || (d.project_id ? '#' + d.project_id : '—') }}</td>
              <td class="td-muted">
                <template v-if="d.floor_name">
                  <span v-if="d.area_name">{{ d.area_name }} · </span>{{ d.floor_name }}
                </template>
                <template v-else-if="d.position_lng !== null && d.position_lng !== undefined">
                  室外 GPS
                </template>
                <template v-else>—</template>
              </td>
              <td>
                <span class="badge" :class="'badge-' + (d.calibration_status || 'untagged')">
                  {{ calibrationLabel(d.calibration_status) }}
                </span>
              </td>
              <td>
                <button class="action-btn" @click="doCalibrate(d)">标定</button>
              </td>
            </tr>
          </tbody>
        </table>

        <!-- 空状态 -->
        <div v-else-if="!devicesLoading" class="empty-state">
          <p>暂无应落图设备</p>
          <p class="empty-hint">(产品类型库中能力含"固定位置(落地图)"的产品才会显示)</p>
        </div>
        <div v-else class="empty-state">加载中...</div>
      </div>

      <!-- 分页 -->
      <div v-if="filteredDevices.length > pageSize" class="pagination">
        <button :disabled="page <= 1" @click="page--">上一页</button>
        <span>{{ page }} / {{ totalPages }}</span>
        <button :disabled="page >= totalPages" @click="page++">下一页</button>
        <span class="page-total">共 {{ filteredDevices.length }} 条</span>
      </div>
    </div>

    <!-- 模式 A 楼层标定 (T11) -->
    <FloorCalibrationView v-else-if="mode === 'floor'" :target-floor-id="targetFloorId" :highlight-device-id="highlightDeviceId" @calibrated="onCalibrated" />

    <!-- 其他模式占位 (outdoor/beacon/overview) -->
    <div v-else class="placeholder-content">
      <p>设备地图模块 - Sprint 1 基础设施已就绪</p>
      <p>当前模式: <strong>{{ modeLabel }}</strong></p>
      <p style="color:#666;font-size:14px;">完整 UI 将在后续 task 中实现</p>
      <ul style="text-align:left;display:inline-block;color:#666;font-size:13px;">
        <li>Sprint 2: 室外 GPS / 蓝牙节点 / 已标定全览三模式落地</li>
      </ul>
    </div>

    <IconManagerDrawer v-model:visible="iconDrawerOpen" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import IconManagerDrawer from '../components/IconManagerDrawer.vue'
import IconAssetThumb from '../components/IconAssetThumb.vue'
import FloorCalibrationView from './FloorCalibrationView.vue'

// ── 全局状态 ─────────────────────────────────────────────
const mode = ref('floor')
// T13: doCalibrate 跳楼层标定页时携带的目标楼层 + 高亮设备
const targetFloorId = ref(null)
const highlightDeviceId = ref(null)
const iconDrawerOpen = ref(false)

// ── T15: 统计卡 ──────────────────────────────────────────
const stats = ref({ total: 0, tagged: 0, untagged: 0, rate: 0 })
const deviceStatusFilter = ref('all')

const ratePct = computed(() => Math.round((stats.value.rate || 0) * 100))

async function loadStats() {
  try {
    const r = await api.get('/api/devices/positionable/stats')
    stats.value = {
      total: r.total ?? 0,
      tagged: r.tagged ?? 0,
      untagged: r.untagged ?? 0,
      rate: r.rate ?? 0,
    }
  } catch (e) {
    console.error('stats load error', e)
  }
}

// 点击统计卡 → 切到设备视角并设置过滤
function goDeviceMode(filterKey) {
  mode.value = 'device'
  deviceStatusFilter.value = filterKey
  if (filterKey === 'untagged') {
    filterCalibration.value = 'untagged'
  } else if (filterKey === 'tagged') {
    filterCalibration.value = '__tagged__'
  } else {
    filterCalibration.value = ''
  }
  if (devices.value.length === 0) loadDevices()
}

// ── T14: 设备视角 ─────────────────────────────────────────
const devices = ref([])
const devicesLoading = ref(false)
const filterCalibration = ref('')
const filterOnline = ref('')
const filterType = ref('')
const filterKeyword = ref('')
const page = ref(1)
const pageSize = 20
const selectedIds = ref([])
const selectAll = ref(false)

const deviceTypeOptions = computed(() => {
  const types = new Set(devices.value.map(d => d.type || d.device_type).filter(Boolean))
  return [...types].sort()
})

// 防抖 keyword
let kwTimer = null
watch(filterKeyword, () => {
  clearTimeout(kwTimer)
  kwTimer = setTimeout(() => { page.value = 1 }, 300)
})

// 任何筛选变化重置 page
watch([filterCalibration, filterOnline, filterType], () => { page.value = 1 })

const filteredDevices = computed(() => {
  return devices.value.filter(d => {
    // 标定状态筛选
    if (filterCalibration.value === '__tagged__') {
      if (!['indoor', 'outdoor', 'both'].includes(d.calibration_status)) return false
    } else if (filterCalibration.value) {
      if (d.calibration_status !== filterCalibration.value) return false
    }
    // 在线状态
    if (filterOnline.value === 'online' && d.status !== 'online') return false
    if (filterOnline.value === 'offline' && d.status === 'online') return false
    // 类型
    if (filterType.value && (d.type || d.device_type) !== filterType.value) return false
    // 关键字
    if (filterKeyword.value) {
      const kw = filterKeyword.value.toLowerCase()
      if (!(d.name || '').toLowerCase().includes(kw)) return false
    }
    return true
  })
})

const totalPages = computed(() => Math.max(1, Math.ceil(filteredDevices.value.length / pageSize)))

const pagedDevices = computed(() => {
  const start = (page.value - 1) * pageSize
  return filteredDevices.value.slice(start, start + pageSize)
})

function toggleSelectAll() {
  if (selectAll.value) {
    selectedIds.value = pagedDevices.value.map(d => d.id)
  } else {
    selectedIds.value = []
  }
}

async function loadDevices() {
  devicesLoading.value = true
  try {
    const r = await api.get('/api/devices/positionable')
    devices.value = r.items ?? []
  } catch (e) {
    console.error('devices load error', e)
    devices.value = []
  } finally {
    devicesLoading.value = false
  }
}

function calibrationLabel(status) {
  return { untagged: '未标定', indoor: '室内已定', outdoor: '室外已定', both: '双标定' }[status] || '未标定'
}

// T11 子组件保存标定后, 顶部 stats 同步刷新
async function onCalibrated() {
  await loadStats()
  if (devices.value.length > 0) await loadDevices()
}

function doCalibrate(device) {
  // T13: 跳 T11 楼层标定页, 自动定位楼层 + 高亮该设备
  // 设备无 floor_id 时仍切 mode (用户可手选楼层后拖)
  targetFloorId.value = device.floor_id || null
  highlightDeviceId.value = device.id || null
  mode.value = 'floor'
}

// ── modeLabel (非设备模式用) ─────────────────────────────
const modeLabel = computed(() => ({
  floor: '楼层标定 (拖拽)',
  device: '设备视角 (兜底)',
  outdoor: '室外 GPS',
  beacon: '蓝牙节点',
  overview: '已标定全览',
}[mode.value]))

// ── 初始化 ────────────────────────────────────────────────
onMounted(async () => {
  await loadStats()
  watch(mode, (v) => {
    if (v === 'device' && devices.value.length === 0) loadDevices()
  }, { immediate: true })
})
</script>

<style scoped>
/* ── 布局 ─────────────────────────────────────── */
.device-map-view { padding: 20px; }
.header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.icon-mgr-btn {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 16px; background: var(--primary, #1976D2); color: var(--white, #fff);
  border: none; border-radius: var(--radius-sm, 4px); cursor: pointer;
}
.icon-mgr-btn:hover { background: #1565C0; }

/* ── 统计卡 (T15) ──────────────────────────────── */
.stats-row { display: flex; gap: 12px; margin-bottom: 20px; }
.stat-card {
  flex: 1; background: var(--white, #fff);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px); padding: 14px;
  transition: box-shadow .15s, border-color .15s;
}
.stat-card.clickable { cursor: pointer; }
.stat-card.clickable:hover {
  box-shadow: 0 2px 8px rgba(25,118,210,.15);
  border-color: var(--primary, #1976D2);
}
.stat-card.active {
  border-color: var(--primary, #1976D2);
  background: rgba(25,118,210,.05);
}
.stat-card .label { color: var(--text-3, #999); font-size: 12px; }
.stat-card .value { font-size: 24px; font-weight: 600; margin-top: 4px; color: var(--text, #333); }

/* ── Tabs ─────────────────────────────────────── */
.mode-tabs { display: flex; gap: 4px; border-bottom: 1px solid var(--border-light, #e0e0e0); margin-bottom: 20px; }
.mode-tabs button {
  padding: 8px 16px; background: transparent; border: none; cursor: pointer;
  border-bottom: 2px solid transparent; color: var(--text-3, #666);
}
.mode-tabs button.active {
  color: var(--primary, #1976D2); border-bottom-color: var(--primary, #1976D2); font-weight: 500;
}

/* ── 设备视角 (T14) ───────────────────────────── */
.device-mode {}

.filter-bar {
  display: flex; gap: 8px; align-items: center; margin-bottom: 12px; flex-wrap: wrap;
}
.filter-select, .filter-input {
  padding: 6px 10px; border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-sm, 4px); font-size: 13px; color: var(--text, #333);
  background: var(--white, #fff);
}
.filter-select { min-width: 120px; }
.filter-input { min-width: 180px; }
.filter-select:focus, .filter-input:focus { outline: none; border-color: var(--primary, #1976D2); }

.refresh-btn {
  padding: 6px 16px; background: var(--primary, #1976D2); color: var(--white, #fff);
  border: none; border-radius: var(--radius-sm, 4px); cursor: pointer; font-size: 13px;
}
.refresh-btn:hover { background: #1565C0; }
.refresh-btn:disabled { background: #90CAF9; cursor: not-allowed; }

/* ── 表格 ─────────────────────────────────────── */
.table-wrap { overflow-x: auto; border: 1px solid var(--border-light, #e0e0e0); border-radius: var(--radius-md, 6px); }
.device-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.device-table th, .device-table td {
  padding: 10px 12px; border-bottom: 1px solid var(--border-light, #e0e0e0); text-align: left;
}
.device-table th { background: var(--surface, #f5f5f5); font-weight: 500; color: var(--text, #333); }
.device-table tbody tr:hover { background: rgba(25,118,210,.03); }
.device-table tbody tr:last-child td { border-bottom: none; }
.td-name { font-weight: 500; }
.td-muted { color: var(--text-3, #999); }
.no-icon { color: var(--text-3, #999); }

/* ── 标定状态徽章 ──────────────────────────────── */
.badge {
  display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 500;
}
.badge-untagged { background: #eee; color: #666; }
.badge-indoor { background: #E3F2FD; color: #1565C0; }
.badge-outdoor { background: #E8F5E9; color: #2E7D32; }
.badge-both { background: #F3E5F5; color: #6A1B9A; }

/* ── 操作按钮 ─────────────────────────────────── */
.action-btn {
  padding: 3px 10px; font-size: 12px;
  border: 1px solid var(--primary, #1976D2); color: var(--primary, #1976D2);
  background: transparent; border-radius: var(--radius-sm, 4px); cursor: pointer;
}
.action-btn:hover { background: var(--primary, #1976D2); color: var(--white, #fff); }

/* ── 分页 ─────────────────────────────────────── */
.pagination {
  display: flex; align-items: center; gap: 8px; justify-content: flex-end;
  margin-top: 12px; font-size: 13px;
}
.pagination button {
  padding: 4px 12px; border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-sm, 4px); cursor: pointer; background: var(--white, #fff);
}
.pagination button:disabled { color: var(--text-3, #999); cursor: not-allowed; }
.pagination button:not(:disabled):hover { border-color: var(--primary, #1976D2); color: var(--primary, #1976D2); }
.page-total { color: var(--text-3, #999); }

/* ── 空状态 ───────────────────────────────────── */
.empty-state {
  padding: 60px 20px; text-align: center; color: var(--text-3, #999);
}
.empty-hint { font-size: 12px; margin-top: 4px; }

/* ── 其他模式占位 ─────────────────────────────── */
.placeholder-content {
  background: var(--surface, #fafafa); border: 1px dashed #ccc;
  border-radius: var(--radius-md, 6px); padding: 40px; text-align: center; color: #555;
}
</style>
