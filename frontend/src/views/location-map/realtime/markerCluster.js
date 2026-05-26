/**
 * markerCluster.js — AMap.MarkerCluster 接入.
 * spec §3.7: zoom 自动 cluster. 阈值 14.
 *
 * 重要: AMap.MarkerCluster 是个 plugin, 需 AMap.plugin(['AMap.MarkerCluster'], cb) 加载.
 * caller 必须保证 plugin 已加载 (LocationMapBase 在 onMounted 内可 plugin 一次, 或本模块内部 plugin).
 */

const CLUSTER_ZOOM_THRESHOLD = 14

/**
 * @param {AMap.Map} map
 * @returns { setMarkers, destroy, CLUSTER_ZOOM_THRESHOLD }
 */
export function createCluster(map) {
  let cluster = null
  let markers = []

  function _ensurePlugin(cb) {
    if (window.AMap.MarkerCluster) return cb()
    window.AMap.plugin(['AMap.MarkerCluster'], cb)
  }

  function setMarkers(nextMarkers) {
    markers = nextMarkers || []
    _ensurePlugin(() => {
      if (cluster) {
        cluster.setMarkers(markers)
      } else {
        cluster = new window.AMap.MarkerCluster(map, markers, {
          gridSize: 60,
          maxZoom: CLUSTER_ZOOM_THRESHOLD - 1,
          renderClusterMarker: _renderCluster,
        })
      }
    })
  }

  function _renderCluster(context) {
    const count = context.count
    const clusterData = context.clusterData || []
    // 找最严重的 status
    let worst = 'online'
    for (const m of clusterData) {
      const s = m?._extData?.status
      if (s === 'alarm') { worst = 'alarm'; break }
      if (s === 'offline' && worst !== 'alarm') worst = 'offline'
    }
    const colorMap = { alarm: '#ef4444', offline: '#9ca3af', online: '#10b981' }
    const div = document.createElement('div')
    div.className = 'rt-cluster'
    div.style.cssText = `
      width: 36px; height: 36px; border-radius: 50%;
      background: rgba(255,255,255,0.95);
      border: 3px solid ${colorMap[worst]};
      display: flex; align-items: center; justify-content: center;
      font-weight: 700; color: #111; font-size: 13px;
      box-shadow: 0 2px 6px rgba(0,0,0,0.2);
    `
    div.textContent = String(count)
    context.marker.setContent(div)
    context.marker.setOffset(new window.AMap.Pixel(-18, -18))
  }

  function destroy() {
    if (cluster) {
      cluster.setMap?.(null)
      cluster = null
    }
    markers = []
  }

  return { setMarkers, destroy, CLUSTER_ZOOM_THRESHOLD }
}
