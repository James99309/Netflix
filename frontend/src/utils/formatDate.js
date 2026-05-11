// Sprint -1 (2026-05-10): rewritten to use project timezone instead of browser timezone.
// DB stores UTC; UI displays project timezone (default 'Asia/Shanghai').
// Project timezone is set once at app boot via setProjectTimezone(tz) — see main.js.

import dayjs from 'dayjs'
import utcPlugin from 'dayjs/plugin/utc'
import timezonePlugin from 'dayjs/plugin/timezone'

dayjs.extend(utcPlugin)
dayjs.extend(timezonePlugin)

let PROJECT_TZ = 'Asia/Shanghai'

export function setProjectTimezone(tz) {
  if (tz && typeof tz === 'string') {
    PROJECT_TZ = tz
  }
}

export function getProjectTimezone() {
  return PROJECT_TZ
}

const DEFAULT_FMT = 'YYYY-MM-DD HH:mm:ss'

/**
 * Format an ISO datetime string in the project timezone.
 * Behavior change (Sprint -1): previously used browser tz; now uses project tz.
 */
export function formatDate(iso, fmt = DEFAULT_FMT) {
  if (!iso) return '—'
  const d = dayjs.utc(iso).tz(PROJECT_TZ)
  if (!d.isValid()) return '—'
  return d.format(fmt)
}

/** Alias kept for clarity at call sites that want to be explicit. */
export const formatProjectTime = formatDate

/**
 * Relative time ("5 分钟前"). Uses project timezone for the fallback absolute format.
 */
export function formatRelative(iso) {
  if (!iso) return '—'
  const d = dayjs.utc(iso).tz(PROJECT_TZ)
  if (!d.isValid()) return '—'

  const diffMs = Date.now() - d.valueOf()
  const sec = Math.floor(diffMs / 1000)

  if (sec < 0) return d.format('YYYY-MM-DD HH:mm')
  if (sec < 60) return '刚刚'
  if (sec < 3600) return `${Math.floor(sec / 60)} 分钟前`
  if (sec < 86400) return `${Math.floor(sec / 3600)} 小时前`
  if (sec < 86400 * 7) return `${Math.floor(sec / 86400)} 天前`
  return d.format('YYYY-MM-DD')
}
