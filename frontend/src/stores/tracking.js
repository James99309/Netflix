/**
 * tracking.js — RTP-PL S2: 复合 key 重构.
 *
 * 复合 key 形如 'person:123' / 'device:456' (跟 favorites 对齐).
 * MAX_TRACKED = 5 (人+独立机 总和).
 *
 * **兼容性**:
 *   - 旧 API 名/签名保留 (track/untrack/toggle/setPrimary/isTracked/isPrimary).
 *   - 旧调用方传 number/数字字符串时, _normalize 自动加 'device:' 前缀 (默认当 device).
 *   - 兼容 getter: trackedIds (Set<number>) / tracked (number[]) / primaryId (number|null).
 *     person key 通过 registerExpandedDeviceIds 注册 device_id 数组派生.
 *
 * Spec: docs/superpowers/specs/2026-05-29-realtime-positioning-personnel-list-redesign.md §7
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const MAX_TRACKED = 5

export function parseKey(key) {
  const s = String(key)
  const [kind, idStr] = s.split(':')
  const id = Number(idStr)
  return { kind, id, key: s }
}

export const useTrackingStore = defineStore('tracking', () => {
  /** @type {import('vue').Ref<Set<string>>} 复合 key 集合 */
  const trackedKeysSet = ref(new Set())
  /** @type {import('vue').Ref<string|null>} */
  const primaryKey = ref(null)
  /** key → device_id 数组的派生映射 (父组件入跟踪时 register) */
  const registeredDeviceIds = ref(new Map())
  const lastFullError = ref(0)

  function _normalize(key) {
    const s = String(key)
    if (!s.includes(':')) return `device:${s}`   // 旧 API 直接传 number → 当 device
    return s
  }

  // ===== 新 API (S2) =====
  const trackedKeys = computed(() => Array.from(trackedKeysSet.value))
  const isTracked = computed(() => (key) => trackedKeysSet.value.has(_normalize(key)))
  const isPrimary = computed(() => (key) => primaryKey.value === _normalize(key))
  const isFull = computed(() => trackedKeysSet.value.size >= MAX_TRACKED)

  // ===== 兼容 getter (给未改造下游) =====
  const trackedIds = computed(() => {
    const out = new Set()
    for (const key of trackedKeysSet.value) {
      const ids = registeredDeviceIds.value.get(key) || []
      for (const id of ids) out.add(id)
      const { kind, id } = parseKey(key)
      if (kind === 'device' && Number.isFinite(id)) out.add(id)
    }
    return out
  })
  const tracked = computed(() => Array.from(trackedIds.value))
  const primaryId = computed(() => {
    if (!primaryKey.value) return null
    const ids = registeredDeviceIds.value.get(primaryKey.value)
    if (ids && ids.length > 0) return ids[0]
    const { kind, id } = parseKey(primaryKey.value)
    return kind === 'device' && Number.isFinite(id) ? id : null
  })

  // ===== mutations =====
  function track(key) {
    key = _normalize(key)
    if (!key || key === 'null:NaN' || key === 'undefined:NaN' || key === 'device:NaN' || key === 'device:undefined') return false
    if (trackedKeysSet.value.has(key)) {
      primaryKey.value = key
      return true
    }
    if (trackedKeysSet.value.size >= MAX_TRACKED) {
      lastFullError.value = Date.now()
      return false
    }
    const next = new Set(trackedKeysSet.value)
    next.add(key)
    trackedKeysSet.value = next
    primaryKey.value = key
    return true
  }
  function untrack(key) {
    key = _normalize(key)
    if (!trackedKeysSet.value.has(key)) return false
    const next = new Set(trackedKeysSet.value)
    next.delete(key)
    trackedKeysSet.value = next
    registeredDeviceIds.value.delete(key)
    if (primaryKey.value === key) {
      primaryKey.value = next.size > 0 ? Array.from(next).pop() : null
    }
    return true
  }
  function toggle(key) {
    const n = _normalize(key)
    if (trackedKeysSet.value.has(n)) return untrack(key)
    return track(key)
  }
  function setPrimary(key) {
    key = _normalize(key)
    if (!trackedKeysSet.value.has(key)) return false
    primaryKey.value = key
    return true
  }
  function clear() {
    trackedKeysSet.value = new Set()
    primaryKey.value = null
    registeredDeviceIds.value = new Map()
  }
  function registerExpandedDeviceIds(key, deviceIds) {
    registeredDeviceIds.value.set(_normalize(key), Array.isArray(deviceIds) ? deviceIds.slice() : [])
  }

  return {
    // 新 API (S2)
    trackedKeysSet, primaryKey, trackedKeys, isTracked, isPrimary, isFull,
    track, untrack, toggle, setPrimary, clear, registerExpandedDeviceIds,
    parseKey,
    // 兼容 getter (给未改造下游)
    trackedIds, tracked, primaryId,
    // 元数据
    MAX_TRACKED, lastFullError,
  }
})
