/**
 * trailRenderer.js — 跟踪拖尾点连线管理.
 *
 * spec §3.4: 仅聚焦目标显示, 默认时长 5s, 5-10 个点连线.
 *
 * 数据结构:
 *   trails = { [deviceId]: [{ ts, lng, lat, mode, ... }, ...] }  头=最旧 尾=最新.
 *
 * 2026-06-01 性能终版 (单线):
 *   历史: ① 原始每 tick map.remove/add ~9 条 polyline → 严重卡顿(覆盖物树反复重建);
 *         ② 池化复用 + 每 tick setPath ~9 条 → 改善但 3D 倾斜底图下 9 条矢量线每帧重投影仍卡.
 *   终版: **每个 device 只用 1 条 AMap.Polyline**, 每 tick 仅 1 次 setPath(全路径). 顶点数≤MAX_POINTS,
 *         单一覆盖物, 3D 拖动时每帧只重投影 1 条线 → 开销最低. 牺牲逐段渐变(改统一 cyan 半透明).
 *   只有 removeDevice/clear/destroy 才真 map.remove.
 */

const TRAIL_DURATION_MS = 5000
const MAX_POINTS = 10

export function createTrailManager({ map }) {
  /** @type {Map<number, Array<{ts:number, lng:number, lat:number, mode:string}>>} */
  const trails = new globalThis.Map()
  /** @type {Map<number, any>} deviceId → 单条 AMap.Polyline (创建后复用) */
  const lines = new globalThis.Map()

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

  function _redraw(deviceId, buf) {
    const pts = buf
      .filter(p => p.mode === 'outdoor' && Number.isFinite(p.lng))
      .map(p => [p.lng, p.lat])
    let line = lines.get(deviceId)
    if (pts.length < 2) { line?.hide?.(); return }
    if (!line) {
      line = new window.AMap.Polyline({
        path: pts,
        strokeColor: '#06b6d4',     // cyan, 跟主题一致
        strokeWeight: 3,
        strokeOpacity: 0.6,         // 统一半透明 "幽灵" 观感
        lineCap: 'round',
        lineJoin: 'round',
        zIndex: 50,
        bubble: true,               // 不拦截地图事件
      })
      map.add(line)
      lines.set(deviceId, line)
    } else {
      line.setPath(pts)
      line.show?.()
    }
  }

  function removeDevice(deviceId) {
    deviceId = Number(deviceId)
    trails.delete(deviceId)
    const line = lines.get(deviceId)
    if (line) { try { map.remove(line) } catch (_) {} }
    lines.delete(deviceId)
  }

  function clear() {
    for (const id of Array.from(lines.keys())) removeDevice(id)
    trails.clear()
  }

  // 2026-06-01: 地图手势 (拖动/旋转/缩放) 期间临时隐藏拖尾线, 避免 3D 逐帧重投影矢量线拖慢帧率.
  function setVisible(v) {
    for (const line of lines.values()) { v ? line.show?.() : line.hide?.() }
  }

  function destroy() {
    clear()
  }

  return { appendPoint, removeDevice, clear, destroy, setVisible }
}
