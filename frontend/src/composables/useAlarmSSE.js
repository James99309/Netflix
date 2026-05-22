/**
 * useAlarmSSE — v0.6 告警中心实时刷新 composable (2026-05-22)
 *
 * 订阅 /api/realtime/stream, 监听所有 alarm.* 事件 (alarm.new / handled / cleared / transition),
 * 触发 300ms debounce 的 onChange 回调让调用方刷新列表与 stats。
 * 断线自动 5s 重连, 切 projectId 自动重连。
 *
 * 用法:
 *   const projectId = computed(() => projectStore.currentProjectId)
 *   const { sseStatus, lastEvent } = useAlarmSSE(projectId, () => {
 *     loadAlarms(); loadStats()
 *   })
 */
import { ref, onUnmounted, watch } from 'vue'

const RETRY_MS = 5000
const DEBOUNCE_MS = 300

export function useAlarmSSE(projectIdRef, onChange) {
  const sseStatus = ref('disconnected')  // disconnected | connecting | connected | error
  const lastEvent = ref(null)

  let es = null
  let retryTimer = null
  let debounceTimer = null

  function fire(evt) {
    lastEvent.value = evt
    if (debounceTimer) clearTimeout(debounceTimer)
    debounceTimer = setTimeout(() => { try { onChange?.(evt) } catch (_) {} }, DEBOUNCE_MS)
  }

  function connect() {
    if (!projectIdRef.value) return
    if (es && es.readyState !== 2 /* CLOSED */) return
    const token = localStorage.getItem('netflex_token')
    if (!token) return
    const url = `/api/realtime/stream?project_id=${projectIdRef.value}&jwt=${encodeURIComponent(token)}`
    sseStatus.value = 'connecting'
    try { es = new EventSource(url) } catch (_) { es = null; sseStatus.value = 'error'; return }
    es.addEventListener('ready', () => { sseStatus.value = 'connected' })
    es.addEventListener('message', (e) => {
      let msg
      try { msg = JSON.parse(e.data) } catch { return }
      const t = msg && msg.type
      if (typeof t === 'string' && t.startsWith('alarm.')) fire(msg)
    })
    es.onerror = () => {
      sseStatus.value = 'error'
      try { es?.close() } catch (_) {}
      es = null
      if (!retryTimer) {
        retryTimer = setTimeout(() => { retryTimer = null; connect() }, RETRY_MS)
      }
    }
  }

  function disconnect() {
    if (retryTimer) { clearTimeout(retryTimer); retryTimer = null }
    if (debounceTimer) { clearTimeout(debounceTimer); debounceTimer = null }
    try { es?.close() } catch (_) {}
    es = null
    sseStatus.value = 'disconnected'
  }

  watch(projectIdRef, (v) => {
    disconnect()
    if (v) connect()
  }, { immediate: true })

  onUnmounted(disconnect)

  return { sseStatus, lastEvent }
}
