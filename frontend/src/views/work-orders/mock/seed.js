// frontend/src/views/work-orders/mock/seed.js
// 首次播种：字典固定；示例工单基于运行时真实 personnel 生成（不硬编码可能不存在的人员）。
// 示例工单覆盖：5 类别 × 5 状态 × 近 7 日时间分布 × 单人/多人/逾期，供统计分析图表有料可看。
import { _db, upsertCategory, upsertTemplate, createOrder, markDelivered, markRead, applyAction, _persist } from './workOrdersMock'

export function seedDictionaryOnce() {
  if (_db.categories.length) return
  const cats = [
    { name: '巡查任务', icon: 'Footprints', color: '#06b6d4', sort_order: 1, enabled: true },
    { name: '应急处置', icon: 'Siren',      color: '#ef4444', sort_order: 2, enabled: true },
    { name: '设备维修', icon: 'Wrench',     color: '#f59e0b', sort_order: 3, enabled: true },
    { name: '物品送达', icon: 'Package',    color: '#22c55e', sort_order: 4, enabled: true },
    { name: '环境保洁', icon: 'Sparkles',   color: '#8b5cf6', sort_order: 5, enabled: true },
  ].map(upsertCategory)
  ;[
    { category_id: cats[0].id, title: '区域例行巡查', content: '请对指定区域进行例行巡查并反馈情况。', sort_order: 1, enabled: true },
    { category_id: cats[0].id, title: '夜间安全巡查', content: '请加强夜间巡查，注意围界与消防通道。', sort_order: 2, enabled: true },
    { category_id: cats[1].id, title: '现场应急支援', content: '现场发生异常，请立即前往处置并保持通讯畅通。', sort_order: 1, enabled: true },
    { category_id: cats[2].id, title: '设备故障检修', content: '设备报修，请携带工具前往检修。', sort_order: 1, enabled: true },
    { category_id: cats[3].id, title: '物资配送到岗', content: '请将物资配送至指定岗位并确认签收。', sort_order: 1, enabled: true },
    { category_id: cats[4].id, title: '区域清洁整理', content: '请对指定区域进行清洁整理并反馈完成情况。', sort_order: 1, enabled: true },
  ].forEach(upsertTemplate)
}

// personnel: 真实 /api/personnel 返回的数组；据此批量生成丰富示例工单
export function seedOrdersOnce(personnel, adminId = 0) {
  if (_db.orders.length || !(personnel && personnel.length)) return
  const cats = _db.categories
  const tpls = _db.templates
  const P = personnel
  const pid0 = (P[0] && P[0].project_id) || null

  const devOf = (p) => (p.active_bindings && p.active_bindings[0] && p.active_bindings[0].device_id) || p.bound_device_id || null
  const recOf = (idxs) => idxs.map(i => { const p = P[i % P.length]; return { personnel_id: p.id, delivered_device_id: devOf(p) } })
  const daysAgo = (n, h, m = 0) => { const d = new Date(); d.setHours(h, m, 0, 0); d.setDate(d.getDate() - n); return d.toISOString() }
  const plusMin = (iso, min) => new Date(new Date(iso).getTime() + min * 60000).toISOString()
  const nowMinus = (min) => new Date(Date.now() - min * 60000).toISOString()

  // 各类别标题池
  const TITLES = {
    '巡查任务': ['一号楼大厅巡查', '地下车库安全巡查', '东区围界夜间巡查', '消防通道检查', '屋顶设备区巡查', '南门岗例行巡查'],
    '应急处置': ['现场应急支援', '可疑人员核查', '消防报警核实', '电梯困人处置', '突发漏水处置'],
    '设备维修': ['门禁读卡器故障检修', '监控摄像头离线处理', '广播终端无声排查', '道闸不抬杆检修', '巡更点位故障更换'],
    '物品送达': ['对讲机配发到岗', '钥匙交接送达', '工牌补办送达', '物资领用配送'],
    '环境保洁': ['大厅地面清洁', '卫生间保洁巡检', '绿化带杂物清理', '电梯轿厢擦拭'],
  }
  const titleSeq = {}
  const titleFor = (name) => { const arr = TITLES[name] || ['任务']; const k = titleSeq[name] || 0; titleSeq[name] = k + 1; return arr[k % arr.length] }
  const contentFor = (catId) => { const t = tpls.find(x => x.category_id === catId); return t ? t.content : '请按要求执行任务并反馈。' }

  // 工单计划 c=类别索引 r=参与人索引 d=派发(天前) h=派发时 s=状态 dur=完成时长(分) od=是否逾期 ddl=时效(小时)
  const PLAN = [
    { c: 0, r: [0],       d: 6, h: 8,  s: 'completed',   dur: 35, ddl: 4 },
    { c: 2, r: [1],       d: 6, h: 10, s: 'completed',   dur: 70, ddl: 6 },
    { c: 3, r: [2, 3],    d: 6, h: 14, s: 'completed',   dur: 25, ddl: 3 },
    { c: 1, r: [4],       d: 5, h: 9,  s: 'completed',   dur: 18, ddl: 2 },
    { c: 4, r: [5, 6],    d: 5, h: 13, s: 'completed',   dur: 50, ddl: 5 },
    { c: 2, r: [0, 2, 4], d: 5, h: 16, s: 'cancelled' },
    { c: 0, r: [1],       d: 4, h: 8,  s: 'completed',   dur: 22, ddl: 3 },
    { c: 1, r: [3, 4],    d: 4, h: 11, s: 'in_progress', od: true },
    { c: 3, r: [6],       d: 4, h: 15, s: 'completed',   dur: 40, ddl: 5 },
    { c: 4, r: [5],       d: 3, h: 9,  s: 'paused',      od: true },
    { c: 0, r: [0, 1, 2], d: 3, h: 13, s: 'completed',   dur: 30, ddl: 4 },
    { c: 1, r: [2],       d: 3, h: 17, s: 'cancelled' },
    { c: 2, r: [3, 4, 5], d: 2, h: 8,  s: 'completed',   dur: 55, ddl: 5 },
    { c: 4, r: [6],       d: 2, h: 10, s: 'in_progress', od: true },
    { c: 3, r: [0],       d: 2, h: 14, s: 'completed',   dur: 20, ddl: 3 },
    { c: 0, r: [1, 2],    d: 1, h: 9,  s: 'completed',   dur: 28, ddl: 2 },
    { c: 1, r: [4],       d: 1, h: 11, s: 'in_progress', od: true },
    { c: 2, r: [3, 5],    d: 1, h: 15, s: 'paused',      od: true },
    { c: 3, r: [6],       d: 1, h: 18, s: 'dispatched',  od: true },
    { c: 4, r: [0, 1],    d: 0, h: 8,  s: 'completed',   dur: 24, ddl: 2 },
    { c: 0, r: [2, 3],    d: 0, h: 10, s: 'in_progress', ddl: 4 },
    { c: 2, r: [4],       d: 0, h: 11, s: 'dispatched',  od: true },
    { c: 3, r: [5, 6],    d: 0, h: 14, s: 'dispatched',  ddl: 3 },
    { c: 1, r: [0, 2, 4], d: 0, h: 16, s: 'in_progress', ddl: 2 },
    { c: 4, r: [1],       d: 0, h: 17, s: 'dispatched',  ddl: 5 },
  ]

  for (const row of PLAN) {
    const cat = cats[row.c % cats.length]
    if (!cat) continue
    const recips = recOf(row.r)
    const dispISO = daysAgo(row.d, row.h)
    const terminal = row.s === 'completed' || row.s === 'cancelled'
    let deadlineISO
    if (terminal) deadlineISO = plusMin(dispISO, (row.ddl || 4) * 60)
    else if (row.od) deadlineISO = nowMinus(40)                       // 已逾期：截止落在当前之前
    else deadlineISO = plusMin(new Date().toISOString(), (row.ddl || 3) * 60)

    const o = createOrder({
      projectId: pid0, categoryId: cat.id,
      title: titleFor(cat.name), content: contentFor(cat.id),
      deadlineAt: deadlineISO, createdBy: adminId, recipients: recips,
    })
    // 送达 / 已阅回执（dispatched 状态保留「已送达未读」）
    recips.forEach(rc => { markDelivered(o.id, rc.personnel_id); if (row.s !== 'dispatched') markRead(o.id, rc.personnel_id) })
    const actor = recips[0].personnel_id
    if (row.s === 'in_progress') {
      applyAction(o.id, 'start', { actorType: 'personnel', actorId: actor })
    } else if (row.s === 'paused') {
      applyAction(o.id, 'start', { actorType: 'personnel', actorId: actor })
      applyAction(o.id, 'pause', { actorType: 'personnel', actorId: actor })
    } else if (row.s === 'completed') {
      applyAction(o.id, 'start', { actorType: 'personnel', actorId: actor })
      applyAction(o.id, 'complete', { actorType: 'personnel', actorId: actor })
    } else if (row.s === 'cancelled') {
      applyAction(o.id, 'cancel', { actorType: 'admin', actorId: adminId })
    }
    // 回填时间戳到历史日期（趋势/统计才有分布）
    o.dispatched_at = dispISO
    if (o.started_at) o.started_at = plusMin(dispISO, 4)
    if (o.finished_at) o.finished_at = plusMin(dispISO, row.dur || 30)
    if (o.cancelled_at) o.cancelled_at = plusMin(dispISO, 20)
  }
  _persist()
}
