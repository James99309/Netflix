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

const SEG_SIZE = 8  // 每段 N 个点 (越小色块越细致 / 性能越差)

export function createTrajectoryRenderer(map) {
  /** @type {Map<number, {color, points, polylines, stops, marker, stopMarkers}>} */
  const devices = new globalThis.Map()
  let currentPlaybackTs = 0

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
    const polylines = _buildPolylines(t.points, t.color)
    polylines.forEach(p => map.add(p))
    const stopMarkers = _buildStopMarkers(t.stops || [])
    stopMarkers.forEach(s => map.add(s))
    const marker = _buildCurrentMarker(t._device, t.color)
    if (marker) map.add(marker)
    devices.set(deviceId, { ...t, polylines, stopMarkers, marker })
  }

  /**
   * 按时间切片切成 N 段 polyline. 每段一个 AMap.Polyline.
   * indoor 段跳过 (Sprint 2A).
   */
  function _buildPolylines(points, color) {
    const segments = []
    const outdoorOnly = points.filter(p => p.mode === 'outdoor' && p.outdoor)
    for (let i = 0; i < outdoorOnly.length; i += SEG_SIZE) {
      const segPoints = outdoorOnly.slice(i, Math.min(i + SEG_SIZE + 1, outdoorOnly.length))  // 多 1 个点保段间连续
      if (segPoints.length < 2) break
      const path = segPoints.map(p => [p.outdoor.lng, p.outdoor.lat])
      const startTs = new Date(segPoints[0].ts).getTime()
      const endTs = new Date(segPoints[segPoints.length - 1].ts).getTime()
      const poly = new window.AMap.Polyline({
        path,
        strokeColor: color,
        strokeWeight: 4,
        strokeOpacity: 0.3,        // 默认未播
        strokeStyle: 'dashed',
        zIndex: 80,
        extData: { startTs, endTs },
      })
      segments.push(poly)
    }
    return segments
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
    const el = createMarkerEl({ device, status: 'online', selected: true, isPrimary: true, stale: false })
    // 覆盖 status ring + track ring 颜色为 device.color
    const sr = el.querySelector('.rt-marker__status-ring')
    const tr = el.querySelector('.rt-marker__track-ring')
    if (sr) sr.style.borderColor = color
    if (tr) { tr.style.borderColor = color; tr.style.boxShadow = `inset 0 0 0 2px #fff` }
    return new window.AMap.Marker({
      position: [0, 0],  // 占位, setPlaybackProgress 内更新
      content: el,
      offset: new window.AMap.Pixel(-14, -28),
      zIndex: 200,
      extData: { device_id: device.device_id, color },
    })
  }

  /**
   * 按 currentTs 调整: 每条 polyline 的 opacity/style + 当前 marker 位置.
   */
  function setPlaybackProgress(playbackTs) {
    currentPlaybackTs = playbackTs
    for (const [, d] of devices) {
      // polyline opacity
      for (const poly of d.polylines) {
        const ext = poly.getExtData()
        if (ext.endTs <= playbackTs) {
          poly.setOptions({ strokeOpacity: 1.0, strokeStyle: 'solid' })
        } else if (ext.startTs >= playbackTs) {
          poly.setOptions({ strokeOpacity: 0.3, strokeStyle: 'dashed' })
        } else {
          // 段内插值 — 简化: 整段实线显示, 不分割
          poly.setOptions({ strokeOpacity: 0.8, strokeStyle: 'solid' })
        }
      }
      // 当前 marker 位置插值
      _updateCurrentMarker(d, playbackTs)
    }
  }

  function _updateCurrentMarker(d, ts) {
    if (!d.marker || !d.points || !d.points.length) return
    // 找最近的两个 outdoor 点夹住 ts (indoor 段 hide)
    const points = d.points
    let prev = null, next = null
    for (let i = 0; i < points.length; i++) {
      const pTs = new Date(points[i].ts).getTime()
      if (pTs <= ts) prev = points[i]
      else { next = points[i]; break }
    }
    if (!prev) {
      d.marker.hide?.()
      return
    }
    if (prev.mode !== 'outdoor') {
      // indoor 段 → Sprint 2A 不渲染
      d.marker.hide?.()
      return
    }
    let position
    if (next && next.mode === 'outdoor') {
      const t1 = new Date(prev.ts).getTime(), t2 = new Date(next.ts).getTime()
      const r = t2 > t1 ? (ts - t1) / (t2 - t1) : 0
      position = [
        prev.outdoor.lng + (next.outdoor.lng - prev.outdoor.lng) * r,
        prev.outdoor.lat + (next.outdoor.lat - prev.outdoor.lat) * r,
      ]
    } else {
      position = [prev.outdoor.lng, prev.outdoor.lat]
    }
    d.marker.setPosition(position)
    d.marker.show?.()
  }

  function clear() {
    for (const [, d] of devices) {
      d.polylines?.forEach(p => map.remove(p))
      d.stopMarkers?.forEach(s => map.remove(s))
      if (d.marker) map.remove(d.marker)
    }
    devices.clear()
  }

  function destroy() {
    clear()
  }

  return { setTrajectories, setPlaybackProgress, destroy }
}
