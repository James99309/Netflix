/**
 * markerRenderer.js — 实时定位 marker DOM 工厂.
 *
 * 非 pin (历史轨迹): 圆形 icon + 状态环 (rt-marker__*).
 * pin (室外实时): 大头钉, 与室内 dev-pin **完全一致** (32×32 圆角帽 + 颜色边框 + 姓名首字 + 名称标签 + 光晕),
 *   仅垂线较短. 复用 markerRenderer.css 全局样式 (室外 AMap content DOM 不被 scoped 命中).
 */
import './markerRenderer.css'

function _escape(s) {
  return String(s == null ? '' : s).replace(/[&<>"]/g, (c) => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]
  ))
}

function _iconAssetHtml(iconAsset, size) {
  if (!iconAsset) return `<span class="rt-marker__icon-placeholder">?</span>`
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
 * @param {Object} opts.device / opts.status / opts.selected / opts.isPrimary / opts.stale
 * @param {boolean} [opts.pin] - 室外大头钉 (与室内一致); 否则圆形 (历史)
 * @param {string}  [opts.name] / [opts.initial] / {boolean} [opts.isPerson]
 */
export function createMarkerEl({ device, status, selected, isPrimary, stale, iconSize = 18, suppressAlarm = false, pin = false, name = '', initial = '', isPerson = false }) {
  const visualStatus = (suppressAlarm && status === 'alarm') ? 'online' : status
  const root = document.createElement('div')
  root.className = 'rt-marker'
  root.dataset.deviceId = String(device.device_id)
  root.dataset.status = visualStatus
  if (selected) root.classList.add('rt-marker--selected')
  if (isPrimary) root.classList.add('rt-marker--primary')
  if (stale) root.classList.add('rt-marker--stale')

  if (pin) {
    root.classList.add('rt-marker--pin')
    if (isPerson) root.classList.add('rt-marker--person')
    // label/name 元素恒存在 (即使初始为空), 让 updateMarkerEl 能在 personnel 异步加载后回填 (修时序 bug)
    root.innerHTML = `
      <div class="rt-pin-glow"></div>
      <div class="rt-pin-line"></div>
      <div class="rt-pin-cap"><span class="rt-pin-label">${_escape(initial)}</span></div>
      <div class="rt-pin-name">${_escape(name)}</div>
    `
    return root
  }

  root.innerHTML = `
    <div class="rt-marker__track-ring"></div>
    <div class="rt-marker__status-ring rt-marker__status-ring--${visualStatus}"></div>
    <div class="rt-marker__icon">${_iconAssetHtml(device.icon_asset, iconSize)}</div>
  `
  return root
}

export function updateMarkerEl(el, { status, selected, isPrimary, stale, suppressAlarm = false, name, initial, isPerson }) {
  if (!el) return
  const visualStatus = (suppressAlarm && status === 'alarm') ? 'online' : status
  el.dataset.status = visualStatus
  el.classList.toggle('rt-marker--selected', !!selected)
  el.classList.toggle('rt-marker--primary', !!isPrimary)
  el.classList.toggle('rt-marker--stale', !!stale)
  if (isPerson !== undefined) el.classList.toggle('rt-marker--person', !!isPerson)
  // 圆形结构 (历史) 状态环
  const ring = el.querySelector('.rt-marker__status-ring')
  if (ring) ring.className = `rt-marker__status-ring rt-marker__status-ring--${visualStatus}`
  // pin 结构 (室外): 名字 + 首字 回填 (personnel 异步加载后下一帧即更新)
  if (name !== undefined) {
    const nameEl = el.querySelector('.rt-pin-name')
    if (nameEl && nameEl.textContent !== name) nameEl.textContent = name
  }
  if (initial !== undefined) {
    const labelEl = el.querySelector('.rt-pin-label')
    if (labelEl && labelEl.textContent !== initial) labelEl.textContent = initial
  }
}

export function deriveStatus(device) {
  if (device.alarm_active) return 'alarm'
  if (device.is_alive === false) return 'offline'
  return 'online'
}
