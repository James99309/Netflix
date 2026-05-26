/**
 * tracking.js — 实时定位多目标跟踪 store.
 *
 * spec §3.4:
 *   - 多目标 ≤ 5
 *   - primary = 1 个 (默认最新选中, 可手动切)
 *   - 跟踪入口 4 个: 列表 checkbox / marker 单击 (Ctrl 多选) / 抽屉按钮 / 群体视图
 *   - viewport follow primary
 *
 * 拖尾数据由 trailRenderer.js 单独管 (这里不存历史轨迹点, 只存当前跟踪 ID 集).
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const MAX_TRACKED = 5

export const useTrackingStore = defineStore('tracking', () => {
  /** @type {import('vue').Ref<Set<number>>} */
  const trackedIds = ref(new Set())
  /** @type {import('vue').Ref<number|null>} */
  const primaryId = ref(null)
  /** 最近一次满载的错误提示, 给 UI 弹 toast 用 */
  const lastFullError = ref(0)

  const tracked = computed(() => Array.from(trackedIds.value))
  const isTracked = computed(() => (id) => trackedIds.value.has(id))
  const isPrimary = computed(() => (id) => primaryId.value === id)
  const isFull = computed(() => trackedIds.value.size >= MAX_TRACKED)

  function track(id) {
    id = Number(id)
    if (!Number.isFinite(id)) return false
    if (trackedIds.value.has(id)) {
      primaryId.value = id  // 重复点击就切 primary
      return true
    }
    if (trackedIds.value.size >= MAX_TRACKED) {
      lastFullError.value = Date.now()
      return false
    }
    // Set 重新赋值触发 reactivity
    const next = new Set(trackedIds.value)
    next.add(id)
    trackedIds.value = next
    primaryId.value = id
    return true
  }

  function untrack(id) {
    id = Number(id)
    if (!trackedIds.value.has(id)) return false
    const next = new Set(trackedIds.value)
    next.delete(id)
    trackedIds.value = next
    if (primaryId.value === id) {
      primaryId.value = next.size > 0 ? Array.from(next).pop() : null
    }
    return true
  }

  function toggle(id) {
    if (trackedIds.value.has(Number(id))) return untrack(id)
    return track(id)
  }

  function setPrimary(id) {
    id = Number(id)
    if (!trackedIds.value.has(id)) return false
    primaryId.value = id
    return true
  }

  function clear() {
    trackedIds.value = new Set()
    primaryId.value = null
  }

  return {
    trackedIds, primaryId, lastFullError,
    tracked, isTracked, isPrimary, isFull,
    track, untrack, toggle, setPrimary, clear,
    MAX_TRACKED,
  }
})
