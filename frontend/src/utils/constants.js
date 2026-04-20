export const ALARM_LEVELS = [
  { value: 'critical', label: '严重', color: 'var(--danger)',  bg: 'var(--danger-bg)' },
  { value: 'high',     label: '高',   color: '#e07a2e',         bg: 'rgba(224,122,46,0.1)' },
  { value: 'medium',   label: '中',   color: 'var(--warning)',  bg: 'var(--warning-bg)' },
  { value: 'low',      label: '低',   color: '#3b82b6',         bg: 'rgba(59,130,182,0.1)' },
]

export const ALARM_STATUSES = [
  { value: 'pending',    label: '未处理', color: 'var(--danger)' },
  { value: 'processing', label: '处理中', color: '#e07a2e' },
  { value: 'handled',    label: '已处理', color: 'var(--success)' },
]

export const DEVICE_TYPES_FOR_ALARM = [
  { value: 'channel_machine',  label: '信道机' },
  { value: 'proximal_machine', label: '近端机' },
  { value: 'remote_machine',   label: '远端机' },
  { value: 'antenna',          label: '天线' },
  { value: 'walkie_talkie',    label: '对讲机' },
  { value: 'splitter',         label: '分路器' },
  { value: 'duplexer',         label: '双工器' },
  { value: 'combiner',         label: '合路器' },
]

export function alarmLevelLabel(level) {
  return ALARM_LEVELS.find((l) => l.value === level)?.label || level || '—'
}

export function alarmLevelStyle(level) {
  const entry = ALARM_LEVELS.find((l) => l.value === level)
  if (!entry) return {}
  return { color: entry.color, background: entry.bg }
}

export function alarmStatusLabel(status) {
  return ALARM_STATUSES.find((s) => s.value === status)?.label || status || '—'
}

export function alarmStatusColor(status) {
  return ALARM_STATUSES.find((s) => s.value === status)?.color || 'var(--text-3)'
}

export function deviceTypeLabel(type) {
  return DEVICE_TYPES_FOR_ALARM.find((d) => d.value === type)?.label || type || '—'
}
