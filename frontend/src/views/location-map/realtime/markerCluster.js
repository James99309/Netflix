/**
 * markerCluster.js — 手动实现简易聚合 (替换 AMap.MarkerCluster, 后者在 AMap 2.0 行为不稳定).
 * spec §3.7: zoom < 14 聚合, zoom ≥ 14 散开.
 *
 * 算法:
 *   1. 监听 map zoomend
 *   2. zoom >= CLUSTER_ZOOM_THRESHOLD: 所有 markers show(), 清 cluster blobs
 *   3. zoom < CLUSTER_ZOOM_THRESHOLD: 用 lngLatToContainer 把 markers 投影到屏幕像素, 60px 网格 greedy 分组
 *      - 单成员组: marker show()
 *      - 多成员组: hide 成员 markers + 在 centroid 画 AMap.Marker cluster blob (白底彩环 + 数字)
 *
 * Cluster blob 视觉:
 *   - 36x36 圆, 3px 边
 *   - 边颜色按最严重成员状态: alarm 红 / offline 灰 / online 绿
 *   - 中心粗体数字 = 成员数
 *   - z-index 300 (高于普通 marker 100-200)
 *
 * caller 协议:
 *   - 调用方负责 map.add(marker) 把 markers 添加到地图
 *   - 调用 setMarkers(arr) 注册 markers 给 cluster 接管显示
 *   - 调用 destroy() 时清 listener + cluster blobs (markers 由调用方负责 remove)
 */

const CLUSTER_ZOOM_THRESHOLD = 14
const GRID_PX = 60

const STATUS_COLOR = { alarm: '#ef4444', offline: '#9ca3af', online: '#10b981' }

export function createCluster(map) {
  const tracked = []
  let clusterBlobs = []
  let scheduled = false
  // 2026-06-01 性能: 记录上次重算的"成员签名 + zoom", 仅位置移动 (成员/缩放不变) 时跳过重算.
  // SSE 1Hz 每 tick 都 setMarkers, 但绝大多数 tick 只是位置更新 → 避免每秒 O(n²) 聚合 + blob 增删.
  let lastSig = null
  let lastZoom = null

  function _membershipSig() {
    const ids = tracked.map(m => m.getExtData?.()?.device_id ?? '?')
    ids.sort()
    return ids.join(',')
  }

  function setMarkers(nextMarkers) {
    tracked.length = 0
    tracked.push(...(nextMarkers || []))
    _scheduleRecompute()
  }

  function _scheduleRecompute(force = false) {
    if (force) { lastSig = null; lastZoom = null }
    if (scheduled) return
    scheduled = true
    // 用 requestAnimationFrame 合并多次 setMarkers / zoom 事件
    requestAnimationFrame(() => {
      scheduled = false
      _recompute()
    })
  }

  function _recompute() {
    const zoom = map.getZoom?.() ?? 20
    const sig = _membershipSig()
    // 高 zoom (散开态) 下成员+缩放都没变 → 跳过: marker 已全 show 且位置由 caller setPosition 更新, 无需每 tick 重复 show.
    // 低 zoom (聚合态) 仍每次重算, 让 cluster blob 跟随 marker 移动 (避免分组陈旧).
    if (sig === lastSig && zoom === lastZoom && zoom >= CLUSTER_ZOOM_THRESHOLD) return
    lastSig = sig
    lastZoom = zoom

    // 清旧 cluster blobs
    for (const b of clusterBlobs) {
      try { map.remove(b) } catch (_) {}
    }
    clusterBlobs = []

    if (zoom >= CLUSTER_ZOOM_THRESHOLD) {
      // 高 zoom: 散开, 所有 markers show
      for (const m of tracked) {
        try { m.show?.() } catch (_) {}
      }
      return
    }

    // 低 zoom: 聚合
    // 1. 计算每个 marker 的容器像素坐标
    const pts = tracked.map(m => {
      const pos = m.getPosition?.()
      if (!pos) return null
      try {
        const px = map.lngLatToContainer(pos)
        return { marker: m, x: px.x, y: px.y, lng: pos.getLng?.() ?? pos[0], lat: pos.getLat?.() ?? pos[1] }
      } catch (_) {
        return null
      }
    }).filter(Boolean)

    // 2. greedy 分组: 与已分组的成员之一像素距离 < GRID_PX 即归入
    const groups = []
    const used = new Set()
    for (let i = 0; i < pts.length; i++) {
      if (used.has(i)) continue
      const group = [pts[i]]
      used.add(i)
      for (let j = i + 1; j < pts.length; j++) {
        if (used.has(j)) continue
        const dx = pts[i].x - pts[j].x
        const dy = pts[i].y - pts[j].y
        if (dx * dx + dy * dy < GRID_PX * GRID_PX) {
          group.push(pts[j])
          used.add(j)
        }
      }
      groups.push(group)
    }

    // 3. 渲染: 单点显示 marker, 多点画 cluster blob (隐藏成员 markers)
    for (const group of groups) {
      if (group.length === 1) {
        try { group[0].marker.show?.() } catch (_) {}
      } else {
        for (const p of group) {
          try { p.marker.hide?.() } catch (_) {}
        }
        // 最严重 status
        let worst = 'online'
        for (const p of group) {
          const s = p.marker.getExtData?.()?.status
          if (s === 'alarm') { worst = 'alarm'; break }
          if (s === 'offline' && worst !== 'alarm') worst = 'offline'
        }
        // centroid
        const lng = group.reduce((s, p) => s + p.lng, 0) / group.length
        const lat = group.reduce((s, p) => s + p.lat, 0) / group.length
        const blob = _makeClusterBlob(lng, lat, group.length, worst)
        try { map.add(blob) } catch (_) {}
        clusterBlobs.push(blob)
      }
    }
  }

  function _makeClusterBlob(lng, lat, count, status) {
    const div = document.createElement('div')
    div.className = 'rt-cluster'
    div.style.cssText = `
      width: 36px; height: 36px; border-radius: 50%;
      background: rgba(255,255,255,0.95);
      border: 3px solid ${STATUS_COLOR[status] || STATUS_COLOR.online};
      display: flex; align-items: center; justify-content: center;
      font-weight: 700; color: #111; font-size: 13px;
      box-shadow: 0 2px 6px rgba(0,0,0,0.2);
    `
    div.textContent = String(count)
    return new window.AMap.Marker({
      position: [lng, lat],
      content: div,
      offset: new window.AMap.Pixel(-18, -18),
      zIndex: 300,
    })
  }

  // 监听 zoom 触发重算 (zoomend 包含 zoomchange 完成态)
  const onZoom = () => _scheduleRecompute()
  map.on('zoomend', onZoom)

  function destroy() {
    try { map.off('zoomend', onZoom) } catch (_) {}
    for (const b of clusterBlobs) {
      try { map.remove(b) } catch (_) {}
    }
    clusterBlobs = []
    tracked.length = 0
  }

  return { setMarkers, destroy, CLUSTER_ZOOM_THRESHOLD }
}
