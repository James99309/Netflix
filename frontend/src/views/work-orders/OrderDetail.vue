<!--
  OrderDetail.vue — 快递式工单详情 (Phase F)
  顶部信息卡 + 参与人横条 + 主体两栏(左时间轴/右地图) + 操作区(管理员取消 + 模拟员工端).
  地图: LocationMapBase read-only, map:ready 回传 AMap 实例后把带经纬度的 event 用原生 Marker 打点;
        多数 mock event 无坐标 → 优雅提示「暂无带定位的事件节点」, 不报错。
-->
<template>
  <div class="od">
    <header class="od__head">
      <div>
        <h2>工单详情</h2>
        <p class="od__sub">快递式跟踪：时间轴 + 执行轨迹 + 设备回执。</p>
      </div>
      <button class="od__btn" @click="goBack">返回列表</button>
    </header>

    <div v-if="notFound" class="od__missing">工单不存在或已被删除。</div>

    <template v-else-if="order">
      <!-- 信息卡 -->
      <section class="od__info">
        <div class="od__info-main">
          <div class="od__info-row">
            <span class="od__cat">{{ catName(order.category_id) }}</span>
            <span class="od__no">{{ order.order_no }}</span>
            <span class="od__badge" :style="{ background: STATUS_COLOR[order.status] + '22', color: STATUS_COLOR[order.status] }">
              {{ STATUS_LABEL[order.status] }}
            </span>
          </div>
          <h3 class="od__title">{{ order.title }}</h3>
          <p v-if="order.content" class="od__content">{{ order.content }}</p>
        </div>
        <div class="od__info-meta">
          <div class="od__meta-item">
            <span class="od__meta-label">时效</span>
            <span :class="{ 'od__overdue': overdue }">
              {{ fmtTime(order.deadline_at) || '无' }}
              <span v-if="overdue" class="od__overdue-tag">逾期</span>
            </span>
          </div>
          <div class="od__meta-item">
            <span class="od__meta-label">创建时间</span>
            <span>{{ fmtTime(order.dispatched_at) }}</span>
          </div>
        </div>
      </section>

      <!-- 参与人横条 -->
      <section class="od__recips">
        <span class="od__recips-label">参与人 ({{ recipients.length }})</span>
        <div class="od__recips-list">
          <div v-for="r in recipients" :key="r.personnel_id" class="od__recip">
            <span class="od__recip-dot"></span>
            <span class="od__recip-name">{{ nameOf(r.personnel_id) }}</span>
            <span :class="['od__recip-ack', { on: !!r.delivered_at }]" title="送达">已送达{{ r.delivered_at ? '✓' : '' }}</span>
            <span :class="['od__recip-ack', { on: !!r.read_at }]" title="已阅">已阅{{ r.read_at ? '✓' : '' }}</span>
          </div>
          <span v-if="!recipients.length" class="od__recips-empty">无参与人</span>
        </div>
      </section>

      <!-- 主体两栏 -->
      <section class="od__body">
        <div class="od__pane od__pane--timeline">
          <div class="od__pane-title">事件时间轴</div>
          <OrderTimeline
            :events="events"
            :personnelMap="personnelMap"
            :activeEventId="activeEventId"
            @hover-event="activeEventId = $event"
          />
        </div>
        <div class="od__pane od__pane--map">
          <div class="od__pane-title">执行轨迹</div>
          <div class="od__map">
            <LocationMapBase
              v-if="projectId"
              :project-id="projectId"
              read-only
              suppress-alarm
              @map:ready="onMapReady"
            />
            <div v-else class="od__map-empty">未选择项目</div>
            <div v-if="!geoEventCount" class="od__map-note">暂无带定位的事件节点</div>
          </div>
        </div>
      </section>

      <!-- 操作区 -->
      <section class="od__ops">
        <button
          class="od__btn od__btn--danger"
          :disabled="!canCancel"
          @click="cancelOrder"
        >取消工单</button>
        <span v-if="opErr" class="od__op-err">{{ opErr }}</span>
      </section>

      <SimulateDevicePanel
        :order="order"
        :recipients="recipients"
        :personnelMap="personnelMap"
        @acted="reload"
      />
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../../api'
import { useProjectStore } from '../../stores/project'
import LocationMapBase from '../location-map/components/LocationMapBase.vue'
import OrderTimeline from './components/OrderTimeline.vue'
import SimulateDevicePanel from './components/SimulateDevicePanel.vue'
import { STATUS_LABEL, STATUS_COLOR, isOverdue } from './constants'
import { getOrder, applyAction, listCategories } from './mock/workOrdersMock'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const projectId = computed(() => projectStore.currentProjectId)

const orderId = Number(route.params.id)

const order = ref(null)
const recipients = ref([])
const events = ref([])
const categories = ref([])
const personnelMap = ref({})
const notFound = ref(false)
const activeEventId = ref(null)
const opErr = ref('')

// ===== map state =====
let mapInst = null
const markers = new globalThis.Map()   // eventId -> AMap.Marker
let trackLine = null

const geoEvents = computed(() =>
  events.value.filter(e => e.loc_lng != null && e.loc_lat != null)
)
const geoEventCount = computed(() => geoEvents.value.length)
const overdue = computed(() => isOverdue(order.value))
const canCancel = computed(() =>
  !!order.value && order.value.status !== 'completed' && order.value.status !== 'cancelled'
)

function catName(id) { const c = categories.value.find(x => x.id === id); return c ? c.name : '—' }
function nameOf(id) { return personnelMap.value[id]?.name || ('#' + id) }
function fmtTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  const p = n => String(n).padStart(2, '0')
  return `${p(d.getMonth() + 1)}/${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}

function reload() {
  const data = getOrder(orderId)
  if (!data) { notFound.value = true; order.value = null; return }
  notFound.value = false
  order.value = data.order
  recipients.value = data.recipients
  events.value = data.events
  if (mapInst) buildMarkers()
}

// ===== map markers / track =====
function markerContent(active) {
  const fill = active ? '#06b6d4' : '#0ea5b7'
  const ring = active ? '#67e8f9' : 'rgba(255,255,255,0.85)'
  const scale = active ? 1.25 : 1
  return `<div class="od-mk" style="transform:scale(${scale});background:${fill};border-color:${ring};"></div>`
}

function clearMarkers() {
  for (const mk of markers.values()) {
    try { mapInst && mapInst.remove(mk) } catch (_) {}
  }
  markers.clear()
  if (trackLine) { try { mapInst && mapInst.remove(trackLine) } catch (_) {} trackLine = null }
}

function buildMarkers() {
  if (!mapInst || !window.AMap) return
  clearMarkers()
  const geo = geoEvents.value
  if (!geo.length) return
  const path = []
  for (const e of geo) {
    const pos = [Number(e.loc_lng), Number(e.loc_lat)]
    path.push(pos)
    const mk = new window.AMap.Marker({
      position: pos,
      content: markerContent(activeEventId.value === e.id),
      offset: new window.AMap.Pixel(-7, -7),
      zIndex: 80,
    })
    mk.on('mouseover', () => { activeEventId.value = e.id })
    mk.on('mouseout', () => { activeEventId.value = null })
    mapInst.add(mk)
    markers.set(e.id, mk)
  }
  if (path.length > 1) {
    trackLine = new window.AMap.Polyline({
      path, strokeColor: '#06b6d4', strokeWeight: 3, strokeOpacity: 0.8, zIndex: 70,
    })
    mapInst.add(trackLine)
  }
  try { mapInst.setFitView(Array.from(markers.values())) } catch (_) {}
}

function refreshMarkerStyles() {
  for (const [eid, mk] of markers.entries()) {
    try { mk.setContent(markerContent(activeEventId.value === eid)) } catch (_) {}
  }
}

watch(activeEventId, () => refreshMarkerStyles())

function onMapReady(inst) {
  mapInst = inst
  buildMarkers()
}

// ===== ops =====
function cancelOrder() {
  opErr.value = ''
  if (!canCancel.value) return
  try {
    applyAction(orderId, 'cancel', { actorType: 'admin', actorId: 0 })
    reload()
  } catch (e) {
    opErr.value = (e && e.message) || '取消失败'
  }
}

function goBack() { router.push('/work-orders') }

async function loadPersonnel() {
  try {
    const pid = projectId.value
    const res = await api.get('/api/personnel' + (pid ? ('?project_id=' + pid) : ''))
    const list = Array.isArray(res) ? res : (res.items || [])
    const map = {}
    list.forEach(p => { map[p.id] = p })
    personnelMap.value = map
  } catch (_) { personnelMap.value = {} }
}

onMounted(async () => {
  await loadPersonnel()
  categories.value = listCategories()
  reload()
})

onBeforeUnmount(() => { clearMarkers() })
</script>

<style scoped>
.od { padding: 22px 26px; color: var(--text-primary, #e2e8f0); display: flex; flex-direction: column; gap: 16px; }
.od__head { display: flex; align-items: flex-start; justify-content: space-between; }
.od__head h2 { margin: 0 0 4px; font-size: 20px; }
.od__sub { margin: 0; color: var(--text-secondary, #94a3b8); font-size: 13px; }
.od__btn { background: var(--input-bg, #0f172a); border: 1px solid var(--border-color, #334155); color: var(--text-primary, #e2e8f0); border-radius: 6px; padding: 7px 14px; font-size: 13px; cursor: pointer; transition: all .15s; }
.od__btn:hover { border-color: #06b6d4; }
.od__btn--danger { border-color: rgba(239,68,68,0.5); color: #fca5a5; }
.od__btn--danger:hover:not(:disabled) { border-color: #ef4444; background: rgba(239,68,68,0.12); }
.od__btn:disabled { opacity: 0.4; cursor: not-allowed; }

.od__missing { background: var(--card-bg, #1e293b); border: 1px solid var(--border-color, #334155); border-radius: 12px; padding: 40px; text-align: center; color: var(--text-secondary, #94a3b8); }

.od__info { background: var(--card-bg, #1e293b); border: 1px solid var(--border-color, #334155); border-radius: 12px; padding: 18px 20px; display: flex; gap: 24px; justify-content: space-between; }
.od__info-main { min-width: 0; flex: 1; }
.od__info-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.od__cat { font-size: 12px; background: rgba(6,182,212,0.14); color: #67e8f9; border-radius: 6px; padding: 2px 8px; }
.od__no { font-size: 12px; font-family: ui-monospace, monospace; color: var(--text-secondary, #94a3b8); }
.od__badge { padding: 3px 10px; border-radius: 12px; font-size: 12px; font-weight: 600; }
.od__title { margin: 10px 0 6px; font-size: 17px; }
.od__content { margin: 0; font-size: 13px; color: #cbd5e1; line-height: 1.6; }
.od__info-meta { display: flex; flex-direction: column; gap: 12px; flex: 0 0 auto; }
.od__meta-item { display: flex; flex-direction: column; gap: 3px; }
.od__meta-label { font-size: 11px; color: var(--text-secondary, #94a3b8); }
.od__overdue { color: #ef4444; }
.od__overdue-tag { margin-left: 6px; font-size: 11px; border: 1px solid #ef4444; border-radius: 4px; padding: 0 4px; }

.od__recips { background: var(--card-bg, #1e293b); border: 1px solid var(--border-color, #334155); border-radius: 12px; padding: 12px 18px; display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
.od__recips-label { font-size: 12px; color: var(--text-secondary, #94a3b8); flex: 0 0 auto; }
.od__recips-list { display: flex; gap: 10px; flex-wrap: wrap; }
.od__recips-empty { font-size: 13px; color: var(--text-secondary, #94a3b8); }
.od__recip { display: flex; align-items: center; gap: 8px; background: var(--input-bg, #0f172a); border: 1px solid var(--border-color, #334155); border-radius: 20px; padding: 5px 12px; }
.od__recip-dot { width: 8px; height: 8px; border-radius: 50%; background: #22c55e; }
.od__recip-name { font-size: 13px; }
.od__recip-ack { font-size: 11px; color: var(--text-secondary, #94a3b8); border: 1px solid var(--border-color, #334155); border-radius: 4px; padding: 0 5px; }
.od__recip-ack.on { color: #22c55e; border-color: rgba(34,197,94,0.5); }

.od__body { display: grid; grid-template-columns: minmax(320px, 420px) 1fr; gap: 16px; align-items: stretch; min-height: 440px; }
.od__pane { background: var(--card-bg, #1e293b); border: 1px solid var(--border-color, #334155); border-radius: 12px; padding: 14px 16px; display: flex; flex-direction: column; min-height: 0; }
.od__pane-title { font-size: 14px; font-weight: 600; margin-bottom: 10px; flex: 0 0 auto; }
.od__pane--timeline { overflow-y: auto; }
.od__pane--map { padding: 14px 14px 14px; }
.od__map { position: relative; flex: 1; border-radius: 10px; overflow: hidden; min-height: 380px; }
.od__map-empty { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; color: var(--text-secondary, #94a3b8); font-size: 14px; }
.od__map-note { position: absolute; left: 12px; bottom: 12px; z-index: 9; font-size: 11px; color: #cbd5e1; background: rgba(15,20,36,0.78); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 5px 10px; pointer-events: none; }

.od__ops { display: flex; align-items: center; gap: 12px; }
.od__op-err { font-size: 12px; color: #ef4444; }
</style>

<!-- 非 scoped: AMap.Marker.content 里的 HTML 不受 scoped 影响 (memory: LocationMapBase 同款做法) -->
<style>
.od-mk { width: 14px; height: 14px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.85); box-shadow: 0 2px 8px rgba(0,0,0,0.4); transition: transform .12s ease; }
</style>
