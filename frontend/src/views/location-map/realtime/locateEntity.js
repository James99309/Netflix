/**
 * locateEntity.js — 一键定位 helper.
 * RTP-PL S2 §9.
 *
 * Outdoor: panTo + halo 3s, 不强制改 zoom.
 * Indoor: 切到 area + floor (经 cinematic transition), indoor halo (markerRenderer.css 共用 class).
 *
 * @param {string} key — 'person:N' / 'device:N'
 * @param {Object} ctx — 父组件注入的运行时:
 *   personnel: Array, devices: Array, positions: Object,
 *   mode: Ref<'outdoor'|'indoor'>, selectedAreaId: Ref<number>, currentFloorId: Ref<number>,
 *   map: () => AMap.Map instance,
 *   onRequestEnterIndoor: (areaId) => Promise<void>,
 *   onRequestExitIndoor: () => Promise<void>,
 *   toast: (msg, ms?) => void,
 */

const HALO_DURATION_MS = 3000

function _parseKey(key) {
  const [kind, id] = String(key).split(':')
  return { kind, id: Number(id) }
}

function _expandDeviceIds(key, personnel, devices) {
  const { kind, id } = _parseKey(key)
  if (kind === 'device') return [id]
  if (kind === 'person') {
    const p = personnel.find(x => x.id === id)
    if (!p) return []
    return (p.active_bindings || [])
      .filter(b => devices.find(d => (d.id === b.device_id || d.device_id === b.device_id) && d.product_type === '对讲机'))
      .map(b => b.device_id)
  }
  return []
}

function _pickPosition(deviceIds, positions) {
  for (const id of deviceIds) {
    const pos = positions[id]
    if (pos && !pos.is_stale) return { deviceId: id, pos }
  }
  // 兜底: 取第一个有位置的 (即使 stale)
  for (const id of deviceIds) {
    const pos = positions[id]
    if (pos) return { deviceId: id, pos }
  }
  return null
}

function _triggerHalo(deviceIds) {
  if (!deviceIds || deviceIds.length === 0) return 0
  // 通用 attr selector: 同时匹配 .rt-marker (outdoor) + .dev-marker (indoor) + 任何带 data-device-id 的 root
  const sel = deviceIds.map(id => `[data-device-id="${id}"]`).join(', ')
  const els = document.querySelectorAll(sel)
  els.forEach(el => el.classList.add('is-locate-halo'))
  setTimeout(() => {
    els.forEach(el => el.classList.remove('is-locate-halo'))
  }, HALO_DURATION_MS)
  return els.length
}

export async function locateEntity(key, ctx) {
  const {
    personnel, devices, positions,
    mode, selectedAreaId, currentFloorId,
    map: mapGetter,
    onRequestEnterIndoor, onRequestExitIndoor,
    toast,
  } = ctx

  const deviceIds = _expandDeviceIds(key, personnel, devices)
  if (deviceIds.length === 0) {
    toast?.('该目标暂无对讲机绑定', 2000)
    return
  }
  const picked = _pickPosition(deviceIds, positions)
  if (!picked) {
    toast?.('该目标暂无位置数据', 2000)
    return
  }
  const { pos } = picked

  if (pos.mode === 'outdoor' && pos.outdoor) {
    // 若当前 indoor, 先 cinematic exit (回 outdoor 才能看到目标)
    if (mode.value === 'indoor') {
      await onRequestExitIndoor()
      // 退出后等一帧让 outdoor markers 重渲染
      await new Promise(r => setTimeout(r, 80))
    }
    // T7.1 用户反馈: 不 panTo 地图 (地图保持当前视野); 仅触发图标 halo 高亮提示
    _triggerHalo(deviceIds)
    return
  }

  if (pos.mode === 'indoor' && pos.indoor) {
    selectedAreaId.value = pos.indoor.area_id
    currentFloorId.value = pos.indoor.floor_id
    if (mode.value !== 'indoor') {
      // 透传目标楼层: 定位进室内要落在目标对象所在楼层, 而非默认基准层
      await onRequestEnterIndoor(pos.indoor.area_id, pos.indoor.floor_id)
    }
    // IndoorViewEmbedded 渲染基于真实 backend devices (不含 mock).
    // mock 对讲机 indoor 时 querySelector 找不到 marker, fallback toast 显示位置.
    setTimeout(() => {
      const found = _triggerHalo(deviceIds)
      if (!found) {
        const area = pos.indoor.area_name || `区域 ${pos.indoor.area_id ?? ''}`
        const floor = pos.indoor.floor_label || (pos.indoor.floor_id != null ? `楼层 ${pos.indoor.floor_id}` : '')
        const x = pos.indoor.x != null ? Number(pos.indoor.x).toFixed(1) : '?'
        const y = pos.indoor.y != null ? Number(pos.indoor.y).toFixed(1) : '?'
        toast?.(`目标位置: ${area}${floor ? ' · ' + floor : ''} (${x}, ${y})m`, 3500)
      }
    }, 400)
    return
  }

  toast?.('该目标位置数据异常', 2000)
}
