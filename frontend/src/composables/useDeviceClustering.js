// 5.13: 通用聚合 composable
//   - 输入: items (ref of array) + getPos(item) -> [x, y] (米单位, 室内坐标系)
//           pxPerM (ref, 当前屏幕 px / 1 米)
//           settings (Pinia store / reactive obj, 含 enabled/radiusM/minPxPerM)
//   - 输出: shouldCluster / singles / clusters / itemClusterMap (item.id -> cluster.id, 用于 list 点击反查)
//
//   设备 / 人员 同一套, 各自实例化一次即可
import { computed } from 'vue'

export function useDeviceClustering({ items, pxPerM, settings, getPos, getId }) {
  const _getPos = getPos || ((d) => Array.isArray(d.indoorPos) ? d.indoorPos : [d.indoor_pos_x, d.indoor_pos_y])
  const _getId = getId || ((d) => d.id)

  const shouldCluster = computed(() => {
    if (!settings.enabled) return false
    const pm = pxPerM.value
    return pm > 0 && pm < settings.minPxPerM
  })

  const _grouped = computed(() => {
    const list = items.value || []
    if (!shouldCluster.value) {
      return { singles: list.slice(), clusters: [], itemClusterMap: new Map() }
    }
    const cellSize = settings.radiusM
    const grid = new Map()
    for (const d of list) {
      const p = _getPos(d)
      if (!p || p[0] == null || p[1] == null) continue
      const i = Math.floor(p[0] / cellSize)
      const j = Math.floor(p[1] / cellSize)
      const key = `${i},${j}`
      if (!grid.has(key)) grid.set(key, [])
      grid.get(key).push(d)
    }
    const singles = []
    const clusters = []
    const itemClusterMap = new Map()
    let idx = 0
    for (const [key, arr] of grid.entries()) {
      if (arr.length === 1) {
        singles.push(arr[0])
      } else {
        let sx = 0, sy = 0
        for (const d of arr) {
          const p = _getPos(d)
          sx += p[0]; sy += p[1]
        }
        const cid = `c-${key}`
        clusters.push({
          id: cid,
          cx: sx / arr.length,
          cy: sy / arr.length,
          items: arr,
          count: arr.length,
        })
        for (const d of arr) itemClusterMap.set(_getId(d), cid)
        idx++
      }
    }
    return { singles, clusters, itemClusterMap }
  })

  const singles = computed(() => _grouped.value.singles)
  const clusters = computed(() => _grouped.value.clusters)
  const itemClusterMap = computed(() => _grouped.value.itemClusterMap)

  return { shouldCluster, singles, clusters, itemClusterMap }
}

/**
 * 蜘蛛式展开: 给定一个聚合中心 + 成员列表, 计算每个成员在展开后的偏移 (米单位)
 * 偏移会被加到 cluster.cx/cy 上得到 spread position
 *
 * @param {number} count 成员数
 * @param {number} pxPerM 当前 px/m
 * @param {number} spreadRadiusPx 蛛网半径 (屏幕像素), 默认 70
 * @returns {Array<{dx, dy, angle}>} 每个成员的偏移 (米) + 角度 (rad)
 */
export function spiderfyOffsets(count, pxPerM, spreadRadiusPx = 70) {
  if (count <= 0 || pxPerM <= 0) return []
  const pxToM = 1 / pxPerM
  const offsets = []
  if (count <= 8) {
    // 单圈均分
    const r = spreadRadiusPx * pxToM
    for (let i = 0; i < count; i++) {
      const angle = (i / count) * Math.PI * 2 - Math.PI / 2  // 从顶部开始
      offsets.push({ dx: Math.cos(angle) * r, dy: Math.sin(angle) * r, angle })
    }
  } else {
    // 双圈: 内 1/3 + 外 2/3, 错位避免重叠
    const inner = Math.min(6, Math.floor(count / 3) + 1)
    const outer = count - inner
    const rInner = spreadRadiusPx * 0.55 * pxToM
    const rOuter = spreadRadiusPx * 1.1 * pxToM
    for (let i = 0; i < inner; i++) {
      const angle = (i / inner) * Math.PI * 2 - Math.PI / 2
      offsets.push({ dx: Math.cos(angle) * rInner, dy: Math.sin(angle) * rInner, angle })
    }
    for (let i = 0; i < outer; i++) {
      const angle = (i / outer) * Math.PI * 2 - Math.PI / 2 + Math.PI / outer  // 错半个角
      offsets.push({ dx: Math.cos(angle) * rOuter, dy: Math.sin(angle) * rOuter, angle })
    }
  }
  return offsets
}
