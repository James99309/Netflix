/**
 * trailRenderer.js — 跟踪拖尾点连线管理.
 *
 * spec §3.4: 仅聚焦目标显示, 默认时长 5s, 5-10 个点连线 (alpha 渐变).
 *
 * 数据结构:
 *   trails = { [deviceId]: [{ ts, lng, lat, mode, x, y, floor_id }, ...] }
 *   头部 = 最旧, 尾部 = 最新.
 *
 * 2026-06-01 性能重写:
 *   原实现每个 SSE tick (1Hz) 都 map.remove() ~9 条旧 polyline + map.add() ~9 条新 polyline.
 *   在 3D/倾斜 WebGL 底图上, overlay 的增删会反复重建覆盖物树 → 持续掉帧, 取消跟踪后还要"排空"才恢复.
 *   改为**池化复用**: 每个 device 保留一组 polyline 对象, 每 tick 只 setPath() 更新几何 + 多余的 hide(),
 *   永不在 tick 内 add/remove. 颜色/粗细按"池槽位"静态预设 (越靠尾部越亮越粗), 避免每帧 setOptions 重绘.
 *   只有 removeDevice()/clear()/destroy() 才真正 map.remove().
 */

const TRAIL_DURATION_MS = 5000
const MAX_POINTS = 10
const MAX_SEGS = MAX_POINTS - 1   // 最多段数 = 池容量

export function createTrailManager({ map }) {
  /** @type {Map<number, Array<{ts:number, lng:number, lat:number, mode:string, x?:number, y?:number, floor_id?:number}>>} */
  const trails = new globalThis.Map()
  /** @type {Map<number, Array<any>>} AMap.Polyline 池 (创建后复用, 不在 tick 内增删) */
  const pools = new globalThis.Map()

  // 池槽 i (0=最旧) 的静态样式: 越靠尾部 (i 大) 越亮越粗, 近似"幽灵"渐变.
  function _segStyle(i) {
    const t = (i + 1) / MAX_SEGS   // 0..1
    return {
      strokeColor: '#06b6d4',
      strokeWeight: 1.5 + t * 1.8,     // 1.5 → 3.3
      strokeOpacity: 0.15 + t * 0.65,  // 0.15 → 0.80
      lineCap: 'round',
      lineJoin: 'round',
      zIndex: 50,
    }
  }

  function _getPool(deviceId) {
    let pool = pools.get(deviceId)
    if (!pool) { pool = []; pools.set(deviceId, pool) }
    return pool
  }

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
    const pool = pools.get(deviceId) || []
    pool.forEach(l => { try { map.remove(l) } catch (_) {} })
    pools.delete(deviceId)
  }

  function clear() {
    for (const id of Array.from(pools.keys())) removeDevice(id)
    trails.clear()
  }

  function _redraw(deviceId, buf) {
    const pool = _getPool(deviceId)
    // 只对 outdoor 段画线 (本 Sprint)
    const outdoorPoints = buf.filter(p => p.mode === 'outdoor' && Number.isFinite(p.lng))
    const segCount = Math.max(0, outdoorPoints.length - 1)

    for (let i = 0; i < segCount; i++) {
      const path = [
        [outdoorPoints[i].lng, outdoorPoints[i].lat],
        [outdoorPoints[i + 1].lng, outdoorPoints[i + 1].lat],
      ]
      let seg = pool[i]
      if (!seg) {
        // 池内不存在则创建一次 (静态样式), 之后只 setPath 复用
        seg = new window.AMap.Polyline({ path, ..._segStyle(i) })
        map.add(seg)
        pool[i] = seg
      } else {
        seg.setPath(path)
        seg.show?.()
      }
    }
    // 多余的池槽隐藏 (不 remove, 留着下次复用)
    for (let i = segCount; i < pool.length; i++) {
      pool[i]?.hide?.()
    }
  }

  function destroy() {
    clear()
  }

  return { appendPoint, removeDevice, clear, destroy }
}
