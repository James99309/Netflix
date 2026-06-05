// frontend/src/views/work-orders/mock/seed.js
// 首次播种：字典固定；示例工单基于运行时真实 personnel 生成（不硬编码可能不存在的人员）
import { _db, upsertCategory, upsertTemplate, createOrder, markDelivered, markRead, applyAction } from './workOrdersMock'

export function seedDictionaryOnce() {
  if (_db.categories.length) return
  const cats = [
    { name: '巡查任务', icon: 'Footprints', color: '#06b6d4', sort_order: 1, enabled: true },
    { name: '应急处置', icon: 'Siren',      color: '#ef4444', sort_order: 2, enabled: true },
    { name: '设备维修', icon: 'Wrench',     color: '#f59e0b', sort_order: 3, enabled: true },
    { name: '物品送达', icon: 'Package',    color: '#22c55e', sort_order: 4, enabled: true },
  ].map(upsertCategory)
  ;[
    { category_id: cats[0].id, title: '区域例行巡查', content: '请对指定区域进行例行巡查并反馈情况。', sort_order: 1, enabled: true },
    { category_id: cats[1].id, title: '现场应急支援', content: '现场发生异常，请立即前往处置并保持通讯畅通。', sort_order: 1, enabled: true },
    { category_id: cats[2].id, title: '设备故障检修', content: '设备报修，请携带工具前往检修。', sort_order: 1, enabled: true },
  ].forEach(upsertTemplate)
}

// personnel: 真实 /api/personnel 返回的数组；取前若干人造 2 张示例工单
export function seedOrdersOnce(personnel, adminId = 0) {
  if (_db.orders.length || !(personnel && personnel.length)) return
  const cats = _db.categories
  const pick = personnel.slice(0, Math.min(3, personnel.length))
  const recip = pick.map(p => ({
    personnel_id: p.id,
    delivered_device_id: (p.active_bindings && p.active_bindings[0] && p.active_bindings[0].device_id) || p.bound_device_id || null,
  }))
  // 单人示例（已完成全链路）
  const o1 = createOrder({
    projectId: pick[0] && pick[0].project_id || null, categoryId: cats[0] && cats[0].id,
    title: '一号楼大厅巡查', content: '请巡查一号楼大厅并反馈情况。',
    deadlineAt: new Date(Date.now() + 2 * 3600e3).toISOString(), createdBy: adminId,
    recipients: [recip[0]],
  })
  markDelivered(o1.id, recip[0].personnel_id); markRead(o1.id, recip[0].personnel_id)
  applyAction(o1.id, 'start', { actorType: 'personnel', actorId: recip[0].personnel_id })
  applyAction(o1.id, 'complete', { actorType: 'personnel', actorId: recip[0].personnel_id })
  // 多人示例（执行中）
  if (recip.length > 1) {
    const o2 = createOrder({
      projectId: pick[0] && pick[0].project_id || null, categoryId: cats[1] && cats[1].id,
      title: '现场应急支援', content: '现场异常，请就近支援并保持通讯。',
      deadlineAt: new Date(Date.now() + 1 * 3600e3).toISOString(), createdBy: adminId,
      recipients: recip,
    })
    recip.forEach(r => markDelivered(o2.id, r.personnel_id))
    markRead(o2.id, recip[0].personnel_id)
    applyAction(o2.id, 'start', { actorType: 'personnel', actorId: recip[0].personnel_id })
  }
}
