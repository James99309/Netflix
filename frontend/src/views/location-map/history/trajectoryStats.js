/**
 * trajectoryStats.js — 轨迹统计 + 停留点检测.
 *
 * spec §4.5 + §2.5:
 *   - 总距离: outdoor Haversine + indoor (x,y) 米, 跨段不连
 *   - 总时长: end - start
 *   - 平均/最大速度: 段内 (相邻点距/时长)
 *   - 停留点: 连续 ≥ 5min 所有点位置在 < 5m radius (outdoor Haversine / indoor 米)
 *
 * Sprint 2A 不算: 楼层切换次数 / 区域停留 Top (留 Sprint 2B)
 */

const EARTH_R = 6371000

const STOP_DURATION_MS = 5 * 60 * 1000  // 5min
const STOP_RADIUS_M = 5

/**
 * 计算轨迹总距离 (米).
 */
export function totalDistance(points) {
  let d = 0
  for (let i = 1; i < points.length; i++) {
    const p1 = points[i - 1], p2 = points[i]
    if (p1.mode !== p2.mode) continue  // 跨段不连
    d += _pairDist(p1, p2)
  }
  return d
}

/**
 * 计算 avg/max 速度 (m/s).
 * 段内: 距/时长. 跨段: 跳过.
 */
export function speedStats(points) {
  let totalDist = 0, totalDt = 0, maxSpeed = 0
  for (let i = 1; i < points.length; i++) {
    const p1 = points[i - 1], p2 = points[i]
    if (p1.mode !== p2.mode) continue
    const d = _pairDist(p1, p2)
    const dt = (new Date(p2.ts) - new Date(p1.ts)) / 1000
    if (dt <= 0) continue
    totalDist += d
    totalDt += dt
    maxSpeed = Math.max(maxSpeed, d / dt)
  }
  return {
    avg_mps: totalDt ? totalDist / totalDt : 0,
    max_mps: maxSpeed,
  }
}

/**
 * 客户端停留点检测.
 * 用 sliding window: 找 ≥ STOP_DURATION_MS 跨度内, 所有点距首点 < STOP_RADIUS_M 的连续段.
 */
export function detectStops(points) {
  const stops = []
  let i = 0
  while (i < points.length) {
    const startP = points[i]
    let j = i + 1
    while (j < points.length) {
      // 跨段或跨楼层中断
      if (points[j].mode !== startP.mode) break
      if (startP.mode === 'indoor' && points[j].indoor.floor_id !== startP.indoor.floor_id) break
      const d = _pairDist(startP, points[j])
      if (d > STOP_RADIUS_M) break
      j++
    }
    const dur = j > i + 1 ? (new Date(points[j - 1].ts) - new Date(startP.ts)) : 0
    if (dur >= STOP_DURATION_MS) {
      const centroid = _centroid(points.slice(i, j))
      stops.push({
        start_ts: startP.ts,
        end_ts: points[j - 1].ts,
        duration_s: Math.floor(dur / 1000),
        mode: startP.mode,
        ...(startP.mode === 'outdoor'
          ? { outdoor: centroid }
          : { indoor: { ...startP.indoor, x: centroid.x, y: centroid.y } }
        ),
      })
      i = j
    } else {
      i++
    }
  }
  return stops
}

/**
 * 通用一对点距 (米).
 */
function _pairDist(p1, p2) {
  if (p1.mode === 'outdoor' && p1.outdoor && p2.outdoor) {
    return _haversine(p1.outdoor, p2.outdoor)
  }
  if (p1.mode === 'indoor' && p1.indoor && p2.indoor) {
    if (p1.indoor.floor_id !== p2.indoor.floor_id) return 0  // 跨楼层不算水平距
    return Math.hypot(p2.indoor.x - p1.indoor.x, p2.indoor.y - p1.indoor.y)
  }
  return 0
}

function _haversine(a, b) {
  const dLat = (b.lat - a.lat) * Math.PI / 180
  const dLng = (b.lng - a.lng) * Math.PI / 180
  const A = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * Math.PI / 180) * Math.cos(b.lat * Math.PI / 180) * Math.sin(dLng / 2) ** 2
  return EARTH_R * 2 * Math.atan2(Math.sqrt(A), Math.sqrt(1 - A))
}

function _centroid(group) {
  const mode = group[0].mode
  if (mode === 'outdoor') {
    let lng = 0, lat = 0
    for (const p of group) { lng += p.outdoor.lng; lat += p.outdoor.lat }
    return { lng: lng / group.length, lat: lat / group.length }
  }
  let x = 0, y = 0
  for (const p of group) { x += p.indoor.x; y += p.indoor.y }
  return { x: x / group.length, y: y / group.length }
}

/**
 * Sprint 2B Plan B: 跨楼层切换次数.
 * @param {Array} points
 * @returns {number}
 */
export function countFloorSwitches(points) {
  if (!points?.length) return 0
  let n = 0
  let prevFloorId = null
  for (const p of points) {
    if (p.mode !== 'indoor' || !p.indoor) {
      prevFloorId = null
      continue
    }
    if (prevFloorId != null && p.indoor.floor_id !== prevFloorId) {
      n++
    }
    prevFloorId = p.indoor.floor_id
  }
  return n
}

/**
 * Sprint 2B Plan B: 区域停留 Top (按 indoor.area_id 累加时长, Top 5).
 * @param {Array} points
 * @returns {Array<{area_id, area_name, duration_s}>}
 */
export function computeAreaDwellTop(points) {
  if (!points?.length) return []
  const acc = new globalThis.Map()
  for (let i = 0; i < points.length - 1; i++) {
    const p = points[i]
    if (p.mode !== 'indoor' || !p.indoor) continue
    const next = points[i + 1]
    const dt = (new Date(next.ts).getTime() - new Date(p.ts).getTime()) / 1000
    if (dt <= 0) continue
    const a = p.indoor.area_id
    if (!acc.has(a)) acc.set(a, { area_id: a, area_name: p.indoor.area_name || `区域 ${a}`, duration_s: 0 })
    acc.get(a).duration_s += dt
  }
  return Array.from(acc.values())
    .sort((x, y) => y.duration_s - x.duration_s)
    .slice(0, 5)
}

/**
 * 2026-06-02: 区域停留 Top + 楼层维度细分 (按 indoor.area_id 累加, 内含各 floor 细分).
 * 与播放条的 area_change/floor_change 事件呼应.
 * @param {Array} points
 * @returns {Array<{area_id, area_name, duration_s, floors:Array<{floor_id, floor_label, duration_s}>}>}
 */
export function computeAreaFloorDwell(points) {
  if (!points?.length) return []
  const areas = new globalThis.Map()
  const _touch = (acc, ts) => {
    acc.start_ts = acc.start_ts == null ? ts : Math.min(acc.start_ts, ts)
    acc.end_ts = acc.end_ts == null ? ts : Math.max(acc.end_ts, ts)
  }
  for (let i = 0; i < points.length - 1; i++) {
    const p = points[i]
    if (p.mode !== 'indoor' || !p.indoor) continue
    const next = points[i + 1]
    const ts = new Date(p.ts).getTime()
    const dt = (new Date(next.ts).getTime() - ts) / 1000
    if (dt <= 0) continue
    const aid = p.indoor.area_id
    if (!areas.has(aid)) {
      areas.set(aid, { area_id: aid, area_name: p.indoor.area_name || `区域 ${aid}`, duration_s: 0, start_ts: null, end_ts: null, _floors: new globalThis.Map() })
    }
    const a = areas.get(aid)
    a.duration_s += dt; _touch(a, ts)
    const fid = p.indoor.floor_id
    if (!a._floors.has(fid)) {
      a._floors.set(fid, { floor_id: fid, floor_label: p.indoor.floor_label || `F${fid}`, duration_s: 0, start_ts: null, end_ts: null })
    }
    const fl = a._floors.get(fid)
    fl.duration_s += dt; _touch(fl, ts)
  }
  // 末点无 next 不进循环, 单独补 end_ts (保证结束时间不丢最后一帧)
  const last = points[points.length - 1]
  if (last?.mode === 'indoor' && last.indoor && areas.has(last.indoor.area_id)) {
    const ts = new Date(last.ts).getTime()
    _touch(areas.get(last.indoor.area_id), ts)
    const fl = areas.get(last.indoor.area_id)._floors.get(last.indoor.floor_id)
    if (fl) _touch(fl, ts)
  }
  return Array.from(areas.values())
    .map(a => ({
      area_id: a.area_id, area_name: a.area_name, duration_s: a.duration_s, start_ts: a.start_ts, end_ts: a.end_ts,
      floors: Array.from(a._floors.values())
        .map(f => ({ floor_id: f.floor_id, floor_label: f.floor_label, duration_s: f.duration_s, start_ts: f.start_ts, end_ts: f.end_ts }))
        .sort((x, y) => y.duration_s - x.duration_s),
    }))
    .sort((x, y) => y.duration_s - x.duration_s)
    .slice(0, 5)
}

/**
 * 一站式: 给 trajectory points 返回完整 stats + stops (Sprint 2A 客户端算).
 * 若 mock 已带 stats/stops, 调用方可优先用 mock 的, 此 helper 是兜底.
 */
export function computeFullStats(points, queryStartTs, queryEndTs) {
  const totalDist = totalDistance(points)
  const speed = speedStats(points)
  const stops = detectStops(points)
  const floor_switches = countFloorSwitches(points)
  const area_dwell_top = computeAreaDwellTop(points)
  return {
    total_distance_m: totalDist,
    total_duration_s: Math.floor((queryEndTs - queryStartTs) / 1000),
    floor_switches,
    area_dwell_top,
    avg_speed_mps: speed.avg_mps,
    max_speed_mps: speed.max_mps,
    _stops: stops,
  }
}
