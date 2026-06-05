// frontend/src/views/work-orders/mock/workOrdersMock.js
// 前端优先 mock 服务层（spec §2）：orders / recipients / events / categories / templates
// 结构严格对齐未来后端表；localStorage 持久化。
import { ACTION_TO_STATUS, ALLOWED_ACTIONS } from '../constants'

const LS_KEY = 'netflex_wo_mock_v2'   // v2: 扩充示例数据(5类别/5状态/近7日分布), 弃用 v1 旧种子
let _id = 1
const nextId = () => _id++

const db = load() || {
  orders: [], recipients: [], events: [], categories: [], templates: [], _seq: 1,
}
_id = db._seq || 1

function load() {
  try { return JSON.parse(localStorage.getItem(LS_KEY) || 'null') } catch { return null }
}
function persist() {
  db._seq = _id
  localStorage.setItem(LS_KEY, JSON.stringify(db))
}
function nowISO() { return new Date().toISOString() }

// ---- 字典：类别 ----
export function listCategories() { return db.categories.slice() }
export function upsertCategory(c) {
  if (c.id) { Object.assign(db.categories.find(x => x.id === c.id) || {}, c) }
  else { c.id = nextId(); db.categories.push(c) }
  persist(); return c
}
export function removeCategory(id) {
  db.categories = db.categories.filter(c => c.id !== id); persist()
}

// ---- 字典：内容模板 ----
export function listTemplates() { return db.templates.slice() }
export function upsertTemplate(t) {
  if (t.id) { Object.assign(db.templates.find(x => x.id === t.id) || {}, t) }
  else { t.id = nextId(); db.templates.push(t) }
  persist(); return t
}
export function removeTemplate(id) {
  db.templates = db.templates.filter(t => t.id !== id); persist()
}

// ---- 事件 ----
function addEvent(orderId, { actorType, actorId, action, loc = {}, note = '' }) {
  const ev = {
    id: nextId(), order_id: orderId, ts: nowISO(),
    actor_type: actorType, actor_id: actorId, action,
    loc_lng: loc.lng ?? null, loc_lat: loc.lat ?? null,
    loc_area_id: loc.area_id ?? null, loc_floor_id: loc.floor_id ?? null,
    note,
  }
  db.events.push(ev); return ev
}
export function listEvents(orderId) {
  return db.events.filter(e => e.order_id === orderId)
    .sort((a, b) => new Date(a.ts) - new Date(b.ts))
}

// ---- 工单 ----
// recipients 入参: [{ personnel_id, delivered_device_id }]
export function createOrder({ projectId, categoryId, title, content, deadlineAt, createdBy, recipients }) {
  const order = {
    id: nextId(), order_no: 'WO' + Date.now().toString().slice(-8),
    project_id: projectId, category_id: categoryId, title, content,
    deadline_at: deadlineAt || null, status: 'dispatched',
    created_by: createdBy, dispatched_at: nowISO(),
    started_at: null, finished_at: null, cancelled_at: null, cancelled_by_type: null,
    created_at: nowISO(), updated_at: nowISO(),
  }
  db.orders.push(order)
  ;(recipients || []).forEach(r => db.recipients.push({
    id: nextId(), order_id: order.id, personnel_id: r.personnel_id,
    delivered_device_id: r.delivered_device_id ?? null,
    delivered_at: null, read_at: null,
  }))
  addEvent(order.id, { actorType: 'admin', actorId: createdBy, action: 'dispatched' })
  persist(); return order
}
export function listOrders({ status, categoryId, keyword } = {}) {
  let rows = db.orders.slice()
  if (status) rows = rows.filter(o => o.status === status)
  if (categoryId) rows = rows.filter(o => o.category_id === categoryId)
  if (keyword) {
    const k = String(keyword).toLowerCase()
    rows = rows.filter(o =>
      (o.title || '').toLowerCase().includes(k) ||
      (o.order_no || '').toLowerCase().includes(k))
  }
  return rows.sort((a, b) => new Date(b.dispatched_at) - new Date(a.dispatched_at))
}
export function listRecipients(orderId) {
  return db.recipients.filter(r => r.order_id === orderId)
}
export function getOrder(id) {
  const order = db.orders.find(o => o.id === id)
  if (!order) return null
  return {
    order,
    recipients: db.recipients.filter(r => r.order_id === id),
    events: listEvents(id),
  }
}

// ---- 回执（设备链路 ACK，mock）----
export function markDelivered(orderId, personnelId) {
  const r = db.recipients.find(x => x.order_id === orderId && x.personnel_id === personnelId)
  if (r && !r.delivered_at) {
    r.delivered_at = nowISO()
    addEvent(orderId, { actorType: 'personnel', actorId: personnelId, action: 'delivered' })
    persist()
  }
}
export function markRead(orderId, personnelId) {
  const r = db.recipients.find(x => x.order_id === orderId && x.personnel_id === personnelId)
  if (r && !r.read_at) {
    r.read_at = nowISO()
    addEvent(orderId, { actorType: 'personnel', actorId: personnelId, action: 'read' })
    persist()
  }
}

// ---- 状态流转（任一参与人或管理员）----
// actorType: 'admin' | 'personnel'; loc: 动作发生位置快照
export function applyAction(orderId, action, { actorType, actorId, loc = {}, note = '' }) {
  const order = db.orders.find(o => o.id === orderId)
  if (!order) throw new Error('order not found')
  if (!(ALLOWED_ACTIONS[order.status] || []).includes(action)) {
    throw new Error(`非法流转: ${order.status} -X-> ${action}`)
  }
  const next = ACTION_TO_STATUS[action]
  if (next) order.status = next
  if (action === 'start' && !order.started_at) order.started_at = nowISO()
  if (action === 'complete') order.finished_at = nowISO()
  if (action === 'cancel') { order.cancelled_at = nowISO(); order.cancelled_by_type = actorType }
  order.updated_at = nowISO()
  addEvent(orderId, { actorType, actorId, action, loc, note })
  persist(); return order
}

// ---- 从工单移除某参与人; 若是唯一参与人 → 撤销整单; 否则仅移除该参与人 ----
export function removeRecipientFromOrder(orderId, personnelId, { actorType = 'admin', actorId = 0 } = {}) {
  const order = db.orders.find(o => o.id === orderId)
  if (!order) return { result: 'not_found' }
  const recs = db.recipients.filter(r => r.order_id === orderId)
  if (recs.length <= 1) {
    if (order.status !== 'completed' && order.status !== 'cancelled') {
      applyAction(orderId, 'cancel', { actorType, actorId, note: '移除唯一参与人，撤销工单' })
    }
    return { result: 'order_cancelled' }
  }
  db.recipients = db.recipients.filter(r => !(r.order_id === orderId && r.personnel_id === personnelId))
  addEvent(orderId, { actorType, actorId, action: 'remove_recipient', note: '从工单移除参与人 #' + personnelId })
  persist()
  return { result: 'recipient_removed' }
}

// 供 seed 回写后强制持久化（直接改 order 时间戳后调用）
export function _persist() { persist() }

export function _resetAll() {
  db.orders = []; db.recipients = []; db.events = []
  db.categories = []; db.templates = []; persist()
}
export { db as _db }
