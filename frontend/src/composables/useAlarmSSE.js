/**
 * useAlarmSSE — v0.6 告警中心实时刷新 composable (2026-05-22).
 *
 * @deprecated DDP-S3 (2026-05-27): 新代码用 useRealtimeStream + per-event handler dict.
 * 此 composable 保留 backwards-compat 给 AlarmCenterRealtime/Overview 等老调用方.
 *
 * 内部是 useRealtimeStream 的薄包装:
 * - 任何 alarm.* 事件 (后端目前只发 alarm.new / alarm.transition) → 300ms debounce 后调 onChange
 * - 收到非 alarm.* 事件不触发 onChange (防误响应未来 reactor 事件)
 *
 * 用法 (不变):
 *   const { sseStatus, lastEvent } = useAlarmSSE(projectId, () => { reload() })
 */
import { ref, onUnmounted } from 'vue'
import { useRealtimeStream } from './useRealtimeStream'

const DEBOUNCE_MS = 300

export function useAlarmSSE(projectIdRef, onChange) {
  let debounceTimer = null
  const lastEvent = ref(null)

  const { sseStatus } = useRealtimeStream(projectIdRef, {
    '*': (data, evt) => {
      // 防误响应: 仅 alarm.* 事件触发 onChange (排除未来 reactor 新事件)
      if (!evt.type || !evt.type.startsWith('alarm.')) return
      lastEvent.value = evt
      if (debounceTimer) clearTimeout(debounceTimer)
      debounceTimer = setTimeout(() => {
        try { onChange?.(evt) } catch (_) {}
      }, DEBOUNCE_MS)
    },
  })

  onUnmounted(() => {
    if (debounceTimer) {
      clearTimeout(debounceTimer)
      debounceTimer = null
    }
  })

  return { sseStatus, lastEvent }
}
