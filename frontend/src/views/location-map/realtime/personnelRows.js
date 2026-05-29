/**
 * personnelRows.js — RTP-PL S1 数据派生纯函数.
 *
 * 把 raw /api/personnel + /api/devices + /api/departments + positions snapshot
 * 派生成 PersonnelListPanel 直接渲染的 rows.
 *
 * 一律返回新对象, 不 mutate 入参.
 */

const TALKIE_PRODUCT_TYPE = '对讲机'  // ProductType.product_type 中文 (源自 spec/后端 grep 确认)

/**
 * 仅保留对讲机.
 * @param {Array<Device>} devices
 * @returns {Array<Device>}
 */
export function filterTalkieDevices(devices) {
  if (!Array.isArray(devices)) return []
  return devices.filter(d => d?.product_type === TALKIE_PRODUCT_TYPE)
}

/**
 * 派生人员 row.
 * 仅保留: 至少有 1 个 active_binding 指向对讲机的人员.
 * @param {Array<Personnel>} personnel
 * @param {Set<number>} talkieIdSet — 对讲机 device.id 集合
 * @param {Object<number, Position>} positions — { device_id: { mode, outdoor, indoor, is_stale } }
 * @returns {Array<Row>}
 */
export function derivePersonRows(personnel, talkieIdSet, positions) {
  if (!Array.isArray(personnel) || !(talkieIdSet instanceof Set)) return []
  const posMap = positions || {}
  const rows = []
  for (const p of personnel) {
    const bindings = Array.isArray(p?.active_bindings) ? p.active_bindings : []
    const talkieBindings = bindings.filter(b => talkieIdSet.has(b.device_id))
    if (talkieBindings.length === 0) continue

    // 一人多绑: 取第一个有 position 的; 都没有则 null
    let primaryPos = null
    let primaryDeviceId = null
    for (const b of talkieBindings) {
      const pos = posMap[b.device_id]
      if (pos) { primaryPos = pos; primaryDeviceId = b.device_id; break }
    }
    if (primaryDeviceId == null) primaryDeviceId = talkieBindings[0].device_id

    rows.push({
      kind: 'person',
      key: `person:${p.id}`,
      person_id: p.id,
      name: p.name,
      avatar: p.avatar || null,
      gender: p.gender || null,
      title: p.title || '',
      employee_id: p.employee_id || '',
      department_id: p.department_id || null,
      department_name: p.department_name || '',
      is_online: !!p.online,
      talkie_count: talkieBindings.length,
      talkie_bindings: talkieBindings,
      primary_device_id: primaryDeviceId,
      position: primaryPos,
    })
  }
  return rows
}

/**
 * 派生独立对讲机 row (未被任何人员绑定的对讲机).
 * @param {Array<Device>} talkieDevices
 * @param {Array<Personnel>} personnel — 用于算"已绑 device id 集合"
 * @param {Object<number, Position>} positions
 * @returns {Array<Row>}
 */
export function deriveOrphanTalkieRows(talkieDevices, personnel, positions) {
  if (!Array.isArray(talkieDevices)) return []
  const posMap = positions || {}
  const boundIds = new Set()
  for (const p of (personnel || [])) {
    for (const b of (p?.active_bindings || [])) boundIds.add(b.device_id)
  }
  const rows = []
  for (const d of talkieDevices) {
    if (boundIds.has(d.id)) continue
    const pos = posMap[d.id] || null
    rows.push({
      kind: 'device',
      key: `device:${d.id}`,
      device_id: d.id,
      device_code: d.device_code || '',
      talkie_id: d.talkie_id || null,
      name: d.name || d.device_code || `设备 ${d.id}`,
      is_online: pos ? !pos.is_stale : false,
      position: pos,
    })
  }
  return rows
}

/**
 * 给某个部门构建 "祖先 / 当前" path 字符串.
 * @param {number} depId
 * @param {Object<number, Department>} depMap — { id: dep }
 * @param {number} maxDepth - 最多回溯几代 (防环)
 * @returns {string} — e.g. '总部 / 工程部 / 三组'; depId null/未找到返回 ''
 */
export function buildDepartmentPath(depId, depMap, maxDepth = 8) {
  if (depId == null || !depMap) return ''
  const parts = []
  let cur = depMap[depId]
  let guard = maxDepth
  while (cur && guard-- > 0) {
    parts.unshift(cur.name || `部门${cur.id}`)
    if (cur.parent_id == null) break
    cur = depMap[cur.parent_id]
  }
  return parts.join(' / ')
}

/**
 * 把 personRows + orphanTalkieRows 按部门 path 分组.
 * 独立对讲机统一分到 '__orphan__' 组, 排在最后.
 *
 * @param {Array<Row>} personRows
 * @param {Array<Row>} orphanRows
 * @param {Array<Department>} departments
 * @returns {Array<Group>}  — [{ key, label, rows }], label 是 path 字符串, '__orphan__' label='未绑定对讲机'
 */
export function groupRowsByDepartment(personRows, orphanRows, departments) {
  const depMap = {}
  for (const d of (departments || [])) depMap[d.id] = d

  // 按 path 聚合 (相同 path → 同一组)
  const groups = new Map()  // path → { rows: [] }
  for (const r of (personRows || [])) {
    const path = buildDepartmentPath(r.department_id, depMap) || '未分部门'
    if (!groups.has(path)) groups.set(path, { key: path, label: path, rows: [] })
    groups.get(path).rows.push(r)
  }

  const out = Array.from(groups.values())
  // 按 label 字母/字符序 (中文比较), 稳定排序
  out.sort((a, b) => a.label.localeCompare(b.label, 'zh-Hans-CN'))

  // 独立对讲机组永远放最后
  if ((orphanRows || []).length > 0) {
    out.push({ key: '__orphan__', label: '未绑定对讲机', rows: orphanRows })
  }
  return out
}
