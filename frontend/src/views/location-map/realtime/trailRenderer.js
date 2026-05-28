/**
 * trailRenderer.js — 跟踪拖尾点连线管理.
 *
 * spec §3.4: 仅跟踪目标显示, 默认时长 5s, 5-10 个点连线 (alpha 渐变).
 *
 * 数据结构:
 *   trails = { [deviceId]: [{ ts, lng, lat, mode, x, y, floor_id }, ...] }
 *   头部 = 最旧, 尾部 = 最新.
 *
 * Outdoor 拖尾用 AMap.Polyline (色彩渐变近似: 多段 polyline 不同 opacity).
 * Indoor 拖尾用 SVG <polyline> overlay 在 marker layer 内.
 *
 * Sprint 1 阶段: 只实现 outdoor 拖尾 (AMap.Polyline). Indoor 拖尾留 TODO,
 * 但 buffer 数据结构通用 — Sprint 2 历史轨迹一并解决室内段渲染.
 */

const TRAIL_DURATION_MS = 5000
const MAX_POINTS = 10

export function createTrailManager({ map }) {
  /** @type {Map<number, Array<{ts:number, lng:number, lat:number, mode:string, x?:number, y?:number, floor_id?:number}>>} */
  const trails = new globalThis.Map()
  /** @type {Map<number, Array<any>>} AMap.Polyline 实例 (每段一条, 用于 alpha 渐变) */
  const polylines = new globalThis.Map()

  function appendPoint(deviceId, point) {
    deviceId = Number(deviceId)
    let buf = trails.get(deviceId)
    if (!buf) { buf = []; trails.set(deviceId, buf) }
    buf.push({ ...point, ts: point.ts || Date.now() })
    // 时间窗 + 点数双重裁剪
    const cutoff = Date.now() - TRAIL_DURATION_MS
    while (buf.length > 0 && buf[0].ts < cutoff) buf.shift()
    while (buf.length > MAX_POINTS) buf.shift()
    _redraw(deviceId, buf)
  }

  function removeDevice(deviceId) {
    deviceId = Number(deviceId)
    trails.delete(deviceId)
    const olds = polylines.get(deviceId) || []
    olds.forEach(l => map.remove(l))
    polylines.delete(deviceId)
  }

  function clear() {
    for (const id of Array.from(polylines.keys())) removeDevice(id)
  }

  function _redraw(deviceId, buf) {
    // 清旧 polyline
    const olds = polylines.get(deviceId) || []
    olds.forEach(l => map.remove(l))
    const newSegs = []

    // 只对 outdoor 段画线 (本 Sprint)
    const outdoorPoints = buf.filter(p => p.mode === 'outdoor' && Number.isFinite(p.lng))
    if (outdoorPoints.length < 2) {
      polylines.set(deviceId, newSegs)
      return
    }

    // 分段画 "幽灵拖尾" — 越靠近当前位置越亮越粗, 越旧越淡越细
    // (2026-05-28) 改成 cyan 跟主题一致, 加 round lineCap/Join 让端头柔和, 整体更"幽灵"
    for (let i = 0; i < outdoorPoints.length - 1; i++) {
      const t = (i + 1) / outdoorPoints.length  // 0..1, 末段=1 最新
      const seg = new window.AMap.Polyline({
        path: [
          [outdoorPoints[i].lng, outdoorPoints[i].lat],
          [outdoorPoints[i + 1].lng, outdoorPoints[i + 1].lat],
        ],
        strokeColor: '#06b6d4',                  // cyan, 跟主题 --lmg-accent 一致
        strokeWeight: 1.5 + t * 1.8,             // 1.5px (旧) → 3.3px (新), 透视感
        strokeOpacity: 0.15 + t * 0.65,          // 0.15 (旧) → 0.80 (新), 幽灵淡入
        lineCap: 'round',
        lineJoin: 'round',
        zIndex: 50,
      })
      map.add(seg)
      newSegs.push(seg)
    }
    polylines.set(deviceId, newSegs)
  }

  function destroy() {
    clear()
  }

  return { appendPoint, removeDevice, clear, destroy }
}
