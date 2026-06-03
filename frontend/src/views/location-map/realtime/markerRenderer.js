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
 *
 * Sprint 2C (2026-05-27): rt-marker CSS 抽到 markerRenderer.css.
 * 2026-06-03: 新增 pin 变体 (室外大头钉: 短垂线 + 名称标题), 与室内图标视觉统一.
 *   opts.pin=true 时加 .rt-marker--pin (短 stem) + 名称标签; 不传则原样 (历史轨迹 marker 不受影响).
 */
import './markerRenderer.css'

function _escape(s) {
  return String(s == null ? '' : s).replace(/[&<>"]/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]
  ))
}

/**
 * 从 icon_asset 生成图标内层 HTML 字符串 (不带外层容器).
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
 * @param {Object} opts.device              - { device_id, name, product_type_id, icon_asset, ... }
 * @param {'online'|'alarm'|'offline'} opts.status
 * @param {boolean} opts.selected           - 是否处于跟踪状态
 * @param {boolean} opts.isPrimary          - 是否 primary follow
 * @param {boolean} opts.stale              - 是否 stale (心跳超时)
 * @param {number}  [opts.iconSize=18]      - 图标区域边长 px
 * @param {boolean} [opts.suppressAlarm=false]
 * @param {boolean} [opts.pin=false]        - true → 室外大头钉变体 (短垂线 + 名称标题)
 * @param {string}  [opts.name='']          - pin 变体下显示的名称标题
 * @returns {HTMLDivElement}
 */
export function createMarkerEl({ device, status, selected, isPrimary, stale, iconSize = 18, suppressAlarm = false, pin = false, name = '' }) {
  const visualStatus = (suppressAlarm && status === 'alarm') ? 'online' : status
  const root = document.createElement('div')
  root.className = 'rt-marker'
  root.dataset.deviceId = String(device.device_id)
  root.dataset.status = visualStatus
  if (selected) root.classList.add('rt-marker--selected')
  if (isPrimary) root.classList.add('rt-marker--primary')
  if (stale) root.classList.add('rt-marker--stale')
  if (pin) root.classList.add('rt-marker--pin')

  // 嵌套结构: 跟踪环 (外) → status 环 (中) → icon (内). pin 变体追加短垂线 + 名称标题.
  let html = `
    <div class="rt-marker__track-ring"></div>
    <div class="rt-marker__status-ring rt-marker__status-ring--${visualStatus}"></div>
    <div class="rt-marker__icon">${_iconAssetHtml(device.icon_asset, iconSize)}</div>
  `
  if (pin) {
    html += `<div class="rt-marker__stem"></div>`
    if (name) html += `<div class="rt-marker__name">${_escape(name)}</div>`
  }
  root.innerHTML = html
  return root
}

/**
 * 增量更新已有 marker 的状态 (避免重建 DOM).
 */
export function updateMarkerEl(el, { status, selected, isPrimary, stale, suppressAlarm = false, name }) {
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
  if (name !== undefined) {
    const nameEl = el.querySelector('.rt-marker__name')
    if (nameEl) nameEl.textContent = name
  }
}

/**
 * 派生 status 从 device 数据 + 告警状态.
 */
export function deriveStatus(device) {
  if (device.alarm_active) return 'alarm'
  if (device.is_alive === false) return 'offline'
  return 'online'
}
