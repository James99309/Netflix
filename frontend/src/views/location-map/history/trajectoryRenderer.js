/**
 * trajectoryRenderer.js — 历史轨迹 AMap 渲染器.
 *
 * spec §2.4:
 *   - 每个 device 一组 AMap.Polyline 分段 (按时间切片, ~10 点一段)
 *     - 已播段: strokeOpacity=1.0 实线 (color = device.color)
 *     - 未播段: strokeOpacity=0.3 虚线 strokeStyle='dashed'
 *   - 停留点: AMap.CircleMarker (固定 px) + duration label
 *   - 当前位置 marker: createMarkerEl(device, status='online', selected=true, isPrimary=true) + 颜色环重写为 device.color
 *
 * API:
 *   createTrajectoryRenderer(map) → { setTrajectories, setPlaybackProgress, destroy }
 *
 * indoor 段 (Sprint 2A) 跳过渲染 (mode==='indoor' 的点不画 polyline 也不放 marker).
 */

import { createMarkerEl } from '../realtime/markerRenderer'

export function createTrajectoryRenderer(map) {
  /** @type {Map<number, {color, points, polylines, stops, marker, stopMarkers}>} */
  const devices = new globalThis.Map()
  let currentPlaybackTs = 0
  let vis = { trajectory: true, stops: true }   // 2026-06-02: 图层显隐

  function setTrajectories(trajectoriesByDevice) {
    // trajectoriesByDevice: Map<deviceId, { device_id, color, points, stops, _device }>
    // 清旧
    clear()
    for (const [deviceId, t] of trajectoriesByDevice) {
      _setOne(deviceId, t)
    }
    setPlaybackProgress(currentPlaybackTs)
  }

  function _setOne(deviceId, t) {
    // 2026-06-02: 改用 2 条 polyline (已播实线 / 未播虚线), setPlaybackProgress 内按插值点精确切分,
    //   修复旧 8 点分段在跨段时整段点亮 → 渲染进度超过 marker 的 bug.
    const outdoorPoints = (t.points || [])
      .filter(p => p.mode === 'outdoor' && p.outdoor)
      .map(p => ({ ts: new Date(p.ts).getTime(), lng: p.outdoor.lng, lat: p.outdoor.lat }))
    const playedPoly = new window.AMap.Polyline({
      path: [], strokeColor: t.color, strokeWeight: 4, strokeOpacity: 1.0, strokeStyle: 'solid', zIndex: 82,
    })
    const futurePoly = new window.AMap.Polyline({
      path: [], strokeColor: t.color, strokeWeight: 4, strokeOpacity: 0.3, strokeStyle: 'dashed', zIndex: 80,
    })
    map.add(playedPoly)
    map.add(futurePoly)
    const stopMarkers = _buildStopMarkers(t.stops || [])
    stopMarkers.forEach(s => map.add(s))
    const marker = _buildCurrentMarker(t._device, t.color)
    if (marker) map.add(marker)
    devices.set(deviceId, { ...t, outdoorPoints, playedPoly, futurePoly, stopMarkers, marker })
  }

  /**
   * AMap.CircleMarker (锚定 lng/lat, 固定 px 半径).
   */
  function _buildStopMarkers(stops) {
    const list = []
    for (const stop of stops) {
      if (stop.mode !== 'outdoor' || !stop.outdoor) continue  // Sprint 2A 仅 outdoor 停留点
      const cm = new window.AMap.CircleMarker({
        center: [stop.outdoor.lng, stop.outdoor.lat],
        radius: 14,
        strokeColor: '#f59e0b',
        strokeWeight: 2,
        fillColor: '#fef3c7',
        fillOpacity: 0.8,
        zIndex: 60,
        extData: { stop },
      })
      list.push(cm)
      // 时长 label (小数字 marker 叠在上面)
      const div = document.createElement('div')
      div.style.cssText = 'background:#f59e0b; color:#fff; font-size:10px; padding:1px 5px; border-radius:8px; font-weight:600; pointer-events:none;'
      div.textContent = `${Math.floor(stop.duration_s / 60)}m`
      const labelMk = new window.AMap.Marker({
        position: [stop.outdoor.lng, stop.outdoor.lat],
        content: div,
        offset: new window.AMap.Pixel(-12, 8),
        zIndex: 70,
      })
      list.push(labelMk)
    }
    return list
  }

  function _buildCurrentMarker(device, color) {
    if (!device) return null
    // head = 原圆 marker (status/track ring 重新着色为 device.color)
    const head = createMarkerEl({ device, status: 'online', selected: true, isPrimary: true, stale: false })
    const sr = head.querySelector('.rt-marker__status-ring')
    const tr = head.querySelector('.rt-marker__track-ring')
    if (sr) sr.style.borderColor = color
    if (tr) { tr.style.borderColor = color; tr.style.boxShadow = `inset 0 0 0 2px #fff` }
    head.style.position = head.style.position || 'relative'
    // 名称 label — 移到 head 上方, 给下方垂线让位
    const lbl = document.createElement('div')
    lbl.textContent = device.name || `设备 ${device.device_id}`
    lbl.style.cssText = 'position:absolute;left:50%;bottom:100%;transform:translate(-50%,-4px);white-space:nowrap;'
      + 'font-size:11px;font-weight:600;color:#0f172a;background:rgba(255,255,255,0.92);'
      + 'padding:1px 6px;border-radius:8px;box-shadow:0 1px 3px rgba(8,15,40,0.2);pointer-events:none;'
    lbl.style.border = `1px solid ${color}`
    head.appendChild(lbl)
    // 2026-06-02: 大头钉 — head 上 + 较短垂线下, tip(底端)锚 lng/lat
    const wrap = document.createElement('div')
    wrap.style.cssText = 'display:flex;flex-direction:column;align-items:center;'
    const stem = document.createElement('div')
    stem.style.cssText = `width:2px;height:14px;background:${color};opacity:0.9;`
    wrap.appendChild(head)
    wrap.appendChild(stem)
    return new window.AMap.Marker({
      position: [0, 0],  // 占位, setPlaybackProgress 内更新
      content: wrap,
      offset: new window.AMap.Pixel(-14, -42),  // tip 锚 lng/lat: head≈28 + stem 14 (部署后可按截图微调)
      zIndex: 200,
      extData: { device_id: device.device_id, color },
    })
  }

  /**
   * 按 currentTs 切分已播/未播 path (在插值当前点处切, 线端 = marker) + 更新 marker.
   */
  function setPlaybackProgress(playbackTs) {
    currentPlaybackTs = playbackTs
    for (const [, d] of devices) {
      _updatePaths(d, playbackTs)
      _updateCurrentMarker(d, playbackTs)
    }
  }

  // 当前 outdoor 插值位置 [lng,lat]; 当前段非 outdoor (indoor/无) → null
  function _currentOutdoorPos(d, ts) {
    const points = d.points
    if (!points || !points.length) return null
    let prev = null, next = null
    for (let i = 0; i < points.length; i++) {
      const pTs = new Date(points[i].ts).getTime()
      if (pTs <= ts) prev = points[i]
      else { next = points[i]; break }
    }
    if (!prev || prev.mode !== 'outdoor' || !prev.outdoor) return null
    if (next && next.mode === 'outdoor' && next.outdoor) {
      const t1 = new Date(prev.ts).getTime(), t2 = new Date(next.ts).getTime()
      const r = t2 > t1 ? (ts - t1) / (t2 - t1) : 0
      return [
        prev.outdoor.lng + (next.outdoor.lng - prev.outdoor.lng) * r,
        prev.outdoor.lat + (next.outdoor.lat - prev.outdoor.lat) * r,
      ]
    }
    return [prev.outdoor.lng, prev.outdoor.lat]
  }

  // 2026-06-02: 图层显隐 — trajectory(线+marker) / stops(停留圈)
  function setVisibility(v) {
    vis = { ...vis, ...(v || {}) }
    for (const [, d] of devices) {
      for (const s of (d.stopMarkers || [])) { vis.stops ? s.show?.() : s.hide?.() }
    }
    setPlaybackProgress(currentPlaybackTs)
  }

  function _updatePaths(d, ts) {
    if (!vis.trajectory) { d.playedPoly?.setPath([]); d.futurePoly?.setPath([]); return }
    const od = d.outdoorPoints || []
    const played = []
    const future = []
    for (const p of od) {
      if (p.ts <= ts) played.push([p.lng, p.lat])
      else future.push([p.lng, p.lat])
    }
    // 在插值当前点处切: 已播末端 = marker, 未播起点 = marker (仅当前段是 outdoor)
    const cur = _currentOutdoorPos(d, ts)
    if (cur) {
      played.push(cur)
      future.unshift(cur)
    }
    d.playedPoly?.setPath(played.length >= 2 ? played : [])
    d.futurePoly?.setPath(future.length >= 2 ? future : [])
  }

  function _updateCurrentMarker(d, ts) {
    if (!d.marker) return
    // 2026-06-02: 对象图标(marker)始终显示, 不受 trajectory(线) 图层开关影响; trajectory 仅控制 polyline
    const pos = _currentOutdoorPos(d, ts)
    if (!pos) { d.marker.hide?.(); return }  // indoor 段 → 不渲染 outdoor marker
    d.marker.setPosition(pos)
    d.marker.show?.()
  }

  function clear() {
    for (const [, d] of devices) {
      if (d.playedPoly) map.remove(d.playedPoly)
      if (d.futurePoly) map.remove(d.futurePoly)
      d.stopMarkers?.forEach(s => map.remove(s))
      if (d.marker) map.remove(d.marker)
    }
    devices.clear()
  }

  function destroy() {
    clear()
  }

  return { setTrajectories, setPlaybackProgress, setVisibility, destroy }
}
