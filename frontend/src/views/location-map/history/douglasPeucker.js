/**
 * douglasPeucker.js — 轨迹抽稀算法.
 *
 * spec §2.6: outdoor 用 Haversine, indoor 用 (x,y) 米直接距离.
 *
 * 经典 Ramer-Douglas-Peucker:
 *   - 在 points[start..end] 中找到与 (start,end) 直线距离最远的点 farIdx
 *   - 若 farDist > epsilon: 递归处理 (start..farIdx) + (farIdx..end), 合并
 *   - 否则: 仅保留 start 和 end
 *
 * 性能: O(n log n) 平均, 最坏 O(n²) (退化为长链)
 */

const R = 6371000  // 地球半径 m

/**
 * 抽稀 outdoor 轨迹点.
 * @param {Array<{ts, mode, outdoor:{lng,lat}}>} points
 * @param {number} epsilonMeters
 */
export function simplifyOutdoor(points, epsilonMeters = 1.0) {
  if (!points || points.length < 3) return points || []
  return _rdpOutdoor(points, 0, points.length - 1, epsilonMeters)
}

function _rdpOutdoor(points, startIdx, endIdx, epsilon) {
  let farIdx = -1, farDist = 0
  for (let i = startIdx + 1; i < endIdx; i++) {
    const d = _perpDistOutdoor(points[i], points[startIdx], points[endIdx])
    if (d > farDist) { farDist = d; farIdx = i }
  }
  if (farDist > epsilon && farIdx >= 0) {
    const left = _rdpOutdoor(points, startIdx, farIdx, epsilon)
    const right = _rdpOutdoor(points, farIdx, endIdx, epsilon)
    return [...left, ...right.slice(1)]
  }
  return [points[startIdx], points[endIdx]]
}

function _perpDistOutdoor(p, a, b) {
  // 简化: 把经纬度转米平面 (近似), 再算点到线段距离
  // 地球小区域内 1° lat ≈ 111000m, 1° lng ≈ 111000 * cos(lat)
  const ax = a.outdoor.lng * 111000 * Math.cos(a.outdoor.lat * Math.PI / 180)
  const ay = a.outdoor.lat * 111000
  const bx = b.outdoor.lng * 111000 * Math.cos(a.outdoor.lat * Math.PI / 180)
  const by = b.outdoor.lat * 111000
  const px = p.outdoor.lng * 111000 * Math.cos(a.outdoor.lat * Math.PI / 180)
  const py = p.outdoor.lat * 111000
  return _pointToSegment(px, py, ax, ay, bx, by)
}

function _pointToSegment(px, py, ax, ay, bx, by) {
  const dx = bx - ax, dy = by - ay
  if (dx === 0 && dy === 0) return Math.hypot(px - ax, py - ay)
  const t = Math.max(0, Math.min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
  const cx = ax + t * dx, cy = ay + t * dy
  return Math.hypot(px - cx, py - cy)
}

/**
 * 抽稀 indoor 轨迹点 (米坐标直接欧氏).
 * @param {Array<{ts, mode, indoor:{x,y,floor_id}}>} points
 * @param {number} epsilonMeters
 */
export function simplifyIndoor(points, epsilonMeters = 1.0) {
  if (!points || points.length < 3) return points || []
  return _rdpIndoor(points, 0, points.length - 1, epsilonMeters)
}

function _rdpIndoor(points, startIdx, endIdx, epsilon) {
  let farIdx = -1, farDist = 0
  for (let i = startIdx + 1; i < endIdx; i++) {
    // 不同楼层不简化 (跨楼层段必须保留)
    if (points[i].indoor.floor_id !== points[startIdx].indoor.floor_id ||
        points[i].indoor.floor_id !== points[endIdx].indoor.floor_id) {
      farIdx = i; farDist = epsilon + 1; break
    }
    const d = _pointToSegment(
      points[i].indoor.x, points[i].indoor.y,
      points[startIdx].indoor.x, points[startIdx].indoor.y,
      points[endIdx].indoor.x, points[endIdx].indoor.y,
    )
    if (d > farDist) { farDist = d; farIdx = i }
  }
  if (farDist > epsilon && farIdx >= 0) {
    const left = _rdpIndoor(points, startIdx, farIdx, epsilon)
    const right = _rdpIndoor(points, farIdx, endIdx, epsilon)
    return [...left, ...right.slice(1)]
  }
  return [points[startIdx], points[endIdx]]
}

/**
 * 复合抽稀: 按 mode 分段 + 各段独立抽稀, 保留模式切换边界点.
 * @param {Array} points
 * @param {number} epsilonMeters
 * @returns {Array}
 */
export function simplifyTrajectory(points, epsilonMeters = 1.0) {
  if (!points || points.length < 3) return points || []
  const segments = []  // [{mode, points}]
  let curMode = points[0].mode
  let segStart = 0
  for (let i = 1; i < points.length; i++) {
    if (points[i].mode !== curMode) {
      segments.push({ mode: curMode, points: points.slice(segStart, i + 1) })  // 含交界点
      curMode = points[i].mode
      segStart = i
    }
  }
  segments.push({ mode: curMode, points: points.slice(segStart) })

  const simplified = []
  for (let i = 0; i < segments.length; i++) {
    const seg = segments[i]
    const result = seg.mode === 'outdoor' ? simplifyOutdoor(seg.points, epsilonMeters) : simplifyIndoor(seg.points, epsilonMeters)
    // 避免段间重复点
    if (i === 0) simplified.push(...result)
    else simplified.push(...result.slice(1))
  }
  return simplified
}
