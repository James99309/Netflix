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
      <button :class="{active: mode === 'outdoor'}" @click="mode = 'outdoor'">室外标定</button>
      <button :class="{active: mode === 'device'}" @click="mode = 'device'">设备视角</button>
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

      <!-- 分页 (NfPagination 标准) -->
      <NfPagination
        v-if="filteredDevices.length > 0"
        :total="filteredDevices.length"
        v-model:page="page"
        v-model:page-size="pageSize"
        class="device-pagination"
      />
    </div>

    <!-- 模式 A 楼层标定 (T11) -->
    <FloorCalibrationView v-else-if="mode === 'floor'" :target-floor-id="targetFloorId" :highlight-device-id="highlightDeviceId" :icon-reload-key="iconReloadKey" @calibrated="onCalibrated" />

    <!-- 模式 C: 室外标定 (Sprint 2.5: 双 Tab — 设备 / 标识物) -->
    <div v-else-if="mode === 'outdoor'" class="outdoor-mode">
      <!-- 工具栏: 图层显隐 + 聚合 -->
      <div class="outdoor-toolbar">
        <span class="otb-label">显示:</span>
        <label class="otb-checkbox">
          <input type="checkbox" v-model="outdoorShowDevicesLayer" />
          设备 ({{ outdoorDevices.filter(d => d.pos).length }})
        </label>
        <label class="otb-checkbox">
          <input type="checkbox" v-model="outdoorShowBmLayer" />
          标识物 ({{ outdoorBuildingMarkers.length }})
        </label>
        <label class="otb-checkbox">
          <input type="checkbox" v-model="outdoorClusterEnabled" />
          聚合显示
        </label>
        <span v-if="outdoorClusterEnabled" class="otb-hint muted sm">缩小到 zoom &lt; 16 时折叠</span>
      </div>
      <div class="outdoor-content">
      <aside class="outdoor-list">
        <div class="pane-tabs">
          <button class="pane-tab" :class="{ active: outdoorListTab === 'device' }"
                  @click="outdoorListTab = 'device'" type="button">
            设备 <span class="count-badge">{{ outdoorDevices.length }}</span>
          </button>
          <button class="pane-tab" :class="{ active: outdoorListTab === 'building_marker' }"
                  @click="outdoorListTab = 'building_marker'" type="button">
            标识物 <span class="count-badge">{{ outdoorBmTemplateCount }}</span>
          </button>
        </div>
        <h4 v-if="false">
        </h4>
        <!-- Tab 1: 设备 -->
        <template v-if="outdoorListTab === 'device'">
        <div v-if="outdoorLoading" class="outdoor-empty">加载中...</div>
        <div v-else-if="outdoorDevices.length === 0" class="outdoor-empty">
          暂无设备已设置 GPS 坐标
          <p class="outdoor-hint">在地图区域 / 设备地图标定页设置位置</p>
        </div>
        <ul v-else class="outdoor-list-items">
          <li v-for="d in outdoorDevices" :key="d.id"
              @click="onOutdoorListItemClick(d, $event)"
              @dblclick="onOutdoorListItemDblClick(d, $event)"
              class="outdoor-list-item"
              :class="{
                'is-dragging': outdoorDrag.active && outdoorDrag.device?.id === d.id,
                'is-calibrated': !!d.pos,
              }"
              :title="d.pos ? '单击地图定位 / 右键编辑' : '双击启动标定'">
            <IconAssetThumb v-if="d.icon_asset" :asset="d.icon_asset" :size="28" :color="d.display_color" />
            <span v-else class="outdoor-fallback-icon">📍</span>
            <div class="outdoor-item-meta">
              <div class="outdoor-item-name">{{ d.name }}</div>
              <div class="outdoor-item-coords">
                {{ d.pos ? `${d.pos[0].toFixed(5)}, ${d.pos[1].toFixed(5)}` : '坐标: 未标定' }}
              </div>
              <div v-if="d.location_desc" class="outdoor-item-loc-desc">📍 {{ d.location_desc }}</div>
            </div>
            <span class="status-chip" :class="d.pos ? 'chip-ok' : 'chip-warn'">
              {{ d.pos ? '✓ 已标定' : '未标定' }}
            </span>
          </li>
        </ul>
        </template>

        <!-- Tab 2: 标识物模板池 (来自 IconAsset category=building_marker) -->
        <template v-else>
          <div v-if="outdoorBmTemplateGroups.length === 0" class="outdoor-empty">
            暂无标识物模板
            <p class="outdoor-hint">请到 [图标资源管理] 添加 building_marker 类图标</p>
          </div>
          <ul v-else class="outdoor-list-items">
            <template v-for="g in outdoorBmTemplateGroups" :key="g.id">
              <li class="bm-group-header" @click="toggleOutdoorBmGroup(g.id)">
                <ChevronDown :size="14" class="bm-chev" :class="{ collapsed: outdoorBmCollapsed[g.id] }" />
                <span class="bm-group-dot" :style="{ background: g.icon_color || '#94a3b8' }"></span>
                <span class="bm-group-name">{{ g.name }}</span>
                <span class="bm-group-count">({{ g.items.length }})</span>
              </li>
              <template v-if="!outdoorBmCollapsed[g.id]">
                <li v-for="a in g.items" :key="a.id"
                    class="outdoor-list-item bm-item"
                    :class="{ 'is-dragging': outdoorDrag.active && outdoorDrag.bmAsset?.id === a.id }"
                    :title="a.name + ' (双击启动添加)'"
                    @click="onOutdoorBmTemplateClick(a, $event)"
                    @dblclick="onOutdoorBmTemplateDblClick(a, $event)">
                  <IconAssetThumb :asset="a" :size="22" />
                  <div class="outdoor-item-meta">
                    <div class="outdoor-item-name">{{ a.name }}</div>
                  </div>
                </li>
              </template>
            </template>
          </ul>
        </template>
      </aside>
      <div class="outdoor-map-wrap" @pointermove="onOutdoorMouseMove" @pointerup="onOutdoorDrop" @click="closeOutdoorPopups">
        <div ref="outdoorMapEl" class="outdoor-map-container"></div>
        <!-- 楼层图层叠加 (复用 MapManagement layerTransform/cropPolygon) -->
        <div v-for="ov in outdoorOverlayPositions" :key="ov.areaId"
             class="outdoor-floor-overlay"
             :style="ov.style">
          <img :src="ov.imgUrl"
               :style="{ transform: `rotate(${ov.rotate}deg)`, clipPath: ov.clipPath, WebkitClipPath: ov.clipPath }"
               class="outdoor-floor-overlay-img"
               draggable="false" />
          <!-- 黄色虚线轮廓 -->
          <div class="outdoor-floor-outline" :style="{ clipPath: ov.clipPath, WebkitClipPath: ov.clipPath }"></div>
        </div>
        <!-- 拖拽 ghost 跟随 (设备或 bm 模板) -->
        <div v-if="outdoorDrag.active && (outdoorDrag.device || outdoorDrag.bmAsset)" class="outdoor-drag-ghost"
             :class="{ 'in-restricted': outdoorDrag.inRestrictedZone }"
             :style="{ left: outdoorDrag.ghostX + 'px', top: outdoorDrag.ghostY + 'px' }">
          <template v-if="outdoorDrag.device">
            <IconAssetThumb v-if="outdoorDrag.device.icon_asset" :asset="outdoorDrag.device.icon_asset" :size="32" />
            <span v-else>📍</span>
            <div class="outdoor-drag-name">{{ outdoorDrag.device.name }}</div>
          </template>
          <template v-else-if="outdoorDrag.bmAsset">
            <IconAssetThumb :asset="outdoorDrag.bmAsset" :size="32" />
            <div class="outdoor-drag-name">{{ outdoorDrag.bmAsset.name }}</div>
          </template>
          <div v-if="outdoorDrag.inRestrictedZone" class="outdoor-drag-warn">⚠ 室内区域不可标定</div>
        </div>
        <!-- 设备 markers (DOM 渲染, 与楼层标定一致) -->
        <div v-if="outdoorShowDevicesLayer && !shouldClusterOutdoor"
             v-for="m in outdoorMarkersScreen" :key="'om-' + m.id"
             class="outdoor-marker"
             :class="{
               'is-editing': outdoorEditingId === m.id,
               'is-following': outdoorEditingId === m.id && outdoorFollowing,
               'highlight-pulse': outdoorHighlightId === m.id,
             }"
             :style="{ left: m.x + 'px', top: m.y + 'px' }"
             @click.stop="onOutdoorMarkerClick(m, $event)"
             @contextmenu.prevent.stop="onOutdoorMarkerContextMenu(m, $event)"
             @pointerdown.stop="onOutdoorMarkerPointerDown(m, $event)">
          <IconAssetThumb v-if="m.icon_asset" :asset="m.icon_asset" :size="32" />
          <span v-else class="outdoor-marker-fallback">📍</span>
          <div v-if="m.location_desc" class="outdoor-marker-note">{{ m.location_desc }}</div>
        </div>

        <!-- 标识物 markers (Sprint 2.5: outdoor bm DOM 渲染) -->
        <div v-if="outdoorShowBmLayer && !shouldClusterOutdoor"
             v-for="m in outdoorBmMarkersScreen" :key="'obm-' + m.id"
             class="outdoor-marker outdoor-bm-marker"
             :class="{
               'is-editing': outdoorBmEditingId === m.id,
               'is-following': outdoorBmEditingId === m.id && outdoorBmFollowing,
             }"
             :style="{ left: m.x + 'px', top: m.y + 'px' }"
             @click.stop="onOutdoorBmMarkerClick(m, $event)"
             @contextmenu.prevent.stop="onOutdoorBmMarkerContextMenu(m, $event)">
          <IconAssetThumb v-if="m.icon_asset" :asset="m.icon_asset" :size="32" />
          <span v-else class="outdoor-marker-fallback">◆</span>
          <div v-if="m.notes" class="outdoor-marker-note">{{ m.notes }}</div>
        </div>

        <!-- 聚合气泡 (Sprint 2.5: 简化版 — zoom 阈值聚合) -->
        <div v-if="shouldClusterOutdoor && outdoorClusterCount > 0" class="outdoor-cluster-bubble"
             @click="onOutdoorClusterClick">
          <div class="outdoor-cluster-inner">{{ outdoorClusterCount }}</div>
          <div class="outdoor-cluster-label">点击放大查看</div>
        </div>

        <!-- infoCard (左键 marker) -->
        <div v-if="outdoorInfoCard" class="outdoor-info-card"
             :style="{ left: outdoorInfoCard.screenX + 'px', top: outdoorInfoCard.screenY + 'px' }"
             @click.stop @pointerdown.stop>
          <div class="ic-row">
            <IconAssetThumb v-if="outdoorInfoCard.device.icon_asset" :asset="outdoorInfoCard.device.icon_asset" :size="32" />
            <strong>{{ outdoorInfoCard.device.name }}</strong>
          </div>
          <div class="ic-row muted sm">类型: {{ outdoorInfoCard.device.type || outdoorInfoCard.device.device_type || '—' }}</div>
          <div class="ic-row muted sm">坐标: {{ outdoorInfoCard.device.pos?.[0]?.toFixed(6) }}, {{ outdoorInfoCard.device.pos?.[1]?.toFixed(6) }}</div>
          <div class="ic-row muted sm" v-if="outdoorInfoCard.device.product_type">型号: {{ outdoorInfoCard.device.product_type }}</div>
          <div class="ic-row muted sm" v-if="outdoorInfoCard.device.location_desc">位置描述: {{ outdoorInfoCard.device.location_desc }}</div>
          <button class="ic-close" @click="outdoorInfoCard = null">×</button>
        </div>

        <!-- 右键菜单 -->
        <div v-if="outdoorCtxMenu" class="outdoor-ctx-menu"
             :style="{ left: outdoorCtxMenu.screenX + 'px', top: outdoorCtxMenu.screenY + 'px' }"
             @click.stop @pointerdown.stop>
          <div v-if="outdoorEditingId !== outdoorCtxMenu.device.id" class="ctx-item" @click="onOutdoorCtxEdit">
            <span>✏️</span> 编辑位置
          </div>
          <div v-else class="ctx-item" @click="onOutdoorCtxLock">
            <span>🔒</span> 锁定位置
          </div>
          <div class="ctx-item" @click="onOutdoorCtxEditDesc">
            <span>📝</span> 修改位置描述
          </div>
          <div class="ctx-item ctx-danger" @click="onOutdoorCtxCancel">
            <span>↩️</span> 取消标定
          </div>
        </div>

        <!-- 落地 confirm card (设备或 bm 模板) -->
        <div v-if="outdoorConfirm" class="outdoor-confirm-card"
             :style="outdoorConfirmCardStyle"
             @pointerdown.stop>
          <h4 class="cc-title">{{ outdoorConfirm.kind === 'bm' ? '确认添加标识物' : '确认室外标定' }}</h4>
          <div v-if="outdoorConfirm.kind === 'bm'" class="cc-row">
            <span class="cc-label">类型</span><strong>{{ outdoorConfirm.bmAsset.name }}</strong>
          </div>
          <div v-else class="cc-row">
            <span class="cc-label">设备</span><strong>{{ outdoorConfirm.device.name }}</strong>
          </div>
          <div v-if="outdoorConfirm.kind === 'bm'" class="cc-row">
            <span class="cc-label">名称</span>
            <input v-model="outdoorConfirm.bmName" class="cc-input" placeholder="选填, 默认用类型名" maxlength="64" />
          </div>
          <div v-if="outdoorConfirm.kind === 'bm'" class="cc-row">
            <span class="cc-label">备注</span>
            <input v-model="outdoorConfirm.bmNotes" class="cc-input" placeholder="选填" maxlength="200" />
          </div>
          <div class="cc-row"><span class="cc-label">经度</span><span class="mono">{{ outdoorConfirm.lng.toFixed(6) }}</span></div>
          <div class="cc-row"><span class="cc-label">纬度</span><span class="mono">{{ outdoorConfirm.lat.toFixed(6) }}</span></div>
          <div class="cc-actions">
            <button class="cc-btn" @click="outdoorConfirm = null" :disabled="outdoorConfirmSaving">取消</button>
            <button class="cc-btn primary" @click="saveOutdoorConfirm" :disabled="outdoorConfirmSaving">
              {{ outdoorConfirmSaving ? '保存中...' : '保存' }}
            </button>
          </div>
        </div>
        <div class="outdoor-tip" v-if="outdoorDevices.length > 0 && !outdoorDrag.active">
          拖拽列表中设备到地图标定 · 点击已标定 marker 修改位置 · 黄色虚线区域为室内, 不可标定
        </div>
      </div>
      </div>
    </div>

    <IconManagerDrawer v-model:visible="iconDrawerOpen" @changed="onIconResourceChanged" />
    <DeviceLocateDialog ref="locateDlg" :cached-areas="cachedAreas" @saved="onLocateSaved" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import { ChevronDown } from 'lucide-vue-next'
import { api } from '../api'
import IconManagerDrawer from '../components/IconManagerDrawer.vue'
import NfPagination from '../components/NfPagination.vue'
import IconAssetThumb from '../components/IconAssetThumb.vue'
import FloorCalibrationView from './FloorCalibrationView.vue'
import DeviceLocateDialog from '../components/DeviceLocateDialog.vue'

// ── 全局状态 ─────────────────────────────────────────────
const mode = ref('floor')
// T13: doCalibrate 跳楼层标定页时携带的目标楼层 + 高亮设备
const targetFloorId = ref(null)
const highlightDeviceId = ref(null)
const iconDrawerOpen = ref(false)
const iconReloadKey = ref(0)
async function onIconResourceChanged() {
  // 图标资源变更 → 重拉设备 (含 product_type.icon_asset) 让图纸/列表实时更新
  await loadDevices()
  iconReloadKey.value++  // FloorCalibrationView 子组件: 强制 remount 重拉数据
}

// ── Phase B: 室外 GPS 模式状态 ──
const cachedAreas = ref([])
const outdoorDevices = ref([])
const outdoorLoading = ref(false)
const outdoorMapEl = ref(null)
let outdoorMap = null
let outdoorMarkerObjs = []
const locateDlg = ref(null)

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
const pageSize = ref(15)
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

const totalPages = computed(() => Math.max(1, Math.ceil(filteredDevices.value.length / pageSize.value)))

const pagedDevices = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return filteredDevices.value.slice(start, start + pageSize.value)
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

// ── Phase B: 室外 GPS 模式 handlers ──
async function loadCachedAreas() {
  try {
    cachedAreas.value = await api.get('/api/areas')
  } catch (e) {
    console.error('areas load error', e)
    cachedAreas.value = []
  }
}

async function loadOutdoorDevices() {
  outdoorLoading.value = true
  try {
    const r = await api.get('/api/devices/positionable?mode=outdoor')  // Sprint 2.4: 仅 outdoor mode 设备
    outdoorDevices.value = r.items ?? []
  } catch (e) {
    console.error('outdoor devices load error', e)
    outdoorDevices.value = []
  } finally {
    outdoorLoading.value = false
  }
}

function getOutdoorCenter() {
  // 默认从已知设备 GPS 平均算 center, 否则上海中心
  const pts = outdoorDevices.value.filter(d => d.pos).map(d => d.pos)
  if (pts.length === 0) return [121.3775, 31.2785]
  const lng = pts.reduce((s, p) => s + p[0], 0) / pts.length
  const lat = pts.reduce((s, p) => s + p[1], 0) / pts.length
  return [lng, lat]
}

function destroyOutdoorMap() {
  if (outdoorMarkerObjs.length) {
    outdoorMarkerObjs.forEach(m => m.setMap && m.setMap(null))
    outdoorMarkerObjs = []
  }
  if (outdoorMap) { outdoorMap.destroy(); outdoorMap = null }
}

async function initOutdoorMap() {
  if (!outdoorMapEl.value || !window.AMap) return
  destroyOutdoorMap()
  await loadOutdoorDevices()
  if (cachedAreas.value.length === 0) await loadCachedAreas()

  const center = getOutdoorCenter()
  outdoorMap = new window.AMap.Map(outdoorMapEl.value, {
    center, zoom: 15, viewMode: '2D', resizeEnable: true, zooms: [3, 22],
  })
  // 监听地图变化重算 overlay 位置
  outdoorMap.on('zoomchange', () => { outdoorMapVersion.value++ })
  outdoorMap.on('mapmove', () => { outdoorMapVersion.value++ })
  outdoorMap.on('moveend', () => { outdoorMapVersion.value++ })
  // 加载楼层叠加层
  await loadOutdoorAreaOverlays()
  // Sprint 2.5: 加载 outdoor 建筑标识物 + icon 资源
  await Promise.all([loadOutdoorIconResources(), loadOutdoorBuildingMarkers()])
  outdoorMapVersion.value++

  // 区域边界 (轻量, 仅 fill 不打字)
  cachedAreas.value.forEach(area => {
    if (area.boundaryPolygon && area.boundaryPolygon.length >= 3) {
      const poly = new window.AMap.Polygon({
        path: area.boundaryPolygon.map(p => new window.AMap.LngLat(p[0], p[1])),
        fillColor: '#508CFF', fillOpacity: 0.05,
        strokeColor: '#508CFF', strokeWeight: 1.5, strokeOpacity: 0.4,
        map: outdoorMap, zIndex: 30,
      })
      outdoorMarkerObjs.push(poly)
    }
  })

  // 设备 marker 改用 DOM 渲染 (outdoorMarkersScreen computed), 不再用高德原生 Marker
  // fitView: 用所有区域 boundaryPolygon 顶点 + 设备 pos 算 bounds, 默认显示项目全貌
  fitOutdoorMapToProject()
}

// fitView 到所有区域 + 设备 (用户问题 2)
function fitOutdoorMapToProject() {
  if (!outdoorMap || !window.AMap) return
  const points = []
  cachedAreas.value.forEach(area => {
    if (Array.isArray(area.boundaryPolygon)) {
      area.boundaryPolygon.forEach(p => points.push([p[0], p[1]]))
    }
  })
  outdoorDevices.value.forEach(d => {
    if (d.pos) points.push([d.pos[0], d.pos[1]])
  })
  if (points.length === 0) return
  if (points.length === 1) {
    outdoorMap.setCenter(new window.AMap.LngLat(points[0][0], points[0][1]))
    outdoorMap.setZoom(17)
    return
  }
  const lngs = points.map(p => p[0])
  const lats = points.map(p => p[1])
  const sw = new window.AMap.LngLat(Math.min(...lngs), Math.min(...lats))
  const ne = new window.AMap.LngLat(Math.max(...lngs), Math.max(...lats))
  const bounds = new window.AMap.Bounds(sw, ne)
  outdoorMap.setBounds(bounds, false, [40, 40, 40, 40])
}

function focusOutdoorDevice(d) {
  if (!outdoorMap || !d.pos) return
  outdoorMap.setCenter(new window.AMap.LngLat(d.pos[0], d.pos[1]))
  outdoorMap.setZoom(18)
}

// Sprint 2.4: 楼层图层 + 拖拽落地 状态
const areaOverlays = ref(new Map())  // areaId → { imgUrl, sw, ne, rotate, cropPolygon, imgW, imgH }
const outdoorMapVersion = ref(0)     // 触发 outdoorOverlayPositions 重算的依赖
const outdoorDrag = reactive({
  active: false, device: null, bmAsset: null,
  ghostX: 0, ghostY: 0, inRestrictedZone: false,
})
const outdoorConfirm = ref(null)     // { device, lng, lat, screenX, screenY }
const outdoorConfirmSaving = ref(false)

// 加载楼层叠加图 (复用 MapManagement 逻辑)
async function loadOutdoorAreaOverlays() {
  const token = localStorage.getItem('netflex_token')
  for (const area of cachedAreas.value) {
    const lt = area.layerTransform
    if (!Array.isArray(lt?.sw) || !Array.isArray(lt?.ne)) continue
    const floors = area.floors || []
    if (!floors.length) continue
    if (areaOverlays.value.has(area.id)) continue
    const sorted = [...floors].sort((a, b) => (a.floor_num ?? 999) - (b.floor_num ?? 999))
    const basis = sorted.find(f => f.is_basis) || sorted.find(f => f.floor_num === 1) || sorted[0]
    if (!basis) continue
    try {
      const resp = await fetch(`/api/floors/${basis.id}/image`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      })
      if (!resp.ok) continue
      const blob = await resp.blob()
      const imgUrl = URL.createObjectURL(blob)
      const _img = new Image()
      await new Promise((res) => { _img.onload = res; _img.onerror = res; _img.src = imgUrl })
      const imgW = _img.naturalWidth || basis.image_width || 1000
      const imgH = _img.naturalHeight || basis.image_height || 1000
      const next = new Map(areaOverlays.value)
      next.set(area.id, {
        imgUrl, sw: lt.sw, ne: lt.ne, rotate: lt.rotate || 0,
        boundaryPolygon: area.boundaryPolygon || [],
        cropPolygon: basis.crop_polygon || null,
        imgW, imgH,
      })
      areaOverlays.value = next
    } catch { /* skip */ }
  }
}

// 计算楼层叠加层屏幕坐标 (依赖 outdoorMap zoom/pan, 通过 outdoorMapVersion 触发重算)
const outdoorOverlayPositions = computed(() => {
  // 触发依赖
  // eslint-disable-next-line no-unused-vars
  const _ver = outdoorMapVersion.value
  if (!outdoorMap || !window.AMap) return []
  // 用户问题 3: zoom 极小时屏幕坐标飘移, 隐藏 overlay
  const zoom = outdoorMap.getZoom?.() || 15
  if (zoom < 12) return []
  const out = []
  for (const [areaId, od] of areaOverlays.value) {
    const sw = outdoorMap.lngLatToContainer(new window.AMap.LngLat(od.sw[0], od.sw[1]))
    const ne = outdoorMap.lngLatToContainer(new window.AMap.LngLat(od.ne[0], od.ne[1]))
    const left = Math.min(sw.x, ne.x)
    const top  = Math.min(sw.y, ne.y)
    const w = Math.abs(ne.x - sw.x)
    const h = Math.abs(ne.y - sw.y)
    let clipPath = 'none'
    const cp = od.cropPolygon
    if (Array.isArray(cp) && cp.length >= 3 && od.imgW && od.imgH) {
      const pts = cp.map(p => {
        const px = p.x ?? p[0]
        const py = p.y ?? p[1]
        return `${(px / od.imgW * 100).toFixed(2)}% ${(py / od.imgH * 100).toFixed(2)}%`
      })
      clipPath = `polygon(${pts.join(', ')})`
    }
    out.push({
      areaId, imgUrl: od.imgUrl, rotate: od.rotate || 0, clipPath,
      style: { position: 'absolute', left: left + 'px', top: top + 'px', width: w + 'px', height: h + 'px', pointerEvents: 'none', zIndex: 50 },
    })
  }
  return out
})

// Sprint 2.4: outdoor highlight 闪烁
const outdoorHighlightId = ref(null)
let outdoorHighlightTimer = null
function triggerOutdoorHighlight(id) {
  outdoorHighlightId.value = id
  if (outdoorHighlightTimer) clearTimeout(outdoorHighlightTimer)
  outdoorHighlightTimer = setTimeout(() => {
    outdoorHighlightId.value = null
    outdoorHighlightTimer = null
  }, 2400)
}

let outdoorClickTimer = null
function onOutdoorListItemClick(d, e) {
  if (outdoorClickTimer) {
    clearTimeout(outdoorClickTimer)
    outdoorClickTimer = null
    return
  }
  outdoorClickTimer = setTimeout(() => {
    outdoorClickTimer = null
    if (d.pos && outdoorMap && window.AMap) {
      outdoorMap.setCenter(new window.AMap.LngLat(d.pos[0], d.pos[1]))
      outdoorMap.setZoom(18)
      triggerOutdoorHighlight(d.id)
    } else {
      alert('双击设备启动标定 (拖到地图位置)')
    }
  }, 250)
}
function onOutdoorListItemDblClick(d, e) {
  if (outdoorClickTimer) { clearTimeout(outdoorClickTimer); outdoorClickTimer = null }
  onOutdoorListPointerDown(d, e)
}

// confirm card 视口边界校正 (与 FloorCalibrationView confirmCardStyle 一致)
const outdoorConfirmCardStyle = computed(() => {
  if (!outdoorConfirm.value) return {}
  const cardW = 280
  const cardH = 280  // outdoor bm 含 输入框 略高
  const margin = 16
  let left = outdoorConfirm.value.screenX + 16
  let top = outdoorConfirm.value.screenY + 16
  if (left + cardW > window.innerWidth - margin) {
    left = outdoorConfirm.value.screenX - cardW - 16
  }
  if (top + cardH > window.innerHeight - margin) {
    top = outdoorConfirm.value.screenY - cardH - 16
  }
  if (left < margin) left = margin
  if (top < margin) top = margin
  return { left: left + 'px', top: top + 'px' }
})

// outdoor list 拖拽起点
function onOutdoorListPointerDown(d, e) {
  if (e.button !== 0) return
  e.preventDefault()
  outdoorDrag.active = true
  outdoorDrag.device = d
  outdoorDrag.ghostX = e.clientX
  outdoorDrag.ghostY = e.clientY
  outdoorDrag.inRestrictedZone = false
}

// 拖拽中 (在 outdoor-map-wrap 上)
function onOutdoorMouseMove(e) {
  // 编辑模式 follow 跟随
  if (outdoorEditingId.value && outdoorFollowing.value) {
    if (outdoorMap && outdoorMapEl.value) {
      const rect = outdoorMapEl.value.getBoundingClientRect()
      const px = e.clientX - rect.left
      const py = e.clientY - rect.top
      const ll = outdoorMap.containerToLngLat(new window.AMap.Pixel(px, py))
      const m = outdoorDevices.value.find(d => d.id === outdoorEditingId.value)
      if (m) m.pos = [ll.lng, ll.lat]
      outdoorMapVersion.value++
    }
    return
  }
  // 拖拽 ghost 跟随
  if (!outdoorDrag.active) return
  outdoorDrag.ghostX = e.clientX
  outdoorDrag.ghostY = e.clientY
  if (outdoorMap && outdoorMapEl.value) {
    const rect = outdoorMapEl.value.getBoundingClientRect()
    const px = e.clientX - rect.left
    const py = e.clientY - rect.top
    const ll = outdoorMap.containerToLngLat(new window.AMap.Pixel(px, py))
    outdoorDrag.inRestrictedZone = isLngLatInRestrictedZone(ll.lng, ll.lat)
  }
}

// 落地 (设备或 bm 模板)
async function onOutdoorDrop(e) {
  if (!outdoorDrag.active) return
  const dev = outdoorDrag.device
  const bmAsset = outdoorDrag.bmAsset
  outdoorDrag.active = false
  outdoorDrag.device = null
  outdoorDrag.bmAsset = null
  if (!outdoorMap || !outdoorMapEl.value) return
  const rect = outdoorMapEl.value.getBoundingClientRect()
  const px = e.clientX - rect.left
  const py = e.clientY - rect.top
  if (px < 0 || py < 0 || px > rect.width || py > rect.height) return
  const ll = outdoorMap.containerToLngLat(new window.AMap.Pixel(px, py))
  if (isLngLatInRestrictedZone(ll.lng, ll.lat)) {
    alert('该位置在室内区域 (黄色虚线范围), 不可标定为室外位置. 请拖到楼层范围外.')
    return
  }
  // 弹 confirm — 设备 or bm 模板
  if (bmAsset) {
    outdoorConfirm.value = {
      kind: 'bm',
      bmAsset, bmName: '', bmNotes: '',
      lng: ll.lng, lat: ll.lat,
      screenX: e.clientX, screenY: e.clientY,
    }
  } else if (dev) {
    outdoorConfirm.value = {
      kind: 'device',
      device: dev,
      lng: ll.lng, lat: ll.lat,
      screenX: e.clientX, screenY: e.clientY,
    }
  }
}

// 保存室外标定
async function saveOutdoorConfirm() {
  if (!outdoorConfirm.value || outdoorConfirmSaving.value) return
  outdoorConfirmSaving.value = true
  try {
    const c = outdoorConfirm.value
    if (c.kind === 'bm') {
      // 创建 outdoor 建筑标识物
      const created = await api.post('/api/building-markers', {
        location_mode: 'outdoor',
        project_id: parseInt(getCurrentProjectId() || 0) || null,
        icon_asset_id: c.bmAsset.id,
        outdoor_pos: [c.lng, c.lat],
        name: (c.bmName || '').trim() || c.bmAsset.name,
        notes: (c.bmNotes || '').trim() || null,
      })
      outdoorBuildingMarkers.value.push(created)
      outdoorMapVersion.value++
    } else {
      await api.put(`/api/devices/${c.device.id}`, {
        pos: [c.lng, c.lat],
        location_mode: 'outdoor',
      })
      await loadOutdoorDevices()
    }
    outdoorConfirm.value = null
  } catch (e) {
    alert('保存失败: ' + (e?.message || e))
  } finally {
    outdoorConfirmSaving.value = false
  }
}

// Sprint 2.5: outdoor 建筑标识物相关
const outdoorListTab = ref('device')           // 'device' | 'building_marker'
const outdoorBuildingMarkers = ref([])         // 已落点的 outdoor bm
const outdoorBmCollapsed = ref({})             // 模板池分组折叠
const outdoorBmEditingId = ref(null)
const outdoorBmFollowing = ref(false)
// Sprint 2.5: 图层显隐 + 聚合
const outdoorShowDevicesLayer = ref(true)
const outdoorShowBmLayer = ref(true)
const outdoorClusterEnabled = ref(false)
// 聚合判定: enabled + zoom < 16
const shouldClusterOutdoor = computed(() => {
  // eslint-disable-next-line no-unused-vars
  const _ver = outdoorMapVersion.value
  if (!outdoorClusterEnabled.value) return false
  if (!outdoorMap || !outdoorMap.getZoom) return false
  return outdoorMap.getZoom() < 16
})
const outdoorClusterCount = computed(() => {
  let n = 0
  if (outdoorShowDevicesLayer.value) n += (outdoorDevices.value || []).filter(d => d.pos).length
  if (outdoorShowBmLayer.value) n += (outdoorBuildingMarkers.value || []).length
  return n
})
function onOutdoorClusterClick() {
  if (!outdoorMap) return
  outdoorMap.setZoom(Math.max(16, outdoorMap.getZoom() + 2))
}

// 模板池: 复用 cachedIconCategories + iconAssets, 过滤 building_marker 类
const outdoorIconCategories = ref([])
const outdoorIconAssets = ref([])

async function loadOutdoorIconResources() {
  try {
    const [cats, assets] = await Promise.all([
      api.get('/api/icon-categories?include_inactive=false'),
      api.get('/api/icon-assets'),
    ])
    outdoorIconCategories.value = (cats && cats.items) || cats || []
    outdoorIconAssets.value = (assets && assets.items) || assets || []
  } catch (e) {
    console.error('outdoor icon resources load error', e)
    outdoorIconCategories.value = []
    outdoorIconAssets.value = []
  }
}

const outdoorBmTemplateGroups = computed(() => {
  const cats = (outdoorIconCategories.value || []).filter(c => c.category === 'building_marker' && c.is_active !== false)
  return cats.map(c => ({
    id: c.id,
    name: c.name,
    icon_color: c.icon_color || '#94a3b8',
    items: (outdoorIconAssets.value || []).filter(a => a.category_id === c.id),
  })).filter(g => g.items.length > 0)
})

const outdoorBmTemplateCount = computed(() =>
  outdoorBmTemplateGroups.value.reduce((s, g) => s + g.items.length, 0)
)

function toggleOutdoorBmGroup(id) {
  outdoorBmCollapsed.value = { ...outdoorBmCollapsed.value, [id]: !outdoorBmCollapsed.value[id] }
}

// outdoor bm marker 屏幕坐标
const outdoorBmMarkersScreen = computed(() => {
  // eslint-disable-next-line no-unused-vars
  const _ver = outdoorMapVersion.value
  if (!outdoorMap || !window.AMap) return []
  return (outdoorBuildingMarkers.value || [])
    .filter(m => m.outdoor_pos && Array.isArray(m.outdoor_pos) && m.outdoor_pos[0] != null)
    .map(m => {
      const px = outdoorMap.lngLatToContainer(new window.AMap.LngLat(m.outdoor_pos[0], m.outdoor_pos[1]))
      return { ...m, x: px.x, y: px.y }
    })
})

async function loadOutdoorBuildingMarkers() {
  const pid = getCurrentProjectId()
  if (!pid) { outdoorBuildingMarkers.value = []; return }
  try {
    const r = await api.get(`/api/projects/${pid}/outdoor-building-markers`)
    outdoorBuildingMarkers.value = r.items || []
  } catch (e) {
    console.error('outdoor bm load error', e)
    outdoorBuildingMarkers.value = []
  }
}

function getCurrentProjectId() {
  // 简化: 从 localStorage 取当前项目 (同 projectStore)
  try {
    const ls = localStorage.getItem('netflex_current_project_id')
    if (ls) return parseInt(ls)
  } catch {}
  // fallback: 第一条 device 的 project_id
  const dev = (outdoorDevices.value || [])[0] || {}
  return dev.project_id || null
}

// outdoor bm 模板单击/双击
let outdoorBmClickTimer = null
function onOutdoorBmTemplateClick(a, e) {
  if (outdoorBmClickTimer) {
    clearTimeout(outdoorBmClickTimer); outdoorBmClickTimer = null
    return
  }
  outdoorBmClickTimer = setTimeout(() => {
    outdoorBmClickTimer = null
    alert('双击模板启动添加 (拖到地图位置)')
  }, 250)
}
function onOutdoorBmTemplateDblClick(a, e) {
  if (outdoorBmClickTimer) { clearTimeout(outdoorBmClickTimer); outdoorBmClickTimer = null }
  // 启动 tap-drag (bm 模板)
  outdoorDrag.active = true
  outdoorDrag.device = null
  outdoorDrag.bmAsset = a
  outdoorDrag.ghostX = e.clientX
  outdoorDrag.ghostY = e.clientY
  outdoorDrag.inRestrictedZone = false
}

// outdoor bm marker click → infoCard (加 type/pos 拉通显示字段)
function onOutdoorBmMarkerClick(m, e) {
  outdoorCtxMenu.value = null
  outdoorInfoCard.value = {
    device: {
      ...m,
      name: m.name || (m.icon_asset && m.icon_asset.name) || '标识物',
      type: '建筑标识物',
      pos: m.outdoor_pos,
      location_desc: m.notes || '',
      _bm: true,
    },
    screenX: e.clientX, screenY: e.clientY,
  }
}
// outdoor bm marker contextmenu → 菜单
function onOutdoorBmMarkerContextMenu(m, e) {
  outdoorInfoCard.value = null
  outdoorCtxMenu.value = {
    device: { ...m, name: m.name || (m.icon_asset && m.icon_asset.name) || '标识物', _bm: true },
    screenX: e.clientX, screenY: e.clientY,
  }
}

// outdoor marker 状态机 (镜像 device): editingId / following / infoCard / ctxMenu
const outdoorEditingId = ref(null)
const outdoorFollowing = ref(false)
const outdoorInfoCard = ref(null)
const outdoorCtxMenu = ref(null)

// outdoor markers 屏幕坐标 (DOM 渲染)
const outdoorMarkersScreen = computed(() => {
  // eslint-disable-next-line no-unused-vars
  const _ver = outdoorMapVersion.value
  if (!outdoorMap || !window.AMap) return []
  return outdoorDevices.value
    .filter(d => d.pos && Array.isArray(d.pos) && d.pos[0] != null)
    .map(d => {
      const px = outdoorMap.lngLatToContainer(new window.AMap.LngLat(d.pos[0], d.pos[1]))
      return { ...d, x: px.x, y: px.y }
    })
})

function onOutdoorMarkerClick(m, e) {
  // 跟随模式中 → 落点
  if (outdoorEditingId.value === m.id && outdoorFollowing.value) {
    outdoorFollowing.value = false
    return
  }
  // 编辑模式 (locked) → toggle follow
  if (outdoorEditingId.value === m.id) {
    outdoorFollowing.value = !outdoorFollowing.value
    return
  }
  // 默认 → 弹 infoCard
  if (outdoorEditingId.value !== null) return  // 别的 marker 在编辑, 不响应
  outdoorCtxMenu.value = null
  outdoorInfoCard.value = {
    device: m,
    screenX: e.clientX, screenY: e.clientY,
  }
}

function onOutdoorMarkerContextMenu(m, e) {
  outdoorInfoCard.value = null
  outdoorCtxMenu.value = {
    device: m,
    screenX: e.clientX, screenY: e.clientY,
  }
}

function onOutdoorMarkerPointerDown(m, e) {
  // 编辑模式下 mousedown 启动 follow (鼠标按住跟随)
  if (outdoorEditingId.value === m.id && !outdoorFollowing.value) {
    outdoorFollowing.value = true
  }
}

// 编辑模式: follow 跟随 mousemove (在 onOutdoorMouseMove 里加分支)
// 锁定: 调 PUT 写入新坐标
async function onOutdoorCtxEdit() {
  if (!outdoorCtxMenu.value) return
  const m = outdoorCtxMenu.value.device
  outdoorEditingId.value = m.id
  outdoorFollowing.value = true
  outdoorCtxMenu.value = null
}
async function onOutdoorCtxLock() {
  if (!outdoorEditingId.value) return
  const did = outdoorEditingId.value
  const m = outdoorDevices.value.find(d => d.id === did)
  if (!m || !m.pos) { outdoorEditingId.value = null; outdoorFollowing.value = false; outdoorCtxMenu.value = null; return }
  try {
    await api.put(`/api/devices/${did}`, { pos: [m.pos[0], m.pos[1]] })
  } catch (e) {
    alert('保存位置失败: ' + (e?.message || e))
    await loadOutdoorDevices()
  }
  outdoorEditingId.value = null
  outdoorFollowing.value = false
  outdoorCtxMenu.value = null
}

async function onOutdoorCtxCancel() {
  if (!outdoorCtxMenu.value) return
  const m = outdoorCtxMenu.value.device
  outdoorCtxMenu.value = null
  if (!window.confirm(`取消标定 ${m.name}? 设备从地图消失, 重新加入未标定列表`)) return
  try {
    await api.put(`/api/devices/${m.id}`, { pos: [null, null] })
    await loadOutdoorDevices()
  } catch (e) {
    alert('取消标定失败: ' + (e?.message || e))
  }
}

async function onOutdoorCtxEditDesc() {
  if (!outdoorCtxMenu.value) return
  const m = outdoorCtxMenu.value.device
  outdoorCtxMenu.value = null
  const newDesc = window.prompt('修改位置描述', m.location_desc || '')
  if (newDesc === null) return
  try {
    await api.put(`/api/devices/${m.id}`, { location_desc: newDesc.trim() || null })
    await loadOutdoorDevices()
  } catch (e) {
    alert('修改失败: ' + (e?.message || e))
  }
}

function closeOutdoorPopups() {
  outdoorInfoCard.value = null
  outdoorCtxMenu.value = null
}

// 落点禁区检测 — 简单版: cropPolygon → GPS 多边形 → 点在内
function isLngLatInRestrictedZone(lng, lat) {
  for (const [, od] of areaOverlays.value) {
    if (!Array.isArray(od.cropPolygon) || od.cropPolygon.length < 3) continue
    if (!Array.isArray(od.sw) || !Array.isArray(od.ne)) continue
    const swLng = od.sw[0], swLat = od.sw[1]
    const neLng = od.ne[0], neLat = od.ne[1]
    const polygon = od.cropPolygon.map(p => {
      const px = p.x ?? p[0]
      const py = p.y ?? p[1]
      // 像素 → 比例 → GPS (简化, 忽略 rotate)
      const cx = px / od.imgW
      const cy = py / od.imgH
      const plng = swLng + cx * (neLng - swLng)
      const plat = neLat + cy * (swLat - neLat)  // y=0 是图片顶部 = ne.lat (地图北), y=imgH 是底部 = sw.lat
      return [plng, plat]
    })
    if (pointInPolygon(lng, lat, polygon)) return true
  }
  return false
}

// 标准 ray casting 点在多边形内
function pointInPolygon(x, y, polygon) {
  let inside = false
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const xi = polygon[i][0], yi = polygon[i][1]
    const xj = polygon[j][0], yj = polygon[j][1]
    const intersect = ((yi > y) !== (yj > y)) && (x < (xj - xi) * (y - yi) / (yj - yi) + xi)
    if (intersect) inside = !inside
  }
  return inside
}

async function onLocateSaved(deviceId) {
  // Refresh outdoor list + stats
  await Promise.all([loadOutdoorDevices(), loadStats()])
  // re-init markers
  await initOutdoorMap()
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
}[mode.value]))

// ── 初始化 ────────────────────────────────────────────────
onMounted(async () => {
  await loadStats()
  // Phase B: pre-load areas (复用至 DeviceLocateDialog cachedAreas prop)
  loadCachedAreas()
  watch(mode, async (v, oldV) => {
    if (v === 'device' && devices.value.length === 0) loadDevices()
    if (v === 'outdoor') {
      // 切到 outdoor — wait DOM, init Amap
      await new Promise(r => setTimeout(r, 100))
      initOutdoorMap()
    } else if (oldV === 'outdoor') {
      destroyOutdoorMap()
    }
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
.table-wrap {
  overflow: auto;
  max-height: calc(100vh - 280px);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px);
}
.device-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.device-table th, .device-table td {
  padding: 10px 12px; border-bottom: 1px solid var(--border-light, #e0e0e0); text-align: left;
}
.device-table thead { position: sticky; top: 0; z-index: 2; }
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
  position: sticky;
  bottom: 0;
  background: var(--bg, #fdfaf3);
  display: flex; align-items: center; gap: 8px; justify-content: flex-end;
  margin-top: 12px;
  padding: 10px 0 6px;
  border-top: 1px solid var(--border-light, #e0e0e0);
  font-size: 13px;
  z-index: 5;
}
.device-pagination {
  position: sticky;
  bottom: 0;
  background: var(--bg, #fdfaf3);
  margin-top: 12px;
  padding: 10px 12px;
  border-top: 1px solid var(--border-light, #e0e0e0);
  z-index: 5;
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

/* ── Phase B: 室外 GPS 模式 ───────────────────── */
/* (Sprint 2.5: outdoor-mode 由 outdoor-content 接管 flex row, 工具栏占据顶部) */
.outdoor-list {
  flex: 0 0 320px;
  background: var(--white, #fff);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px);
  padding: 12px; display: flex; flex-direction: column;
  overflow: hidden;
}
.outdoor-list h4 {
  margin: 0 0 12px; font-size: 14px; font-weight: 600;
  display: flex; align-items: center; gap: 8px;
}
.outdoor-count {
  background: var(--primary, #1976D2); color: #fff;
  padding: 1px 8px; border-radius: 10px; font-size: 11px;
}
.outdoor-empty {
  padding: 30px 12px; text-align: center; color: var(--text-3, #999);
  font-size: 13px;
}
.outdoor-hint { font-size: 12px; margin-top: 6px; }
.outdoor-list-items {
  flex: 1; overflow-y: auto; list-style: none; padding: 0; margin: 0;
}
.outdoor-list-item {
  display: flex; align-items: center; gap: 10px;
  padding: 10px 8px; border-bottom: 1px solid var(--border-light, #f0f0f0);
  cursor: pointer; transition: background .15s;
}
.outdoor-list-item:hover { background: rgba(25,118,210,.05); }
.outdoor-list-item:last-child { border-bottom: none; }
.outdoor-fallback-icon { font-size: 22px; width: 28px; text-align: center; }
.outdoor-item-meta { flex: 1; min-width: 0; }
.outdoor-item-name {
  font-size: 13px; font-weight: 500; color: var(--text, #333);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.outdoor-item-coords {
  font-size: 11px; color: var(--text-3, #999);
  font-family: var(--font-num, monospace);
}
.outdoor-item-status { flex-shrink: 0; }

.outdoor-map-wrap {
  flex: 1; position: relative;
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px); overflow: hidden;
}
.outdoor-map-container { width: 100%; height: 100%; }
.outdoor-tip {
  position: absolute; top: 12px; right: 12px;
  background: rgba(255,255,255,.95);
  padding: 6px 14px; border-radius: 16px;
  font-size: 12px; color: var(--text-2, #666);
  box-shadow: 0 1px 3px rgba(0,0,0,.1);
  z-index: 100; pointer-events: none;
}

/* AMap marker 自定义内容 */
:global(.omap-marker) {
  width: 36px; height: 36px;
  display: flex; align-items: center; justify-content: center;
  background: #fff; border: 2px solid var(--primary, #1976D2);
  border-radius: 50%;
  box-shadow: 0 2px 8px rgba(0,0,0,.2);
  cursor: pointer;
  transition: transform .15s;
}
:global(.omap-marker:hover) { transform: scale(1.15); }
:global(.omap-marker img) {
  width: 26px; height: 26px; object-fit: contain;
}
:global(.omap-marker-fallback) {
  background: var(--primary, #1976D2); color: #fff;
  font-size: 18px;
}


/* Sprint 2.4: outdoor 楼层叠加 + 拖拽 ghost + confirm card */
.outdoor-floor-overlay {
  position: absolute;
  pointer-events: none;
  z-index: 50;
}
.outdoor-floor-overlay-img {
  width: 100%; height: 100%;
  opacity: 0.85;
  object-fit: fill;
}
.outdoor-floor-outline {
  position: absolute;
  inset: 0;
  border: 2px dashed #f59e0b;  /* 黄色虚线 */
  pointer-events: none;
  z-index: 51;
}
.outdoor-drag-ghost {
  position: fixed;
  transform: translate(-50%, -50%);
  z-index: 9999;
  pointer-events: none;
  background: rgba(255, 255, 255, 0.95);
  border: 2px solid var(--primary, #d97757);
  border-radius: 8px;
  padding: 4px 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
  display: flex; flex-direction: column; align-items: center; gap: 2px;
  font-size: 12px;
}
.outdoor-drag-ghost.in-restricted {
  border-color: #ef4444;
  background: rgba(254, 226, 226, 0.95);
}
.outdoor-drag-name {
  font-size: 11px;
  color: #555;
  white-space: nowrap;
}
.outdoor-drag-warn {
  font-size: 10px;
  color: #dc2626;
  font-weight: 600;
}
.outdoor-list-item.is-dragging {
  opacity: 0.4;
}
.outdoor-confirm-card {
  position: fixed;
  transform: translate(10px, 10px);
  background: #fff;
  border: 1px solid var(--border, #ddd);
  border-radius: 6px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
  padding: 12px 16px;
  z-index: 10000;
  min-width: 240px;
}
.outdoor-confirm-card .cc-title {
  margin: 0 0 8px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text, #222);
}
.outdoor-confirm-card .cc-row {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 0;
  font-size: 13px;
}
.outdoor-confirm-card .cc-label {
  color: var(--text-2, #666);
  min-width: 40px;
}
.outdoor-confirm-card .cc-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px solid var(--border-light, #eee);
}
.outdoor-confirm-card .cc-btn {
  padding: 4px 12px;
  border: 1px solid var(--border, #ddd);
  background: #fff;
  border-radius: 4px;
  cursor: pointer;
  font-size: 12px;
}
.outdoor-confirm-card .cc-btn.primary {
  background: var(--primary, #d97757);
  color: #fff;
  border-color: var(--primary, #d97757);
}
.outdoor-confirm-card .cc-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* Sprint 2.4: outdoor marker DOM 渲染 + 状态机 */
.outdoor-marker {
  position: absolute;
  transform: translate(-50%, -100%);
  cursor: pointer;
  z-index: 100;
  background: #fff;
  border: 2px solid var(--primary, #d97757);
  border-radius: 6px;
  padding: 3px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.18);
  display: flex; flex-direction: column; align-items: center;
  transition: transform 0.1s, border-color 0.1s;
}
.outdoor-marker:hover {
  transform: translate(-50%, -100%) scale(1.1);
}
.outdoor-marker.is-editing {
  border-color: #fbbf24;
  border-style: dashed;
}
.outdoor-marker.is-following {
  pointer-events: none;
  opacity: 0.85;
}
.outdoor-marker-fallback {
  font-size: 22px;
}
.outdoor-marker-note {
  position: absolute;
  top: 100%;
  left: 50%;
  transform: translate(-50%, 4px);
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: 4px;
  padding: 2px 6px;
  font-size: 11px;
  color: var(--text, #333);
  white-space: nowrap;
  z-index: 90;
}

.outdoor-info-card {
  position: fixed;
  transform: translate(10px, -50%);
  background: #fff;
  border: 1px solid var(--border, #ddd);
  border-radius: 8px;
  padding: 10px 14px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
  z-index: 9999;
  min-width: 220px;
}
.outdoor-info-card .ic-row {
  display: flex; align-items: center; gap: 6px;
  padding: 2px 0;
  font-size: 12px;
}
.outdoor-info-card .ic-row.muted.sm {
  color: var(--text-2, #666);
  font-size: 11px;
}
.outdoor-info-card .ic-close {
  position: absolute; top: 4px; right: 6px;
  background: none; border: none; cursor: pointer;
  font-size: 14px; color: #999;
}

.outdoor-ctx-menu {
  position: fixed;
  background: #fff;
  border: 1px solid var(--border, #ddd);
  border-radius: 6px;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.18);
  z-index: 9999;
  min-width: 140px;
  padding: 4px 0;
}
.outdoor-ctx-menu .ctx-item {
  padding: 6px 14px;
  font-size: 12px;
  cursor: pointer;
  display: flex; align-items: center; gap: 6px;
}
.outdoor-ctx-menu .ctx-item:hover {
  background: var(--surface-hover, #f5f5f5);
}
.outdoor-ctx-menu .ctx-item.ctx-danger { color: #dc2626; }
.outdoor-ctx-menu .ctx-item.ctx-danger:hover { background: #fee2e2; }

/* Sprint 2.4: outdoor 列表位置描述 + highlight + chip */
.outdoor-item-loc-desc {
  font-size: 11px;
  color: var(--text-2, #888);
  margin-top: 2px;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.status-chip {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 8px;
  font-size: 10px;
  font-weight: 500;
}
.chip-ok {
  background: rgba(76, 175, 80, 0.15);
  color: #2e7d32;
}
.chip-warn {
  background: rgba(255, 152, 0, 0.15);
  color: #e65100;
}
.outdoor-list-item.is-calibrated {
  background: rgba(76, 175, 80, 0.04);
}
.outdoor-list-item.is-calibrated:hover {
  background: rgba(76, 175, 80, 0.08);
}
@keyframes outdoor-highlight-pulse {
  0%, 100% { transform: translate(-50%, -100%) scale(1); box-shadow: 0 2px 8px rgba(0,0,0,.18); }
  50% { transform: translate(-50%, -100%) scale(1.4); box-shadow: 0 0 0 8px rgba(217, 119, 87, 0.4); }
}
.outdoor-marker.highlight-pulse {
  animation: outdoor-highlight-pulse 0.6s ease-in-out 4;
  z-index: 200 !important;
}

/* Sprint 2.5: confirm card input + outdoor bm marker */
.outdoor-confirm-card .cc-input {
  flex: 1;
  padding: 4px 8px;
  border: 1px solid var(--border, #ddd);
  border-radius: 4px;
  font-size: 12px;
}
.outdoor-bm-marker {
  border-color: #6366f1;  /* 紫色边 区分 */
}

/* Sprint 2.5: pane-tabs 与 FloorCalibrationView 视觉一致 */
.outdoor-list .pane-tabs {
  display: flex;
  gap: 4px;
  padding: 0 6px 8px;
  border-bottom: 1px solid var(--border-light, #e8e8e8);
  margin-bottom: 8px;
}
.outdoor-list .pane-tab {
  flex: 1;
  padding: 6px 8px;
  white-space: nowrap;
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  color: var(--text-2, #666);
  font-size: 13px;
  cursor: pointer;
  display: flex; align-items: center; justify-content: center; gap: 6px;
  transition: color 0.15s, border-color 0.15s;
}
.outdoor-list .pane-tab:hover { color: var(--text, #333); }
.outdoor-list .pane-tab.active {
  color: var(--primary, #d97757);
  border-bottom-color: var(--primary, #d97757);
  font-weight: 500;
}
.outdoor-list .pane-tab .count-badge {
  background: rgba(217, 119, 87, 0.12);
  color: var(--primary, #d97757);
  padding: 1px 6px;
  border-radius: 8px;
  font-size: 11px;
}
.outdoor-list .pane-tab:not(.active) .count-badge {
  background: var(--surface-hover, #f0f0f0);
  color: var(--text-3, #999);
}

/* Sprint 2.5: outdoor 标识物列表 bm-group-* 样式 (与 FloorCalibrationView 一致) */
.outdoor-list .bm-group-header {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 10px; cursor: pointer;
  font-weight: 500; color: var(--text-2, #555);
  font-size: 12px;
  background: var(--surface, #f7f7f7);
  border-radius: 4px; margin: 4px 6px 2px;
  user-select: none;
}
.outdoor-list .bm-group-header:hover { background: var(--border-light, #f0f0f0); }
.outdoor-list .bm-chev {
  transition: transform 0.15s; flex-shrink: 0;
}
.outdoor-list .bm-chev.collapsed { transform: rotate(-90deg); }
.outdoor-list .bm-group-dot {
  width: 8px; height: 8px; border-radius: 50%;
  flex-shrink: 0;
}
.outdoor-list .bm-group-name { flex: 1; }
.outdoor-list .bm-group-count { color: var(--text-3, #999); font-size: 11px; }
.outdoor-list .outdoor-list-item.bm-item { padding-left: 24px; }

/* 室外工具栏 */
.outdoor-toolbar {
  display: flex; align-items: center; gap: 12px;
  padding: 6px 14px;
  background: #fafbfc;
  border-bottom: 1px solid var(--border-light, #e0e0e0);
  font-size: 13px;
  flex-wrap: wrap;
}
.otb-label { color: var(--text-2, #666); font-weight: 500; }
.otb-checkbox {
  display: inline-flex; align-items: center; gap: 4px;
  cursor: pointer;
  color: var(--text, #333);
}
.otb-hint { color: var(--text-3, #999); font-size: 11px; }
/* outdoor-mode 原本是 flex row (aside + map), 加 toolbar 后用 outdoor-content 包裹保持左右 */
.outdoor-mode {
  display: flex; flex-direction: column;
  height: calc(100vh - 280px); min-height: 400px;
}
.outdoor-content {
  flex: 1; display: flex; gap: 12px; min-height: 0;
}

/* 聚合气泡 */
.outdoor-cluster-bubble {
  position: absolute;
  left: 50%; top: 50%;
  transform: translate(-50%, -50%);
  z-index: 110;
  cursor: pointer;
  background: rgba(217, 119, 87, 0.92);
  color: #fff;
  border-radius: 50px;
  padding: 8px 16px;
  display: flex; flex-direction: column; align-items: center;
  font-weight: 600;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
}
.outdoor-cluster-bubble:hover { background: rgba(217, 119, 87, 1); }
.outdoor-cluster-inner { font-size: 18px; }
.outdoor-cluster-label { font-size: 10px; font-weight: 400; opacity: 0.9; }
</style>
