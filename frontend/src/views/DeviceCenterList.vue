<!--
  DeviceCenterList.vue (S2-3, 2026-05-23)
  设备中心 / 列表页

  布局:
    顶部 SystemSegmented (与概览页同款)
    过滤栏: 搜索框 + 状态 + 类型 + 楼层 下拉
    设备表格 (勾选 / 名称 / SN / 类型 / 系统 / 状态 / 位置 / 最后通讯 / 操作)
    NfPagination 吸底
    选中 >0 时浮出 "批量加入看板" 操作条

  行操作:
    📍位置 → DeviceLocationDialog
    详情 → DeviceDetailDrawer (readonly)

  数据源:
    GET /api/devices?project_id=&system_id=&type=&status=&area_id=  (后端过滤)
    GET /api/systems?project_id=  (segmented)
    GET /api/areas?project_id=    (含 floors)
    GET /api/product-types        (类型选项)
    GET /api/gateways?project_id= (详情抽屉需要)
-->
<template>
  <PageLayout>
    <template #top>
      <div class="dc-list-top">
        <NfBreadcrumb :items="[{ label: '设备中心' }, { label: '列表' }]" />
      </div>
    </template>

    <div class="dc-list">
      <SystemSegmented v-model="systemId" @update:modelValue="onSysChange" />

      <div class="filters">
        <input v-model="search" placeholder="搜索 名称/SN" class="f-input" />
        <select v-model="status" class="f-select" @change="resetPage">
          <option value="">状态: 全部</option>
          <option value="online">在线</option>
          <option value="offline">离线</option>
          <option value="fault">故障</option>
        </select>
        <select v-model="deviceType" class="f-select" @change="resetPage">
          <option value="">类型: 全部</option>
          <option v-for="t in typeOptions" :key="t" :value="t">{{ t }}</option>
        </select>
        <select v-model="floorIdFilter" class="f-select" @change="resetPage">
          <option :value="null">楼层: 全部</option>
          <option v-for="f in allFloors" :key="f.id" :value="f.id">{{ f.areaName }} - {{ f.name }}</option>
        </select>
        <span class="f-count">{{ filteredDevices.length }} 条结果</span>
      </div>

      <div class="tbl-wrap">
        <table class="dev-tbl">
          <thead>
            <tr>
              <th class="th-sel">
                <input type="checkbox" :checked="allPageSelected" @change="toggleAllPage" />
              </th>
              <th>名称</th>
              <th>SN</th>
              <th>类型</th>
              <th>系统</th>
              <th>状态</th>
              <th>位置</th>
              <th>最后通讯</th>
              <th class="th-act">操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="d in pagedDevices" :key="d.id" :class="{ highlight: highlightId && d.id === highlightId }">
              <td><input type="checkbox" v-model="selected" :value="d.id" /></td>
              <td class="td-name">{{ d.name }}</td>
              <td class="td-mono">{{ d.sn || '—' }}</td>
              <td>{{ d.device_type || '—' }}</td>
              <td>{{ systemName(d.system_id) }}</td>
              <td>
                <span class="status-dot" :class="`s-${d.status}`"></span>
                <span class="status-text">{{ statusLabel(d.status) }}</span>
              </td>
              <td class="td-loc">{{ d.location_desc || '—' }}</td>
              <td class="td-mono">{{ formatTime(d.last_seen_at) }}</td>
              <td class="td-act">
                <button class="btn-icon" @click="openLocation(d)" title="查看位置">
                  <MapPin :size="14" />
                </button>
                <button class="btn-link" @click="openDetail(d)">详情</button>
              </td>
            </tr>
            <tr v-if="!pagedDevices.length">
              <td colspan="9" class="empty-tip">暂无匹配设备</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <template #bottom>
      <div class="dc-bottom">
        <Transition name="fade">
          <div v-if="selected.length" class="batch-bar">
            <span class="batch-info">已选 <b>{{ selected.length }}</b> 个设备</span>
            <button class="ctrl ctrl-ghost" @click="selected = []">清空</button>
            <button class="ctrl ctrl-primary" @click="batchAddToDashboard">
              <Plus :size="14" /> 批量加入看板
            </button>
          </div>
        </Transition>
        <NfPagination
          v-model:page="page"
          v-model:page-size="pageSize"
          :total="filteredDevices.length" />
      </div>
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
      :readonly="true" />

    <BatchAddToDashboardDialog
      :visible="batchDialogVisible"
      :device-ids="selected"
      @close="batchDialogVisible = false"
      @done="onBatchDone" />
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
import SystemSegmented from '../components/SystemSegmented.vue'
import DeviceLocationDialog from '../components/DeviceLocationDialog.vue'
import DeviceDetailDrawer from '../components/DeviceDetailDrawer.vue'
import BatchAddToDashboardDialog from '../components/BatchAddToDashboardDialog.vue'
import { MapPin, Plus } from 'lucide-vue-next'
import { api } from '../api'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const { currentProjectId } = storeToRefs(projectStore)

// 过滤/分页状态
const systemId = ref(route.query.system_id ? Number(route.query.system_id) : null)
const search = ref(route.query.search || '')
const status = ref(route.query.status || '')
const deviceType = ref(route.query.type || '')
const floorIdFilter = ref(route.query.floor_id ? Number(route.query.floor_id) : null)
const page = ref(Number(route.query.page) || 1)
const pageSize = ref(Number(route.query.page_size) || 15)
const highlightId = ref(route.query.highlight ? Number(route.query.highlight) : null)

// 数据
const devices = ref([])
const systems = ref([])
const areas = ref([])
const gateways = ref([])
const productTypes = ref([])
const selected = ref([])

// 弹窗/抽屉
const locVisible = ref(false)
const locDevice = ref(null)
const drawerVisible = ref(false)
const drawerDevice = ref(null)
const batchDialogVisible = ref(false)   // S6: 批量加入看板 dialog

// 派生
const allFloors = computed(() => {
  const out = []
  for (const a of areas.value) {
    for (const f of (a.floors || [])) {
      out.push({ ...f, areaName: a.name })
    }
  }
  return out
})

const typeOptions = computed(() => {
  return [...new Set(devices.value.map(d => d.device_type).filter(Boolean))].sort()
})

const filteredDevices = computed(() => {
  let list = devices.value
  // 后端已过滤 system/type/status, 前端补 floor + search
  if (floorIdFilter.value != null) {
    list = list.filter(d => d.floor_id === floorIdFilter.value)
  }
  if (search.value.trim()) {
    const kw = search.value.trim().toLowerCase()
    list = list.filter(d =>
      (d.name || '').toLowerCase().includes(kw) ||
      (d.sn || '').toLowerCase().includes(kw)
    )
  }
  return list
})

const pagedDevices = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return filteredDevices.value.slice(start, start + pageSize.value)
})

const allPageSelected = computed(() => {
  if (!pagedDevices.value.length) return false
  return pagedDevices.value.every(d => selected.value.includes(d.id))
})

function toggleAllPage(e) {
  const ids = pagedDevices.value.map(d => d.id)
  if (e.target.checked) {
    selected.value = [...new Set([...selected.value, ...ids])]
  } else {
    selected.value = selected.value.filter(id => !ids.includes(id))
  }
}

function systemName(sid) {
  if (!sid) return '—'
  return systems.value.find(s => s.id === sid)?.name || `#${sid}`
}

function statusLabel(s) {
  return { online: '在线', offline: '离线', fault: '故障' }[s] || s || '—'
}

function formatTime(t) {
  if (!t) return '—'
  const d = new Date(t)
  if (isNaN(d.getTime())) return '—'
  const now = Date.now()
  const diff = now - d.getTime()
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return `${Math.floor(diff / 60000)} 分钟前`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)} 小时前`
  return d.toLocaleString('zh-CN', { hour12: false }).slice(5, 16)
}

function resetPage() { page.value = 1; syncUrl() }

function syncUrl() {
  router.replace({
    query: {
      system_id: systemId.value ?? undefined,
      search: search.value || undefined,
      status: status.value || undefined,
      type: deviceType.value || undefined,
      floor_id: floorIdFilter.value ?? undefined,
      page: page.value === 1 ? undefined : page.value,
      page_size: pageSize.value === 15 ? undefined : pageSize.value,
      highlight: highlightId.value ?? undefined,
    },
  })
}

function onSysChange(id) {
  systemId.value = id
  resetPage()
  reload()
}

async function reload() {
  if (!currentProjectId.value) return
  const params = new URLSearchParams()
  params.set('project_id', currentProjectId.value)
  if (systemId.value) params.set('system_id', systemId.value)
  if (status.value) params.set('status', status.value)
  if (deviceType.value) params.set('type', deviceType.value)
  try {
    const r = await api.get(`/api/devices?${params.toString()}`)
    devices.value = Array.isArray(r) ? r : (r.items || [])
  } catch (e) {
    console.error('[DeviceCenterList] reload failed', e)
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

function openLocation(d) { locDevice.value = d; locVisible.value = true }
function openDetail(d)   { drawerDevice.value = d; drawerVisible.value = true }

function batchAddToDashboard() {
  if (!selected.value.length) return
  batchDialogVisible.value = true
}

function onBatchDone({ dashboardId, count }) {
  // S6: 加入成功后清空选中 + 简单 toast (临时用 alert, 后续换 NfToast)
  selected.value = []
  alert(`已加入 ${count} 张卡片到看板`)
}

// 搜索 debounce
let searchTimer = null
watch(search, () => {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => { resetPage() }, 300)
})

watch([page, pageSize, systemId, status, deviceType, floorIdFilter, highlightId], syncUrl)

onMounted(async () => {
  await loadAux()
  await reload()
})
</script>

<style scoped>
.dc-list-top { display: flex; justify-content: space-between; align-items: center; }
.dc-list { padding: 0; display: flex; flex-direction: column; gap: 10px; height: 100%; min-height: 0; }
:deep(.pg-scroll) { padding: 12px 16px !important; }

.filters { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.f-input { padding: 6px 10px; border: 1px solid var(--border, #e5e7eb); border-radius: 4px; background: var(--card-bg, #fff); font-size: 13px; min-width: 200px; }
.f-select { padding: 6px 10px; border: 1px solid var(--border, #e5e7eb); border-radius: 4px; background: var(--card-bg, #fff); font-size: 13px; cursor: pointer; }
.f-count { font-size: 12px; color: var(--text-muted, #6b7280); margin-left: auto; }

.tbl-wrap { flex: 1; min-height: 0; overflow: auto; background: var(--card-bg, #fff); border: 1px solid var(--border, #e5e7eb); border-radius: 8px; }
.dev-tbl { width: 100%; border-collapse: collapse; font-size: 13px; }
.dev-tbl thead { position: sticky; top: 0; background: var(--bg-hover, #f9fafb); z-index: 1; }
.dev-tbl th, .dev-tbl td { padding: 8px 12px; text-align: left; border-bottom: 1px solid var(--border, #e5e7eb); white-space: nowrap; }
.dev-tbl th { font-weight: 600; color: var(--text, #111827); font-size: 12px; }
.dev-tbl tr.highlight { background: rgba(59, 130, 246, 0.08); }
.th-sel, .th-act { width: 1%; }
.td-name { font-weight: 500; }
.td-mono { font-family: ui-monospace, monospace; font-size: 12px; color: var(--text-muted, #6b7280); }
.td-loc { max-width: 200px; overflow: hidden; text-overflow: ellipsis; }
.td-act { display: flex; gap: 4px; align-items: center; }

.status-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; vertical-align: middle; }
.s-online { background: #10b981; }
.s-offline { background: #9ca3af; }
.s-fault { background: #ef4444; }
.status-text { vertical-align: middle; }

.btn-icon {
  width: 26px; height: 26px;
  border: 1px solid var(--border, #e5e7eb);
  background: var(--card-bg, #fff);
  border-radius: 4px; cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center;
  color: var(--text-muted, #6b7280);
}
.btn-icon:hover { background: var(--bg-hover, #f9fafb); color: var(--primary, #3b82f6); }
.btn-link {
  background: transparent; border: none; color: var(--primary, #3b82f6);
  cursor: pointer; font-size: 13px; padding: 4px 6px;
}
.btn-link:hover { text-decoration: underline; }

.empty-tip { text-align: center; color: var(--text-muted, #9ca3af); padding: 40px 0 !important; }

.dc-bottom { display: flex; flex-direction: column; gap: 0; }
.batch-bar {
  display: flex; gap: 12px; align-items: center;
  padding: 8px 16px;
  background: rgba(59, 130, 246, 0.06);
  border-top: 1px solid var(--border, #e5e7eb);
  font-size: 13px;
}
.batch-info b { color: var(--primary, #3b82f6); font-weight: 600; }
.ctrl {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 5px 12px; border-radius: 4px; cursor: pointer; font-size: 13px;
  border: 1px solid var(--border, #d1d5db); background: var(--card-bg, #fff); color: var(--text, #111827);
}
.ctrl-ghost:hover { background: var(--bg-hover, #f9fafb); }
.ctrl-primary { background: var(--primary, #3b82f6); border-color: var(--primary, #3b82f6); color: white; }
.ctrl-primary:hover { opacity: 0.9; }

.fade-enter-from, .fade-leave-to { opacity: 0; transform: translateY(4px); }
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s, transform 0.2s; }
</style>