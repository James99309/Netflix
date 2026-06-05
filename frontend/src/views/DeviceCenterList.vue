<!--
  DeviceCenterList.vue (重构 2026-05-23)
  设备中心 / 列表页

  布局:
    顶部面包屑
    设备类型 Tabs (按 device.device_type 动态生成 + count)
    每 Tab 独立筛选: 搜索/系统/状态/楼层
    表格 (白色背景):
      序号 | 名称 | 设备ID | IP | 类型 | 系统 | 状态 | 位置(区域-楼层) | 描述 | 最近通讯 | 操作
    NfPagination 吸底

  行操作: 📍位置弹窗 / 详情抽屉 (readonly)

  数据源:
    GET /api/devices?project_id=  (一次性拉项目全部设备, 前端按 type 分 Tab + 筛选)
    GET /api/systems / /api/areas (含 floors) / /api/gateways / /api/product-types
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '设备中心' }, { label: '设备列表' }]" />
      <div class="dc-head"><span class="page-title">设备列表</span></div>

      <!-- 设备类型 Tabs -->
      <div class="tabs-bar">
        <button v-for="t in typeTabs" :key="t.key"
                class="tab-btn"
                :class="{ active: activeType === t.key }"
                @click="onSelectType(t.key)">
          <span class="t-name">{{ t.label }}</span>
          <span class="tab-num">{{ t.count }}</span>
        </button>
        <div v-if="!typeTabs.length" class="no-types">暂无设备</div>
      </div>

      <!-- 每 Tab 内独立筛选 -->
      <div class="filters">
        <input v-model="search" placeholder="🔍 搜索名称 / IP / 型号" class="ctrl" />
        <select v-model="systemFilter" class="ctrl" @change="resetPage">
          <option :value="null">系统: 全部</option>
          <option v-for="s in systems" :key="s.id" :value="s.id">{{ s.name }}</option>
        </select>
        <select v-model="statusFilter" class="ctrl" @change="resetPage">
          <option value="">状态: 全部</option>
          <option value="online">在线</option>
          <option value="offline">离线</option>
          <option value="fault">故障</option>
        </select>
        <select v-model="areaFilter" class="ctrl" @change="onAreaChange">
          <option :value="null">区域: 全部</option>
          <option v-for="a in areas" :key="a.id" :value="a.id">{{ a.name }}</option>
        </select>
        <select v-model="floorFilter" class="ctrl"
                :disabled="!areaFilter || !floorsOfArea.length"
                @change="resetPage">
          <option :value="null">楼层: {{ areaFilter ? '全部' : '(先选区域)' }}</option>
          <option v-for="f in floorsOfArea" :key="f.id" :value="f.id">{{ f.name }}</option>
        </select>
        <span class="f-count">{{ filteredDevices.length }} 条结果</span>
      </div>
    </template>

    <!-- 表格 (tbl-wrap 直接做滚动容器, 表头 sticky 相对它锁定; 同通话录音 verified 结构) -->
    <div class="tbl-wrap">
      <table class="loc-tbl">
          <thead>
            <tr>
              <th class="th-idx">#</th>
              <th>设备名称</th>
              <th>设备ID</th>
              <th>设备IP</th>
              <th>所属系统</th>
              <th>状态</th>
              <th>位置(区域-楼层)</th>
              <th>位置描述</th>
              <th>最近通讯</th>
              <th class="th-act">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(d, i) in pagedDevices" :key="d.id"
                :class="{ highlight: highlightId && d.id === highlightId }">
              <td class="td-idx">{{ (page - 1) * pageSize + i + 1 }}</td>
              <td class="td-name">{{ d.name }}</td>
              <td class="td-mono">{{ userDeviceId(d) }}</td>
              <td class="td-mono">{{ d.device_ip || '—' }}</td>
              <td>{{ systemName(d.system_id) }}</td>
              <td>
                <span class="status-badge" :class="d.status">{{ statusLabel(d.status) }}</span>
              </td>
              <td>{{ locationAreaFloor(d) }}</td>
              <td class="td-desc">{{ d.location_desc || d.location || '—' }}</td>
              <td class="td-mono">{{ formatTime(d.last_seen_at) }}</td>
              <td class="td-act">
                <button class="action-link" @click="openLocation(d)" title="查看位置">
                  <MapPin :size="13" />
                </button>
                <button class="action-link" @click="openDetail(d)">详情</button>
              </td>
            </tr>
            <tr v-if="!pagedDevices.length">
              <td colspan="10" class="empty-tip">该类型下暂无匹配设备</td>
            </tr>
          </tbody>
      </table>
    </div>

    <template #bottom>
      <NfPagination
        v-model:page="page"
        v-model:page-size="pageSize"
        :total="filteredDevices.length" />
    </template>

    <DeviceLocationDialog
      v-model:visible="locVisible"
      :device="locDevice"
      :floors="allFloors" />

    <DeviceDetailDrawer
      v-model:visible="drawerVisible"
      :device="drawerDevice"
      :areas="areas"
      :systems="systems"
      :gateways="gateways"
      :product-types="productTypes"
      :readonly="true"
      view-mode="user" /><!-- DDP-S2: 前台抽屉走 user 视角 (字典锚+过滤 suppressed/affects_health) -->
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { storeToRefs } from 'pinia'
import { useProjectStore } from '../stores/project'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfPagination from '../components/NfPagination.vue'
import DeviceLocationDialog from '../components/DeviceLocationDialog.vue'
import DeviceDetailDrawer from '../components/DeviceDetailDrawer.vue'
import { MapPin } from 'lucide-vue-next'
import { api } from '../api'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const { currentProjectId } = storeToRefs(projectStore)

// === 状态 ===
const allDevices = ref([])  // 项目内全部设备 (一次拉)
const systems = ref([])
const areas = ref([])
const gateways = ref([])
const productTypes = ref([])

// 当前 active 设备类型 tab
const activeType = ref(route.query.type || '')

// 每 tab 独立筛选 (URL query 同步)
const search = ref(route.query.search || '')
const systemFilter = ref(route.query.system_id ? Number(route.query.system_id) : null)
const statusFilter = ref(route.query.status || '')
const areaFilter = ref(route.query.area_id ? Number(route.query.area_id) : null)
const floorFilter = ref(route.query.floor_id ? Number(route.query.floor_id) : null)
const page = ref(Number(route.query.page) || 1)
const pageSize = ref(Number(route.query.page_size) || 15)
const highlightId = ref(route.query.highlight ? Number(route.query.highlight) : null)

// 弹窗/抽屉
const locVisible = ref(false)
const locDevice = ref(null)
const drawerVisible = ref(false)
const drawerDevice = ref(null)

// === 派生 ===
const allFloors = computed(() => {
  const out = []
  for (const a of areas.value) {
    for (const f of (a.floors || [])) {
      out.push({ ...f, areaName: a.name })
    }
  }
  return out
})

// 类型 tabs - 与系统管理-设备管理 (Devices.vue) 完全一致:
//   来源 = productTypes 的 distinct product_type (即使设备数=0 的类型也显示)
//   顺序 = STAT_TYPE_ORDER 前置 + 其余字母序追加
//   count = allDevices 里 d.type === t 的计数
const TYPE_ALL = '__all__'
const STAT_TYPE_ORDER = ['信道机', '近端机', '远端机', '天线', '信标']
const typeTabs = computed(() => {
  // distinct product_type 来源 (与 Devices.vue DEVICE_TYPES_RAW 一致)
  const set = new Set()
  for (const p of productTypes.value) {
    if (p && p.product_type) set.add(p.product_type)
  }
  const all = [...set]
  const inOrder = STAT_TYPE_ORDER.filter(t => all.includes(t))
  const rest = all.filter(t => !STAT_TYPE_ORDER.includes(t)).sort()
  const ordered = [...inOrder, ...rest]
  return [
    { key: TYPE_ALL, label: '全部', count: allDevices.value.length },
    ...ordered.map(t => ({
      key: t, label: t,
      count: allDevices.value.filter(d => d.type === t).length,
    })),
  ]
})

// product_type lookup (按 id) — 用于搜索"型号"匹配
const productTypeById = computed(() => {
  const m = {}
  for (const pt of productTypes.value) m[pt.id] = pt
  return m
})

// 当前 tab 内的设备 + 筛选 + 排序
const filteredDevices = computed(() => {
  let list = allDevices.value
  // 1) tab 类型过滤 (TYPE_ALL='__all__' 时不过滤)
  if (activeType.value && activeType.value !== TYPE_ALL) {
    list = list.filter(d => (d.type || '未分类') === activeType.value)
  }
  // 2) 系统过滤
  if (systemFilter.value != null) {
    list = list.filter(d => d.system_id === systemFilter.value)
  }
  // 3) 状态过滤
  if (statusFilter.value) {
    list = list.filter(d => d.status === statusFilter.value)
  }
  // 4) 区域 + 楼层 二级过滤
  if (floorFilter.value != null) {
    list = list.filter(d => d.floor_id === floorFilter.value)
  } else if (areaFilter.value != null) {
    // 仅选区域: 该区域下任一楼层的设备 或 area_id 直接挂在区域上
    const floorIds = (areas.value.find(a => a.id === areaFilter.value)?.floors || []).map(f => f.id)
    list = list.filter(d =>
      d.area_id === areaFilter.value ||
      (d.floor_id != null && floorIds.includes(d.floor_id))
    )
  }
  // 5) 搜索 (名称/IP/型号)
  if (search.value.trim()) {
    const kw = search.value.trim().toLowerCase()
    list = list.filter(d => {
      if ((d.name || '').toLowerCase().includes(kw)) return true
      if ((d.device_code || '').toLowerCase().includes(kw)) return true
      if ((d.device_ip || '').toLowerCase().includes(kw)) return true
      if ((d.sn || '').toLowerCase().includes(kw)) return true
      const pt = productTypeById.value[d.product_type_id]
      if (pt) {
        if ((pt.model || '').toLowerCase().includes(kw)) return true
        if ((pt.name || '').toLowerCase().includes(kw)) return true
      }
      return false
    })
  }
  // 6) 在线优先 + 名称排序
  const order = { online: 0, fault: 1, offline: 2 }
  return [...list].sort((a, b) => {
    const oa = order[a.status] ?? 99
    const ob = order[b.status] ?? 99
    if (oa !== ob) return oa - ob
    return (a.name || '').localeCompare(b.name || '', 'zh')
  })
})

const pagedDevices = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return filteredDevices.value.slice(start, start + pageSize.value)
})

// === helpers ===
function systemName(sid) {
  if (!sid) return '—'
  return systems.value.find(s => s.id === sid)?.name || `#${sid}`
}

function statusLabel(s) {
  return ({ online: '在线', offline: '离线', fault: '故障' })[s] || (s || '—')
}

// 用户在创建设备时设定的 ID — 信道机=repeater_id, 对讲机=talkie_id, 其他类型无
function userDeviceId(d) {
  if (d.type === '对讲机') return d.talkie_id ?? '—'
  if (d.type === '信道机') return d.repeater_id ?? '—'
  return '—'
}

// 楼层下拉: 选了区域后只显示该区域下的楼层
const floorsOfArea = computed(() => {
  if (areaFilter.value == null) return []
  const a = areas.value.find(x => x.id === areaFilter.value)
  return a ? (a.floors || []) : []
})

function onAreaChange() {
  // 切区域时清空楼层选择, 避免之前选的楼层不在新区域里造成异常
  floorFilter.value = null
  resetPage()
}

function locationAreaFloor(d) {
  // 优先按 floor 反查 area; 若只有 area 也显示
  if (d.floor_id) {
    for (const a of areas.value) {
      const fl = (a.floors || []).find(f => f.id === d.floor_id)
      if (fl) return `${a.name} - ${fl.name}`
    }
  }
  if (d.area_id) {
    const a = areas.value.find(x => x.id === d.area_id)
    if (a) return a.name
  }
  return '—'
}

function formatTime(t) {
  if (!t) return '—'
  const d = new Date(t)
  if (isNaN(d.getTime())) return '—'
  const diff = Date.now() - d.getTime()
  if (diff < 60_000) return '刚刚'
  if (diff < 3600_000) return `${Math.floor(diff / 60_000)} 分钟前`
  if (diff < 86_400_000) return `${Math.floor(diff / 3600_000)} 小时前`
  return d.toLocaleString('zh-CN', { hour12: false }).slice(5, 16)
}

function resetPage() { page.value = 1; syncUrl() }

function syncUrl() {
  router.replace({
    query: {
      type: activeType.value || undefined,
      search: search.value || undefined,
      status: statusFilter.value || undefined,
      system_id: systemFilter.value ?? undefined,
      area_id: areaFilter.value ?? undefined,
      floor_id: floorFilter.value ?? undefined,
      page: page.value === 1 ? undefined : page.value,
      page_size: pageSize.value === 15 ? undefined : pageSize.value,
      highlight: highlightId.value ?? undefined,
    },
  })
}

function onSelectType(type) {
  if (activeType.value === type) return
  activeType.value = type
  // 切 tab 重置 page (但保留其他筛选, 因为用户可能要在新 tab 里继续按系统/状态过滤)
  page.value = 1
  syncUrl()
}

function openLocation(d) { locDevice.value = d; locVisible.value = true }
function openDetail(d)   { drawerDevice.value = d; drawerVisible.value = true }

// === 加载 ===
async function loadDevices() {
  if (!currentProjectId.value) return
  const params = new URLSearchParams({ project_id: String(currentProjectId.value), view_mode: 'user' })  // DDP-S2 显式 user
  try {
    const r = await api.get(`/api/devices?${params.toString()}`)
    allDevices.value = Array.isArray(r) ? r : (r.items || [])
    // 第一次 mount 时若 activeType 为空, 默认选"全部"
    if (!activeType.value) {
      activeType.value = TYPE_ALL
      syncUrl()
    }
  } catch (e) {
    console.error('[DeviceCenterList] loadDevices failed', e)
    allDevices.value = []
  }
}

async function loadAux() {
  const pid = currentProjectId.value
  if (!pid) return
  try {
    const [s, a, g, pt] = await Promise.all([
      api.get(`/api/systems?project_id=${pid}`).catch(() => []),
      api.get(`/api/areas?project_id=${pid}`).catch(() => []),
      api.get(`/api/gateways?project_id=${pid}`).catch(() => []),
      api.get(`/api/product-types`).catch(() => []),
    ])
    systems.value = Array.isArray(s) ? s : (s.items || [])
    areas.value = Array.isArray(a) ? a : (a.items || [])
    gateways.value = Array.isArray(g) ? g : (g.items || [])
    productTypes.value = Array.isArray(pt) ? pt : (pt.items || [])
  } catch (e) { console.error(e) }
}

// 搜索 debounce
let searchTimer = null
watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(resetPage, 300)
})

watch([page, pageSize, systemFilter, statusFilter, areaFilter, floorFilter, activeType, highlightId], syncUrl)

onMounted(async () => {
  await loadAux()
  await loadDevices()
})
</script>

<style scoped>
/* === 根容器 === */
.dc-list { display: flex; flex-direction: column; gap: 10px; height: 100%; min-height: 0; font-family: var(--font-cn); }
:deep(.pg-scroll) { padding: 12px 16px !important; background: var(--surface, #f9fafb); }

/* === 标题行 === */
.dc-head { display:flex; align-items:center; gap:8px; padding:8px 0 12px; font-family:var(--font-cn); }
.page-title { font-size:15px; font-weight:600; color:var(--text); font-family:var(--font-cn); }

/* === 类型 Tabs === */
.tabs-bar { display:flex; gap:4px; align-items:center; border-bottom:1px solid var(--border-light); margin:0 0 12px; flex-wrap:wrap; }
.tab-btn { display:inline-flex; align-items:center; gap:6px; padding:10px 16px; border:none; background:transparent; font-size:13px; color:var(--text-3); cursor:pointer; border-bottom:2px solid transparent; margin-bottom:-1px; font-family:var(--font-cn); }
.tab-btn.active { color:var(--text); font-weight:600; border-bottom-color:var(--accent); }
.tab-num { display:inline-flex; align-items:center; justify-content:center; min-width:18px; height:18px; padding:0 6px; border-radius:9px; background:var(--surface); font-size:11px; color:var(--text-3); }
.tab-btn.active .tab-num { background:var(--accent-bg, rgba(6,182,212,.12)); color:var(--accent); }
.no-types { padding: 12px; color: var(--text-3); font-style: italic; }

/* === 筛选行 === */
.filters { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; flex-shrink: 0; }
.ctrl { display:inline-flex; align-items:center; gap:6px; height:32px; padding:0 12px; border-radius:var(--radius-sm); border:1px solid var(--border); background:var(--white); color:var(--text); font-size:13px; font-family:var(--font-cn); cursor:pointer; }
.ctrl:hover { background:var(--surface); }
input.ctrl { min-width: 220px; }
.f-count { font-size: 12px; color: var(--text-3); margin-left: auto; }

/* === 表格 === */
.tbl-wrap {
  height: 100%; overflow: auto;
  border: 1px solid var(--border-light);
  border-radius: 8px;
  font-family: var(--font-cn);
}
.loc-tbl { width:100%; border-collapse:separate; border-spacing:0; font-size:13px; font-family:var(--font-cn); background:var(--white); min-width: 900px; }
.loc-tbl thead th { position:sticky; top:0; z-index:1; background:var(--surface); text-align:left; font-weight:600; font-size:12px; color:var(--text-3); padding:10px; border-bottom:1px solid var(--border-light); white-space:nowrap; }
.loc-tbl tbody td { padding:10px; border-bottom:1px solid var(--border-light); color:var(--text); background:var(--white); white-space:nowrap; }
.loc-tbl tbody tr:hover td { background:var(--surface-hover, var(--surface)); }
.loc-tbl tr.highlight td { background: rgba(6,182,212,.06) !important; }
.loc-tbl tr.highlight:hover td { background: rgba(6,182,212,.11) !important; }
.th-idx, .td-idx { width: 1%; color: var(--text-3); font-weight: 500; text-align: center; }
.th-act { width: 1%; }
.td-name { font-weight: 500; }
.td-mono { font-family: ui-monospace, monospace; font-size: 12px; color: var(--text-3); }
.td-desc { max-width: 220px; overflow: hidden; text-overflow: ellipsis; }
.td-act { display: flex; gap: 4px; align-items: center; }

/* === 状态胶囊 === */
.status-badge { display:inline-flex; align-items:center; gap:5px; padding:2px 9px; border-radius:12px; font-size:11.5px; font-weight:550; white-space:nowrap; }
.status-badge::before { content:''; width:6px; height:6px; border-radius:50%; }
.status-badge.online { background:var(--success-bg); color:var(--success); }
.status-badge.online::before { background:var(--success); }
.status-badge.fault { background:#fef2f2; color:#b91c1c; }
.status-badge.fault::before { background:#ef4444; }
.status-badge.offline { background:var(--surface); color:var(--text-3); }
.status-badge.offline::before { background:var(--text-3); }

/* === 行操作按钮 === */
.action-link { font-size:12.5px; font-weight:500; color:var(--accent); cursor:pointer; padding:4px 8px; border-radius:4px; background:none; border:none; font-family:var(--font-cn); display:inline-flex; align-items:center; gap:4px; white-space:nowrap; }
.td-act { flex-wrap: nowrap; }
.action-link:hover { background:var(--surface); }

.empty-tip { text-align: center; color: var(--text-3); padding: 40px 0 !important; }
</style>
