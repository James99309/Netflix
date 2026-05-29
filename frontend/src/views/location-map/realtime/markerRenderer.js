/**
 * markerRenderer.js — 实时定位 marker DOM 工厂.
 *
 * 输入: device 元数据 + 实时位置 + 选中态. 输出: DOM 节点 (caller 决定如何挂载).
 * 视觉规范: spec §3.3 (icon + 状态环 + 跟踪环 + primary 内描边).
 *
 * 不做的事:
 *   - 不接触 AMap (caller 包成 AMap.Marker 或自行定位)
 *   - 不管定位逻辑 (caller 给好 x/y 或 lnglat)
 *   - 不持有跟踪态 (caller 传 selected/isPrimary boolean)
 *
 * 图标体系说明:
 *   设备图标来自 device.icon_asset (由 devices API 从 product_type.icon_asset 派生).
 *   icon_asset.file_url 可以是:
 *     - 图片 URL (png/svg/jpg) → <img> 渲染
 *     - 'emoji:X'            → emoji 字符渲染
 *   无 icon_asset 时降级渲染 "?" 占位.
 *   (同 IconAssetThumb.vue 逻辑, 但此处输出纯 HTML 字符串以兼容 AMap.Marker content DOM).
 *
 * Sprint 2C (2026-05-27): rt-marker CSS 从 RealtimePositioning.vue 抽到 markerRenderer.css 独立文件 +
 * 本 js 顶部 import — 让历史轨迹复用时 fresh load 也能正确显示 (而不依赖 RealtimePositioning.vue 先 mount).
 */
import './markerRenderer.css'

/**
 * 从 icon_asset 生成图标内层 HTML 字符串 (不带外层容器).
 * @param {Object|null} iconAsset  - { file_url, file_format, display_color, ... }
 * @param {number} size            - 图标区域边长 px
 * @returns {string}               - HTML 片段
 */
function _iconAssetHtml(iconAsset, size) {
  if (!iconAsset) {
    return `<span class="rt-marker__icon-placeholder">?</span>`
  }
  const url = iconAsset.file_url || ''
  if (iconAsset.file_format === 'emoji' || url.startsWith('emoji:')) {
    const char = url.startsWith('emoji:') ? url.substring(6) : url
    const emojiPx = Math.round(size * 0.65)
    return `<span class="rt-marker__icon-emoji" style="font-size:${emojiPx}px;line-height:1;">${char}</span>`
  }
  if (url) {
    const imgPx = Math.round(size * 0.78)
    return `<img class="rt-marker__icon-img" src="${url}" width="${imgPx}" height="${imgPx}" alt="" />`
  }
  return `<span class="rt-marker__icon-placeholder">?</span>`
}

/**
 * @param {Object} opts
 * @param {Object} opts.device              - { device_id, name, product_type_id, icon_asset, is_alive, alarm_active, ... }
 * @param {'online'|'alarm'|'offline'} opts.status
 * @param {boolean} opts.selected           - 是否处于跟踪状态
 * @param {boolean} opts.isPrimary          - 是否 primary follow
 * @param {boolean} opts.stale              - 是否 stale (心跳超时)
 * @param {number}  [opts.iconSize=18]      - 图标区域边长 px
 * @param {boolean} [opts.suppressAlarm=false] - T9: 当 true 时将 alarm 状态视为 online (RealtimePositioning 用)
 * @returns {HTMLDivElement}
 */
export function createMarkerEl({ device, status, selected, isPrimary, stale, iconSize = 18, suppressAlarm = false }) {
  const visualStatus = (suppressAlarm && status === 'alarm') ? 'online' : status
  const root = document.createElement('div')
  root.className = 'rt-marker'
  root.dataset.deviceId = String(device.device_id)
  root.dataset.status = visualStatus
  if (selected) root.classList.add('rt-marker--selected')
  if (isPrimary) root.classList.add('rt-marker--primary')
  if (stale) root.classList.add('rt-marker--stale')

  // 嵌套结构: 跟踪环 (外) → status 环 (中) → icon (内)
  // CSS 在 RealtimePositioning.vue 内统一定义 (style not scoped 部分, 见 Task 11)
  root.innerHTML = `
    <div class="rt-marker__track-ring"></div>
    <div class="rt-marker__status-ring rt-marker__status-ring--${visualStatus}"></div>
    <div class="rt-marker__icon">${_iconAssetHtml(device.icon_asset, iconSize)}</div>
  `
  return root
}

/**
 * 增量更新已有 marker 的状态 (避免重建 DOM).
 * @param {boolean} [suppressAlarm=false] - T9: 当 true 时将 alarm 状态视为 online (RealtimePositioning 用)
 */
export function updateMarkerEl(el, { status, selected, isPrimary, stale, suppressAlarm = false }) {
  if (!el) return
  const visualStatus = (suppressAlarm && status === 'alarm') ? 'online' : status
  el.dataset.status = visualStatus
  el.classList.toggle('rt-marker--selected', !!selected)
  el.classList.toggle('rt-marker--primary', !!isPrimary)
  el.classList.toggle('rt-marker--stale', !!stale)
  const ring = el.querySelector('.rt-marker__status-ring')
  if (ring) {
    ring.className = `rt-marker__status-ring rt-marker__status-ring--${visualStatus}`
  }
}

/**
 * 派生 status 从 device 数据 + 告警状态.
 * 规则 (spec §3.3 + memory feedback_business_layering_principle):
 *   - device.alarm_active (含 affects_health 的非 suppressed 告警) → 'alarm'
 *   - device.is_alive === false → 'offline'
 *   - 否则 'online'
 *
 * 注意: 静态设备 (信标点) 不进 RealtimePositioning markers (spec §5.4), caller 应先过滤.
 */
export function deriveStatus(device) {
  if (device.alarm_active) return 'alarm'
  if (device.is_alive === false) return 'offline'
  return 'online'
}
