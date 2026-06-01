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

// 2026-06-01: 阈值 14→16 (缩小到 16x 及以下即聚合, 减少低 zoom 下可见 marker 数 → 缓解全屏卡顿)
const CLUSTER_ZOOM_THRESHOLD = 16
const GRID_PX = 60

const STATUS_COLOR = { alarm: '#ef4444', offline: '#9ca3af', online: '#10b981' }
const TRACK_COLOR = '#06b6d4'   // 聚焦/跟踪态 cyan

export function createCluster(map) {
  const tracked = []
  let clusterBlobs = []
  let scheduled = false
  // 2026-06-01: 当前聚焦对象的 device_id 数组 (聚合后用于标记"含被跟踪对象"的 blob)
  let focusIds = []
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
    const dispZoom = Math.round(zoom)   // 跟工具栏显示的 "Nx" 一致, 用四舍五入判阈值
    const sig = _membershipSig()
    // 散开态 (显示 zoom > 阈值) 下成员+缩放都没变 → 跳过: marker 已全 show 且位置由 caller setPosition 更新.
    // 聚合态 (显示 zoom <= 阈值) 仍每次重算, 让 cluster blob 跟随 marker 移动 (避免分组陈旧).
    if (sig === lastSig && zoom === lastZoom && dispZoom > CLUSTER_ZOOM_THRESHOLD) return
    lastSig = sig
    lastZoom = zoom

    // 清旧 cluster blobs
    for (const b of clusterBlobs) {
      try { map.remove(b) } catch (_) {}
    }
    clusterBlobs = []

    if (dispZoom > CLUSTER_ZOOM_THRESHOLD) {
      // 散开 (显示 zoom > 16): 所有 markers show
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
        // 2026-06-01: 该 blob 是否含被跟踪对象 → 标记"跟踪中"
        const isTracking = focusIds.length > 0 &&
          group.some(p => focusIds.includes(p.marker.getExtData?.()?.device_id))
        // centroid
        const lng = group.reduce((s, p) => s + p.lng, 0) / group.length
        const lat = group.reduce((s, p) => s + p.lat, 0) / group.length
        const blob = _makeClusterBlob(lng, lat, group.length, worst, isTracking)
        try { map.add(blob) } catch (_) {}
        clusterBlobs.push(blob)
      }
    }
  }

  function _makeClusterBlob(lng, lat, count, status, isTracking = false) {
    const div = document.createElement('div')
    div.className = 'rt-cluster' + (isTracking ? ' rt-cluster--tracking' : '')
    // 跟踪态: cyan 加粗边 + 上方"跟踪中"标签 (内联, blob 是 createElement DOM)
    const borderColor = isTracking ? TRACK_COLOR : (STATUS_COLOR[status] || STATUS_COLOR.online)
    const borderW = isTracking ? 4 : 3
    div.style.cssText = `
      position: relative;
      width: 36px; height: 36px; border-radius: 50%;
      background: rgba(255,255,255,0.95);
      border: ${borderW}px solid ${borderColor};
      display: flex; align-items: center; justify-content: center;
      font-weight: 700; color: #111; font-size: 13px;
      box-shadow: 0 2px 6px rgba(0,0,0,0.2);
    `
    div.textContent = String(count)
    if (isTracking) {
      const tag = document.createElement('div')
      tag.textContent = '跟踪中'
      tag.style.cssText = `
        position: absolute; bottom: calc(100% + 5px); left: 50%; transform: translateX(-50%);
        background: ${TRACK_COLOR}; color: #fff; font-size: 10px; font-weight: 600;
        line-height: 1.4; padding: 1px 7px; border-radius: 7px; white-space: nowrap;
        box-shadow: 0 1px 4px rgba(0,0,0,0.25); pointer-events: none;
      `
      div.appendChild(tag)
    }
    return new window.AMap.Marker({
      position: [lng, lat],
      content: div,
      offset: new window.AMap.Pixel(-18, -18),
      zIndex: 300,
    })
  }

  // 2026-06-01: 父组件在聚焦变化时调用, 更新"跟踪中"标记并强制重算 blob
  function setFocusIds(ids) {
    focusIds = Array.isArray(ids) ? ids.slice() : []
    _scheduleRecompute(true)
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

  return { setMarkers, setFocusIds, destroy, CLUSTER_ZOOM_THRESHOLD }
}
