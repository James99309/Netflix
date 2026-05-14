// 网关运行状态判定 — 列表 / 详情共用, 保证视觉一致
//
// 状态枚举:
//   online           在线 (age < unstable_threshold_sec)
//   unstable         网络不稳 (unstable ≤ age < offline)
//   offline          离线 (offline ≤ age < long_offline)
//   offline_long     长时间离线 (age ≥ long_offline)
//   unactivated      未激活 (从未上报心跳)
//   pending_pairing  等待配对 (有未兑换配对码; 仅详情页有该上下文)

function parseTimeUtc(s) {
  if (!s) return null
  const hasTz = /[zZ]|[+-]\d{2}:?\d{2}$/.test(s)
  return new Date(hasTz ? s : s + 'Z')
}

const LABEL = {
  online: '在线',
  unstable: '网络不稳',
  offline: '离线',
  offline_long: '长时间离线',
  unactivated: '未激活',
  pending_pairing: '等待配对',
}

const CLASS = {
  online: 'ok',
  unstable: 'warn',
  offline: 'warn2',
  offline_long: 'err',
  unactivated: 'muted',
  pending_pairing: 'warn',
}

export function gatewayRuntimeStatus(lastUsedAt, thresholds, opts = {}, nowMs = Date.now()) {
  if (opts.pendingPairing) return 'pending_pairing'
  const d = parseTimeUtc(lastUsedAt)
  if (!d) return 'unactivated'
  const ageSec = Math.floor((nowMs - d.getTime()) / 1000)
  if (ageSec < thresholds.unstable_threshold_sec) return 'online'
  if (ageSec < thresholds.offline_threshold_sec) return 'unstable'
  if (ageSec < thresholds.long_offline_threshold_sec) return 'offline'
  return 'offline_long'
}

export function gatewayStatusLabel(s) { return LABEL[s] || s }
export function gatewayStatusClass(s) { return CLASS[s] || 'muted' }
