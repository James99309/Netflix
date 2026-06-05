<!--
  DispatchWorkbench.vue — 即时派单工作台 (Phase D). 三栏布局:
    左: PersonnelMultiSelectPanel (多选人员, v-model=selectedIds)
    中: LocationMapBase (read-only) + 在线人员 AMap.Marker, 点击/hover 与左栏双向联动
    右: 任务设定表单 (类别/预设内容/标题/内容/截止时间/已选 chips/派发)

  地图 marker 方案: 原生 AMap.Marker (自动处理 3D 投影/缩放重定位, 比复刻 RTP 的 DOM overlay
  简单可靠). 人员室外坐标 = 其绑定对讲机的 device.pos:[lng,lat]; 无室外坐标者不在图上但左栏可选.
-->
<template>
  <div class="dw">
    <header class="dw__head">
      <div>
        <h2>即时派单</h2>
        <p class="dw__sub">左侧勾选 / 地图点选参与人，右侧填写任务并派发。</p>
      </div>
      <button class="dw__btn" @click="goBack">返回列表</button>
    </header>

    <div class="dw__grid">
      <!-- 左: 多选人员 -->
      <aside class="dw__col dw__col--left">
        <PersonnelMultiSelectPanel
          v-model="selectedIds"
          :personnel="personnel"
          :devices="devices"
          :departments="departments"
          :positions="positions"
          @hover-row="hoverId = $event"
        />
      </aside>

      <!-- 中: 地图 -->
      <section class="dw__col dw__col--map">
        <LocationMapBase
          v-if="projectId"
          :project-id="projectId"
          read-only
          suppress-alarm
          @map:ready="onMapReady"
        />
        <div v-else class="dw__map-empty">未选择项目</div>
        <div class="dw__map-note">仅显示有室外定位的在线人员，其余可在左侧列表选择。</div>
      </section>

      <!-- 右: 任务设定 -->
      <aside class="dw__col dw__col--form">
        <div class="dw__form-card">
          <div class="dw__form-title">任务设定</div>

          <label class="dw__field">
            <span class="dw__label">任务类别 *</span>
            <select class="dw__input" v-model="categoryId">
              <option :value="null">请选择类别</option>
              <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
            </select>
          </label>

          <label class="dw__field">
            <span class="dw__label">预设内容</span>
            <select class="dw__input" v-model="templateId" :disabled="!filteredTemplates.length">
              <option :value="null">{{ filteredTemplates.length ? '选择模板回填' : '该类别暂无模板' }}</option>
              <option v-for="t in filteredTemplates" :key="t.id" :value="t.id">{{ t.title }}</option>
            </select>
          </label>

          <label class="dw__field">
            <span class="dw__label">标题 *</span>
            <input class="dw__input" v-model="title" placeholder="如：一号楼大厅巡查" />
          </label>

          <label class="dw__field">
            <span class="dw__label">内容</span>
            <textarea class="dw__input dw__textarea" v-model="content" rows="3" placeholder="任务说明…"></textarea>
          </label>

          <label class="dw__field">
            <span class="dw__label">截止时间</span>
            <input class="dw__input" type="datetime-local" v-model="deadlineLocal" />
          </label>

          <div class="dw__field">
            <span class="dw__label">已选参与人 ({{ selectedIds.size }})</span>
            <div class="dw__chips">
              <span v-if="!selectedChips.length" class="dw__chips-empty">尚未选择参与人</span>
              <span v-for="c in selectedChips" :key="c.id" class="dw__chip">
                {{ c.name }}
                <button class="dw__chip-x" @click="removeChip(c.id)">×</button>
              </span>
            </div>
          </div>

          <button class="dw__dispatch" :disabled="!canDispatch || dispatching" @click="dispatch">
            {{ dispatching ? '派发中…' : `派发（${selectedIds.size} 人）` }}
          </button>
        </div>
      </aside>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../../api'
import { useProjectStore } from '../../stores/project'
import LocationMapBase from '../location-map/components/LocationMapBase.vue'
import PersonnelMultiSelectPanel from './components/PersonnelMultiSelectPanel.vue'
import { listCategories, listTemplates, createOrder, markDelivered, markRead } from './mock/workOrdersMock'
import { seedDictionaryOnce } from './mock/seed'

const router = useRouter()
const projectStore = useProjectStore()
const projectId = computed(() => projectStore.currentProjectId)

// ===== data =====
const personnel = ref([])
const devices = ref([])
const departments = ref([])
const positions = ref({})        // personnel_id -> { lng, lat } (派生自绑定设备 pos), 供面板透传
const categories = ref([])
const templates = ref([])

// ===== form state =====
const selectedIds = ref(new Set())
const hoverId = ref(null)
const categoryId = ref(null)
const templateId = ref(null)
const title = ref('')
const content = ref('')
const deadlineLocal = ref('')
const dispatching = ref(false)

// ===== map state =====
let mapInst = null
const personMarkers = new globalThis.Map()   // personnel_id -> AMap.Marker

// ===== derived =====
const filteredTemplates = computed(() =>
  templates.value.filter(t => !categoryId.value || t.category_id === categoryId.value)
)
const personById = computed(() => {
  const m = {}
  for (const p of personnel.value) m[p.id] = p
  return m
})
const selectedChips = computed(() =>
  [...selectedIds.value].map(id => ({ id, name: personById.value[id]?.name || ('#' + id) }))
)
const canDispatch = computed(() => !!title.value.trim() && !!categoryId.value && selectedIds.value.size > 0)

// 模板选中 → 回填标题/内容
watch(templateId, (id) => {
  if (id == null) return
  const t = templates.value.find(x => x.id === id)
  if (t) { title.value = t.title || ''; content.value = t.content || '' }
})
// 切类别 → 清模板选择 (避免跨类别模板残留)
watch(categoryId, () => { templateId.value = null })

// 选中集合 / hover 变化 → 刷新 marker 高亮
watch(selectedIds, () => refreshMarkerStyles())
watch(hoverId, () => refreshMarkerStyles())

// ===== map markers =====
// 人员室外坐标: 其绑定对讲机 (active_bindings[0].device_id) 对应 device 的 pos:[lng,lat]
function deviceById(id) {
  return devices.value.find(d => (d.id ?? d.device_id) === id) || null
}
function personOutdoorPos(p) {
  const devId = p?.active_bindings?.[0]?.device_id ?? p?.bound_device_id ?? null
  if (devId == null) return null
  const dev = deviceById(devId)
  const pos = dev?.pos
  if (Array.isArray(pos) && pos[0] != null && pos[1] != null) return pos
  return null
}

function markerContent(p, selected, hovered) {
  const ring = selected ? '#06b6d4' : (hovered ? '#67e8f9' : 'rgba(255,255,255,0.85)')
  const fill = selected ? '#06b6d4' : '#0ea5b7'
  const scale = (selected || hovered) ? 1.18 : 1
  const name = (p.name || '').replace(/</g, '&lt;')
  return `
    <div class="dw-mk" style="transform:scale(${scale});">
      <div class="dw-mk__dot" style="background:${fill};border-color:${ring};"></div>
      <div class="dw-mk__label">${name}</div>
    </div>`
}

function buildMarkers() {
  if (!mapInst || !window.AMap) return
  clearMarkers()
  for (const p of personnel.value) {
    if (!p.online) continue                 // 仅在线
    const pos = personOutdoorPos(p)
    if (!pos) continue                       // 无室外坐标者不上图
    const mk = new window.AMap.Marker({
      position: [pos[0], pos[1]],
      content: markerContent(p, selectedIds.value.has(p.id), hoverId.value === p.id),
      offset: new window.AMap.Pixel(-9, -9),
      zIndex: 80,
    })
    mk.on('click', () => toggleSelect(p.id))
    mapInst.add(mk)
    personMarkers.set(p.id, mk)
  }
}

function refreshMarkerStyles() {
  if (!mapInst) return
  for (const [pid, mk] of personMarkers.entries()) {
    const p = personById.value[pid]
    if (!p) continue
    try {
      mk.setContent(markerContent(p, selectedIds.value.has(pid), hoverId.value === pid))
    } catch (_) {}
  }
}

function clearMarkers() {
  for (const mk of personMarkers.values()) {
    try { mapInst && mapInst.remove(mk) } catch (_) {}
  }
  personMarkers.clear()
}

function toggleSelect(id) {
  const s = new Set(selectedIds.value)
  s.has(id) ? s.delete(id) : s.add(id)
  selectedIds.value = s
}

function onMapReady(inst) {
  mapInst = inst       // LocationMapBase 的 map:ready 直接回传 AMap 实例
  buildMarkers()
}

function removeChip(id) {
  const s = new Set(selectedIds.value)
  s.delete(id)
  selectedIds.value = s
}

// ===== dispatch =====
function localToISO(v) {
  if (!v) return null
  const d = new Date(v)
  return isNaN(d.getTime()) ? null : d.toISOString()
}

async function dispatch() {
  if (!canDispatch.value || dispatching.value) return
  dispatching.value = true
  try {
    const recipients = [...selectedIds.value].map(pid => {
      const p = personById.value[pid]
      return {
        personnel_id: pid,
        delivered_device_id: (p?.active_bindings?.[0]?.device_id) ?? p?.bound_device_id ?? null,
      }
    })
    const order = createOrder({
      projectId: projectId.value,
      categoryId: categoryId.value,
      title: title.value.trim(),
      content: content.value,
      deadlineAt: localToISO(deadlineLocal.value),
      createdBy: 0,
      recipients,
    })
    // 模拟设备链路回执: 800ms 后各 recipient 已送达, 1600ms 后首位已阅读
    setTimeout(() => {
      recipients.forEach(r => markDelivered(order.id, r.personnel_id))
    }, 800)
    setTimeout(() => {
      if (recipients[0]) markRead(order.id, recipients[0].personnel_id)
    }, 1600)
    router.push('/work-orders/' + order.id)
  } finally {
    dispatching.value = false
  }
}

function goBack() { router.push('/work-orders') }

// ===== load =====
async function loadData() {
  const pid = projectId.value
  const q = pid ? ('?project_id=' + pid) : ''
  const [pRes, dRes, depRes] = await Promise.all([
    api.get('/api/personnel' + q).catch(() => []),
    api.get('/api/devices' + q).catch(() => []),
    api.get('/api/org/departments' + (pid ? ('?project_id=' + pid) : '')).catch(() => []),
  ])
  personnel.value = Array.isArray(pRes) ? pRes : (pRes.items || [])
  devices.value = Array.isArray(dRes) ? dRes : (dRes.items || [])
  departments.value = Array.isArray(depRes) ? depRes : (depRes.items || [])

  // positions: personnel_id -> { lng, lat } (从绑定设备 pos 派生; 无则跳过)
  const posMap = {}
  for (const p of personnel.value) {
    const pos = personOutdoorPos(p)
    if (pos) posMap[p.id] = { lng: pos[0], lat: pos[1] }
  }
  positions.value = posMap

  if (mapInst) buildMarkers()
}

onMounted(async () => {
  seedDictionaryOnce()
  categories.value = listCategories()
  templates.value = listTemplates()
  await loadData()
})

onBeforeUnmount(() => { clearMarkers() })
</script>

<style scoped>
.dw { padding: 20px 24px; color: var(--text-primary, #e2e8f0); height: 100%; display: flex; flex-direction: column; box-sizing: border-box; }
.dw__head { display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 14px; flex: 0 0 auto; }
.dw__head h2 { margin: 0 0 4px; font-size: 20px; }
.dw__sub { margin: 0; color: var(--text-secondary, #94a3b8); font-size: 13px; }
.dw__btn { background: var(--input-bg, #0f172a); border: 1px solid var(--border-color, #334155); color: var(--text-primary, #e2e8f0); border-radius: 6px; padding: 7px 14px; font-size: 13px; cursor: pointer; }
.dw__btn:hover { border-color: #06b6d4; }

.dw__grid { flex: 1; display: grid; grid-template-columns: 320px 1fr 340px; gap: 14px; min-height: 0; }
.dw__col { min-height: 0; min-width: 0; }
.dw__col--left { overflow: hidden; }
.dw__col--map { position: relative; background: var(--card-bg, #1e293b); border: 1px solid var(--border-color, #334155); border-radius: 12px; overflow: hidden; }
.dw__map-empty { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; color: var(--text-secondary, #94a3b8); font-size: 14px; }
.dw__map-note { position: absolute; left: 12px; bottom: 12px; z-index: 9; font-size: 11px; color: #cbd5e1; background: rgba(15, 20, 36, 0.78); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 5px 10px; pointer-events: none; }

.dw__col--form { overflow: hidden; }
.dw__form-card { background: var(--card-bg, #1e293b); border: 1px solid var(--border-color, #334155); border-radius: 12px; padding: 16px; height: 100%; overflow-y: auto; box-sizing: border-box; display: flex; flex-direction: column; gap: 12px; }
.dw__form-title { font-size: 15px; font-weight: 600; }
.dw__field { display: flex; flex-direction: column; gap: 5px; }
.dw__label { font-size: 12px; color: var(--text-secondary, #94a3b8); }
.dw__input { background: var(--input-bg, #0f172a); border: 1px solid var(--border-color, #334155); color: var(--text-primary, #e2e8f0); border-radius: 6px; padding: 8px 10px; font-size: 13px; width: 100%; box-sizing: border-box; }
.dw__input:focus { outline: none; border-color: #06b6d4; }
.dw__input:disabled { opacity: 0.55; }
.dw__textarea { resize: vertical; min-height: 60px; font-family: inherit; }

.dw__chips { display: flex; flex-wrap: wrap; gap: 6px; min-height: 28px; align-content: flex-start; }
.dw__chips-empty { font-size: 12px; color: var(--text-secondary, #94a3b8); }
.dw__chip { display: inline-flex; align-items: center; gap: 4px; background: rgba(6,182,212,0.14); border: 1px solid rgba(6,182,212,0.4); color: #67e8f9; border-radius: 14px; padding: 3px 6px 3px 10px; font-size: 12px; }
.dw__chip-x { background: transparent; border: none; color: #67e8f9; cursor: pointer; font-size: 14px; line-height: 1; padding: 0 2px; }
.dw__chip-x:hover { color: #fff; }

.dw__dispatch { margin-top: auto; background: #06b6d4; border: 1px solid #06b6d4; color: #0f172a; font-weight: 600; border-radius: 8px; padding: 11px; font-size: 14px; cursor: pointer; transition: all .15s; }
.dw__dispatch:hover:not(:disabled) { background: #0891b2; }
.dw__dispatch:disabled { opacity: 0.45; cursor: not-allowed; }
</style>

<!-- 非 scoped: AMap.Marker.content 里的 HTML 不受 scoped 影响, 必须放外层 (memory: LocationMapBase 同款做法) -->
<style>
.dw-mk { display: flex; flex-direction: column; align-items: center; transition: transform .12s ease; pointer-events: auto; cursor: pointer; }
.dw-mk__dot { width: 14px; height: 14px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.85); box-shadow: 0 2px 8px rgba(0,0,0,0.4); }
.dw-mk__label { margin-top: 3px; font-size: 11px; color: #e5e7eb; background: rgba(15, 20, 36, 0.85); border-radius: 8px; padding: 1px 6px; white-space: nowrap; }
</style>
