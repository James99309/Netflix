<!--
  DeviceCenterDashboard.vue (Sprint S3-3, 2026-05-23)
  设备中心 / 实时看板页

  布局:
    顶部: 面包屑 + 添加设备按钮
    Tab 栏 (DashboardTabs)
    卡片网格 (TelemetryCard, 每行 auto-fill minmax(280px, 1fr))
    空状态提示

  数据流 (S3-3 轮询版):
    - 看板列表 + 卡片元数据 -> useDashboardStore -> /api/dashboards
    - 卡片实时值 -> TelemetryCard 自轮询 /api/devices/<id>/telemetry/latest 每秒
    - S4 后 stream 化, 父分发 prop tick 给卡片

  设备名缓存 / metric 选项缓存:
    所有看板涉及到的 device 一次 GET /api/devices?ids=... (后端不支持) → 改为按需 GET /api/devices/<id>
    metric 选项: 第一次进卡片时拉一次 /api/devices/<id>/telemetry/metrics, 同设备共享
-->
<template>
  <PageLayout>
    <template #top>
      <div class="dc-dash-top">
        <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '设备中心' }, { label: '实时看板' }]" />
        <div class="dc-head">
          <span class="page-title">实时看板</span>
          <span class="spacer"></span>
          <button class="ctrl-primary"
                  @click="addDrawerVisible = true"
                  :disabled="!store.active.value">
            <Plus :size="14" /> 添加设备
          </button>
        </div>
      </div>
    </template>

    <div class="dc-dash" style="font-family:var(--font-cn)">
      <DashboardTabs
        :dashboards="store.dashboards.value"
        :active-id="store.activeId.value"
        @select="onSelectTab"
        @create="onCreateTab"
        @rename="(id, name) => store.rename(id, name)"
        @remove="onRemoveTab" />

      <div v-if="!store.loaded.value" class="empty-state">加载中…</div>
      <div v-else-if="!store.dashboards.value.length" class="empty-state">
        <Gauge :size="48" class="empty-ico" />
        <p>还没有看板，点击上方「新建」开始创建</p>
      </div>
      <div v-else-if="!store.active.value?.cards?.length" class="empty-state">
        <Activity :size="48" class="empty-ico" />
        <p>「{{ store.active.value.name }}」看板为空</p>
        <p class="hint">点击右上「+ 添加设备」开始监控</p>
      </div>
      <div v-else class="card-grid" :style="gridStyle">
        <TelemetryCard v-for="c in store.active.value.cards"
                       :key="c.id"
                       :card="c"
                       :device-name="deviceNames[c.device_id]"
                       :metric-options="metricOptionsCache[c.device_id] || []"
                       :tick="tickByKey[`${c.device_id}:${c.metric}`] || null"
                       @close="onRemoveCard(c.id)"
                       @expand="expandedCard = c"
                       @change-metric="m => store.patchCard(store.activeId.value, c.id, { metric: m })"
                       @change-mode="m => store.patchCard(store.activeId.value, c.id, { display_mode: m })" />
      </div>
    </div>

    <TelemetryCardExpanded
      :visible="!!expandedCard"
      :device-id="expandedCard?.device_id"
      :device-name="expandedCard ? deviceNames[expandedCard.device_id] : ''"
      :metric="expandedCard?.metric"
      :metric-options="expandedCard ? (metricOptionsCache[expandedCard.device_id] || []) : []"
      @close="expandedCard = null"
      @change-metric="onExpandedChangeMetric" />

    <AddDevicesDrawer
      :visible="addDrawerVisible"
      :existing-device-ids="existingDeviceIds"
      @close="addDrawerVisible = false"
      @submit="onAddSubmit" />
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import DashboardTabs from '../components/DashboardTabs.vue'
import TelemetryCard from '../components/TelemetryCard.vue'
import AddDevicesDrawer from '../components/AddDevicesDrawer.vue'
import TelemetryCardExpanded from '../components/TelemetryCardExpanded.vue'
import { useDashboardStore } from '../composables/useDashboardStore'
import { useTelemetryStream } from '../composables/useTelemetryStream'
import { Plus, Gauge, Activity } from 'lucide-vue-next'
import { api } from '../api'

const store = useDashboardStore()
const addDrawerVisible = ref(false)
const expandedCard = ref(null)         // S5: 当前放大的 card 对象 (null = 未打开)
const deviceNames = ref({})            // { device_id: name }
const metricOptionsCache = ref({})     // { device_id: [{param_code, param_name, unit}] }

const existingDeviceIds = computed(() => {
  const ids = (store.active.value?.cards || []).map(c => c.device_id)
  return new Set(ids)
})

// 动态列数: N<=4 时 N 列均分整行; N>=5 固定 4 列, 多余换到下一行
const gridStyle = computed(() => {
  const n = (store.active.value?.cards || []).length
  const cols = Math.min(n || 1, 4)
  return { gridTemplateColumns: `repeat(${cols}, minmax(0, 1fr))` }
})

// S4-3: SSE 实时流 - 订阅当前 active 看板的所有 (device, metric) 对
const subs = computed(() =>
  (store.active.value?.cards || []).map(c => ({ d: c.device_id, m: c.metric })))
const { lastFrame } = useTelemetryStream(subs)

// 把 lastFrame.values 分发成 {`${d}:${m}` -> item} dict, Card 取自己的
const tickByKey = computed(() => {
  const out = {}
  for (const v of (lastFrame.value?.values || [])) {
    out[`${v.d}:${v.m}`] = v
  }
  return out
})

// 拉某设备的 metric 选项 (缓存)
async function ensureMetricOptions(deviceId) {
  if (metricOptionsCache.value[deviceId]) return metricOptionsCache.value[deviceId]
  try {
    const r = await api.get(`/api/devices/${deviceId}/telemetry/metrics`)
    metricOptionsCache.value[deviceId] = r.metrics || []
    if (r.device_name && !deviceNames.value[deviceId]) {
      deviceNames.value[deviceId] = r.device_name
    }
    return metricOptionsCache.value[deviceId]
  } catch {
    metricOptionsCache.value[deviceId] = []
    return []
  }
}

async function ensureDeviceName(deviceId) {
  if (deviceNames.value[deviceId]) return
  try {
    const d = await api.get(`/api/devices/${deviceId}`)
    deviceNames.value[deviceId] = d.name || `#${deviceId}`
  } catch {
    deviceNames.value[deviceId] = `#${deviceId}`
  }
}

async function loadAuxForActive() {
  const cards = store.active.value?.cards || []
  const ids = [...new Set(cards.map(c => c.device_id))]
  await Promise.all(ids.flatMap(id => [ensureDeviceName(id), ensureMetricOptions(id)]))
}

function onSelectTab(id) {
  store.activeId.value = id
  loadAuxForActive()
}

async function onCreateTab(name) {
  await store.create(name)
  loadAuxForActive()
}

async function onRemoveTab(id) {
  await store.remove(id)
}

async function onRemoveCard(cid) {
  await store.removeCard(store.activeId.value, cid)
}

async function onExpandedChangeMetric(m) {
  if (!expandedCard.value) return
  await store.patchCard(store.activeId.value, expandedCard.value.id, { metric: m })
  // 同步 local ref 让放大视图立刻刷新
  expandedCard.value = { ...expandedCard.value, metric: m }
}

async function onAddSubmit(deviceIds) {
  if (!deviceIds.length) { addDrawerVisible.value = false; return }
  // 为每个 device 拉 metric 选项, 取第一个 param_code 作默认
  const cardsPayload = []
  for (const did of deviceIds) {
    const opts = await ensureMetricOptions(did)
    if (opts.length) {
      cardsPayload.push({ device_id: did, metric: opts[0].param_code })
    }
    await ensureDeviceName(did)
  }
  if (cardsPayload.length) {
    try {
      await store.addCards(store.activeId.value, cardsPayload)
    } catch (e) {
      alert('加入失败: ' + (e?.message || e))
    }
  }
  addDrawerVisible.value = false
}

onMounted(async () => {
  await store.load()
  await loadAuxForActive()
})
</script>

<style scoped>
.dc-dash-top { display: flex; flex-direction: column; }

/* 巡更范式头部 */
.dc-head { display:flex; align-items:center; gap:8px; padding:8px 0 12px; font-family:var(--font-cn); }
.page-title { font-size:15px; font-weight:600; color:var(--text); font-family:var(--font-cn); }
.spacer { flex:1; }
.ctrl { display:inline-flex; align-items:center; gap:6px; height:32px; padding:0 12px; border-radius:var(--radius-sm); border:1px solid var(--border); background:var(--white); color:var(--text); font-size:13px; font-family:var(--font-cn); cursor:pointer; }
.ctrl:hover { background:var(--surface); }
.ctrl.sm { height:28px; padding:0 10px; font-size:12px; }
.ctrl-primary { display:inline-flex; align-items:center; gap:6px; height:32px; padding:0 12px; border-radius:var(--radius-sm); background:var(--black); color:var(--bg); border:1px solid var(--black); font-weight:600; font-size:13px; font-family:var(--font-cn); cursor:pointer; }
.ctrl-primary:hover { opacity:.85; background:var(--black); }
.ctrl-primary:disabled { opacity:.4; cursor:not-allowed; }

.dc-dash {
  display: flex; flex-direction: column; gap: 12px;
  height: 100%; min-height: 0;
}
:deep(.pg-scroll) { padding: 12px 16px !important; }

.empty-state {
  flex: 1; display: flex; flex-direction: column;
  align-items: center; justify-content: center;
  color: var(--text-muted, #6b7280);
  text-align: center; gap: 8px; padding: 40px 20px;
}
.empty-ico { color: var(--text-muted, #d1d5db); }
.empty-state .hint { font-size: 12px; color: var(--text-muted, #9ca3af); }

.card-grid {
  flex: 1;
  display: grid;
  /* grid-template-columns 由 inline style 动态设 (N<=4 时 N 列, >4 固定 4 列) */
  gap: 12px;
  align-content: start;
  overflow-y: auto;
  min-height: 0;
}
</style>
