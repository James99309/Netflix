<!--
  OrderDetail.vue — 快递式工单详情 (Phase F)
  顶部信息卡 + 参与人横条 + 主体两栏(左时间轴/右地图) + 操作区(管理员取消 + 模拟员工端).
  地图: LocationMapBase read-only, map:ready 回传 AMap 实例后把带经纬度的 event 用原生 Marker 打点;
        多数 mock event 无坐标 → 优雅提示「暂无带定位的事件节点」, 不报错。
-->
<template>
  <div class="od wo-page">
    <div class="wo-head">
      <h2 class="wo-page-title">工单详情</h2>
      <p class="wo-page-sub">快递式跟踪：时间轴 + 执行轨迹 + 设备回执。</p>
      <span class="wo-spacer"></span>
      <button class="ctrl" @click="goBack">返回列表</button>
    </div>

    <div v-if="notFound" class="od__missing wo-card">工单不存在或已被删除。</div>

    <template v-else-if="order">
      <!-- 信息卡 -->
      <section class="od__info wo-card">
        <div class="wo-card-b od__info-b">
          <div class="od__info-main">
            <div class="od__info-row">
              <span class="od__cat">{{ catName(order.category_id) }}</span>
              <span class="od__no wo-num">{{ order.order_no }}</span>
              <span :class="['wo-badge', 'st-' + order.status]">{{ STATUS_LABEL[order.status] }}</span>
            </div>
            <h3 class="od__title">{{ order.title }}</h3>
            <p v-if="order.content" class="od__content">{{ order.content }}</p>
          </div>
          <div class="od__info-meta">
            <div class="od__meta-item">
              <span class="od__meta-label">时效</span>
              <span :class="{ 'wo-overdue': overdue }">
                {{ fmtTime(order.deadline_at) || '无' }}
                <span v-if="overdue" class="wo-overdue-tag">逾期</span>
              </span>
            </div>
            <div class="od__meta-item">
              <span class="od__meta-label">创建时间</span>
              <span>{{ fmtTime(order.dispatched_at) }}</span>
            </div>
          </div>
        </div>
      </section>

      <!-- 参与人横条 -->
      <section class="od__recips wo-card">
        <div class="wo-card-b od__recips-b">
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
        </div>
      </section>

      <!-- 主体两栏 -->
      <section class="od__body">
        <div class="od__pane od__pane--timeline wo-card">
          <div class="wo-card-h">事件时间轴</div>
          <div class="od__pane-b">
            <OrderTimeline
              :events="events"
              :personnelMap="personnelMap"
              :activeEventId="activeEventId"
              @hover-event="activeEventId = $event"
            />
          </div>
        </div>
        <div class="od__pane od__pane--map wo-card">
          <div class="wo-card-h">执行轨迹</div>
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
          class="ctrl ctrl-danger"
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
import './wo-skin.css'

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
  const fill = active ? 'var(--accent)' : 'var(--text-2)'
  const ring = active ? 'var(--accent)' : 'var(--white)'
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
      path, strokeColor: '#d97757', strokeWeight: 3, strokeOpacity: 0.8, zIndex: 70,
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
.od { display: flex; flex-direction: column; gap: 16px; }

.od__missing { padding: 40px; text-align: center; color: var(--text-3); }

.od__info-b { display: flex; gap: 24px; justify-content: space-between; }
.od__info-main { min-width: 0; flex: 1; }
.od__info-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.od__cat { font-size: 12px; background: var(--accent-bg); color: var(--accent); border-radius: var(--ctrl-radius, 6px); padding: 2px 8px; }
.od__no { font-size: 12px; color: var(--text-3); }
.od__title { margin: 10px 0 6px; font-size: 17px; color: var(--text); }
.od__content { margin: 0; font-size: 13px; color: var(--text-2); line-height: 1.6; }
.od__info-meta { display: flex; flex-direction: column; gap: 12px; flex: 0 0 auto; }
.od__meta-item { display: flex; flex-direction: column; gap: 3px; }
.od__meta-label { font-size: 11px; color: var(--text-3); }

.od__recips-b { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
.od__recips-label { font-size: 12px; color: var(--text-3); flex: 0 0 auto; }
.od__recips-list { display: flex; gap: 10px; flex-wrap: wrap; }
.od__recips-empty { font-size: 13px; color: var(--text-3); }
.od__recip { display: flex; align-items: center; gap: 8px; background: var(--surface); border: 1px solid var(--border-light); border-radius: 20px; padding: 5px 12px; }
.od__recip-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--success); }
.od__recip-name { font-size: 13px; color: var(--text); }
.od__recip-ack { font-size: 11px; color: var(--text-3); border: 1px solid var(--border-light); border-radius: 4px; padding: 0 5px; }
.od__recip-ack.on { color: var(--success); border-color: var(--success); }

.od__body { display: grid; grid-template-columns: minmax(320px, 420px) 1fr; gap: 16px; align-items: stretch; min-height: 440px; }
.od__pane { display: flex; flex-direction: column; min-height: 0; }
.od__pane-b { padding: 14px 16px; overflow-y: auto; flex: 1; min-height: 0; }
.od__pane--map .od__map { margin: 14px; }
.od__map { position: relative; flex: 1; border-radius: var(--radius-sm, 10px); overflow: hidden; min-height: 380px; }
.od__map-empty { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; color: var(--text-3); font-size: 14px; }
.od__map-note { position: absolute; left: 12px; bottom: 12px; z-index: 9; font-size: 11px; color: var(--text-3); background: var(--surface); border: 1px solid var(--border-light); border-radius: var(--radius-sm, 8px); padding: 5px 10px; pointer-events: none; }

.od__ops { display: flex; align-items: center; gap: 12px; }
.od__op-err { font-size: 12px; color: var(--danger); }
</style>

<!-- 非 scoped: AMap.Marker.content 里的 HTML 不受 scoped 影响 (memory: LocationMapBase 同款做法) -->
<style>
.od-mk { width: 14px; height: 14px; border-radius: 50%; border: 2px solid var(--white); box-shadow: 0 2px 8px rgba(0,0,0,0.18); transition: transform .12s ease; }
</style>
