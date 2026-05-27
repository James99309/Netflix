/**
 * Sprint 2B Plan B (2026-05-27): 轨迹时间插值工具
 * 用于 HistoryIndoorView 在 currentPlaybackTs 时定位当前位置 (含线性插值)
 */

/**
 * 在 trajectory.points 数组中找到 ts <= targetTs 的最后一个点 + 紧跟的下一个点.
 * @param {Array<{ts: string, mode: string, outdoor?: object, indoor?: object}>} points
 * @param {number} targetTs - milliseconds
 * @returns {{ prev: object|null, next: object|null, prevTs: number, nextTs: number }}
 */
export function findAdjacentPoints(points, targetTs) {
  if (!points || !points.length) return { prev: null, next: null, prevTs: 0, nextTs: 0 }
  let prev = null
  let next = null
  let prevTs = 0
  let nextTs = 0
  for (let i = 0; i < points.length; i++) {
    const p = points[i]
    const pTs = new Date(p.ts).getTime()
    if (pTs <= targetTs) {
      prev = p
      prevTs = pTs
    } else {
      next = p
      nextTs = pTs
      break
    }
  }
  return { prev, next, prevTs, nextTs }
}

/**
 * 在 targetTs 时刻对 trajectory 线性插值返回位置.
 */
export function interpolatePosition(points, targetTs) {
  const { prev, next, prevTs, nextTs } = findAdjacentPoints(points, targetTs)
  if (!prev) return null
  if (!next) return prev
  if (prev.mode !== next.mode) return prev
  if (prev.mode === 'indoor' && next.mode === 'indoor') {
    if (!prev.indoor || !next.indoor) return prev
    if (prev.indoor.floor_id !== next.indoor.floor_id) return prev
    const span = nextTs - prevTs
    if (span <= 0) return prev
    const t = (targetTs - prevTs) / span
    return {
      ...prev,
      indoor: {
        ...prev.indoor,
        x: prev.indoor.x + (next.indoor.x - prev.indoor.x) * t,
        y: prev.indoor.y + (next.indoor.y - prev.indoor.y) * t,
      },
    }
  }
  if (prev.mode === 'outdoor' && next.mode === 'outdoor') {
    if (!prev.outdoor || !next.outdoor) return prev
    const span = nextTs - prevTs
    if (span <= 0) return prev
    const t = (targetTs - prevTs) / span
    return {
      ...prev,
      outdoor: {
        lng: prev.outdoor.lng + (next.outdoor.lng - prev.outdoor.lng) * t,
        lat: prev.outdoor.lat + (next.outdoor.lat - prev.outdoor.lat) * t,
      },
    }
  }
  return prev
}

/**
 * 按楼层 + 时间分割: 已播 / 未播 点序列 (仅 indoor + 同楼层)
 */
export function splitFloorPointsByPlayback(points, floorId, targetTs) {
  const played = []
  const future = []
  if (!points || !points.length) return { playedPoints: played, futurePoints: future }
  for (const p of points) {
    if (p.mode !== 'indoor' || !p.indoor) continue
    if (p.indoor.floor_id !== floorId) continue
    const pTs = new Date(p.ts).getTime()
    if (pTs <= targetTs) played.push(p)
    else future.push(p)
  }
  if (played.length && future.length) {
    future.unshift(played[played.length - 1])
  }
  return { playedPoints: played, futurePoints: future }
}
