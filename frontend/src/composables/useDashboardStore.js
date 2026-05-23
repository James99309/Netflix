// useDashboardStore.js (Sprint S3-3, 2026-05-23)
// 设备中心 / 实时看板页 — 用户看板状态管理 (per-user 多 Tab 看板)
// 模块单例: 多组件共享同一份看板列表 + activeId
import { ref, computed } from 'vue'
import { api } from '../api'

const dashboards = ref([])     // [{ id, name, tab_order, cards: [...] }]
const activeId = ref(null)
const loaded = ref(false)

const active = computed(() =>
  dashboards.value.find(d => d.id === activeId.value) || null)

async function load() {
  const r = await api.get('/api/dashboards')
  dashboards.value = (r.items || []).sort((a, b) => (a.tab_order || 0) - (b.tab_order || 0))
  if (!activeId.value && dashboards.value.length) {
    activeId.value = dashboards.value[0].id
  } else if (activeId.value && !dashboards.value.find(d => d.id === activeId.value)) {
    activeId.value = dashboards.value[0]?.id || null
  }
  loaded.value = true
}

async function create(name) {
  const d = await api.post('/api/dashboards', { name })
  dashboards.value.push({ ...d, cards: d.cards || [] })
  activeId.value = d.id
  return d
}

async function rename(id, name) {
  await api.patch(`/api/dashboards/${id}`, { name })
  const d = dashboards.value.find(x => x.id === id)
  if (d) d.name = name
}

async function remove(id) {
  await api.delete(`/api/dashboards/${id}`)
  dashboards.value = dashboards.value.filter(d => d.id !== id)
  if (activeId.value === id) {
    activeId.value = dashboards.value[0]?.id || null
  }
}

async function addCards(did, cards) {
  // cards: [{device_id, metric, display_mode?}]
  const r = await api.post(`/api/dashboards/${did}/cards`, { cards })
  const d = dashboards.value.find(x => x.id === did)
  if (d) d.cards = r.cards || []
  return r
}

async function patchCard(did, cid, patch) {
  await api.patch(`/api/dashboards/${did}/cards/${cid}`, patch)
  const d = dashboards.value.find(x => x.id === did)
  const c = d?.cards.find(x => x.id === cid)
  if (c) Object.assign(c, patch)
}

async function removeCard(did, cid) {
  await api.delete(`/api/dashboards/${did}/cards/${cid}`)
  const d = dashboards.value.find(x => x.id === did)
  if (d) d.cards = d.cards.filter(c => c.id !== cid)
}

export function useDashboardStore() {
  return {
    // state (refs)
    dashboards, activeId, loaded,
    // computed
    active,
    // actions
    load, create, rename, remove,
    addCards, patchCard, removeCard,
  }
}
