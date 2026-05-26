/**
 * smartFollow.js — spec §3.3 切换状态智能跟随.
 *
 * 输入: ModeSwitcher 切换事件 (outdoor ⇆ indoor), 当前 primary 跟踪目标, primary 当前位置.
 * 输出: 调用 map / LocationMapBase 命令式 API (panTo / enterIndoor / exitIndoor / switchFloor).
 *
 * 决策表 (spec §3.3):
 *   切到 indoor + primary 是 indoor 设备  → enterIndoor + switchFloor + panTo(x,y)
 *   切到 indoor + primary 是 outdoor 设备 → 清 primary + 提示 "目标在室外, 已取消跟踪"
 *   切到 outdoor + primary 是 indoor 设备 → exitIndoor + panTo(area center)
 *   切到 outdoor + primary 是 outdoor 设备 → 留 indoor 出去 + panTo(primary lng/lat)
 *   primary === null → 仅切模式, 不动 viewport
 */

export function makeSmartFollow({ baseRef, trackingStore, toast }) {
  /**
   * @param {'outdoor'|'indoor'} targetMode
   * @param {Object|null} primaryPosition  - { device_id, mode, outdoor?, indoor?, area_id? }
   * @param {Array} areas                  - 用于查 area center (indoor → outdoor 回退用)
   */
  async function switchTo(targetMode, primaryPosition, areas) {
    const base = baseRef.value
    if (!base) return

    if (!primaryPosition) {
      // 无跟踪目标, 仅切模式
      if (targetMode === 'outdoor') base.exitIndoor()
      return
    }

    if (targetMode === 'indoor') {
      if (primaryPosition.mode === 'indoor') {
        const area = areas.find(a => a.id === primaryPosition.indoor?.area_id)
        if (area) {
          base.enterIndoor(area)
          // 等图纸加载完再 panTo (LocationMapBase enterIndoor 内部 emit floor:resize 时 indoor 已就绪)
          if (primaryPosition.indoor?.floor_id) {
            base.switchFloor(primaryPosition.indoor.floor_id)
          }
          // panTo 用 indoor 坐标转 px → 由调用方在 RealtimePositioning 内做 (smartFollow 不直接动 DOM)
        }
      } else {
        // primary 在室外, 切 indoor 时清选中
        trackingStore.clear()
        toast?.('目标在室外, 已取消跟踪')
      }
      return
    }

    if (targetMode === 'outdoor') {
      base.exitIndoor()
      if (primaryPosition.mode === 'outdoor' && primaryPosition.outdoor) {
        const map = base.getMapInstance?.()
        map?.panTo([primaryPosition.outdoor.lng, primaryPosition.outdoor.lat])
      } else if (primaryPosition.mode === 'indoor') {
        // 飞到 primary 所属区域 center
        const area = areas.find(a => a.id === primaryPosition.indoor?.area_id)
        const center = area && (area.center_lnglat || [area.center_lng, area.center_lat])
        if (center && Number.isFinite(center[0])) {
          const map = base.getMapInstance?.()
          map?.panTo(center)
        }
      }
    }
  }

  return { switchTo }
}
