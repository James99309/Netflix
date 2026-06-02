/**
 * useRealtimeStream (DDP-S3, 2026-05-27) — 统一 SSE 业务事件订阅 composable.
 *
 * 订阅 /api/realtime/stream, 按事件名分发到 handler.
 *
 * 用法:
 *   import { useRealtimeStream } from '../composables/useRealtimeStream'
 *   const projectId = computed(() => projectStore.currentProjectId)
 *   const { sseStatus, lastEvent } = useRealtimeStream(projectId, {
 *     'alarm.new':        (data, evt) => { reloadX() },
 *     'alarm.transition': (data, evt) => { reloadY() },
 *     '*':                (data, evt) => { fallback() },  // 可选兜底
 *   })
 *
 * 行为:
 * - handler dict 按事件名分发; 没匹配且没 '*' → 调 console.warn (开发期暴露漂移)
 * - 收到不在 KNOWN_EVENTS 的事件名 → console.warn + 仍调 '*' (若有)
 * - 5s 重连, 15s 心跳 (后端发送)
 * - projectIdRef 变化自动重连
 * - 组件卸载自动 close
 *
 * Spec: ~/.claude/plans/2026-05-27-ddp-sprint3-sse-bus-spec.md §3.3
 */
import { ref, onUnmounted, watch } from 'vue'

const RETRY_MS = 5000

// ★ 跟后端 app/services/event_registry.py EVENT_REGISTRY keys 双侧白名单.
// Sprint 4 reactor 加新事件时, 两侧必须同步更新.
const KNOWN_EVENTS = new Set(['alarm.new', 'alarm.transition', 'position_update', 'position_lost'])


export function useRealtimeStream(projectIdRef, handlers = {}) {
  const sseStatus = ref('disconnected')  // disconnected | connecting | connected | error
  const lastEvent = ref(null)

  let es = null
  let retryTimer = null

  function dispatch(evt) {
    lastEvent.value = evt

    if (!KNOWN_EVENTS.has(evt.type)) {
      console.warn(`[useRealtimeStream] unknown event "${evt.type}" — registry drift?`, evt)
    }

    const fn = handlers[evt.type] || handlers['*']
    if (fn) {
      try {
        fn(evt.data, evt)
      } catch (e) {
        console.error('[useRealtimeStream] handler error', e)
      }
    }
  }

  function connect() {
    if (!projectIdRef.value) return
    if (es && es.readyState !== 2 /* CLOSED */) return

    const token = localStorage.getItem('netflex_token')
    if (!token) return

    const url = `/api/realtime/stream?project_id=${projectIdRef.value}&jwt=${encodeURIComponent(token)}`
    sseStatus.value = 'connecting'

    try {
      es = new EventSource(url)
    } catch (_) {
      es = null
      sseStatus.value = 'error'
      return
    }

    es.addEventListener('ready', () => {
      sseStatus.value = 'connected'
    })

    es.addEventListener('message', (e) => {
      try {
        const msg = JSON.parse(e.data)
        if (msg && msg.type) dispatch(msg)
      } catch (_) {
        // ignore bad payload
      }
    })

    es.addEventListener('error', () => {
      sseStatus.value = 'error'
      if (es) {
        es.close()
        es = null
      }
      if (retryTimer) clearTimeout(retryTimer)
      retryTimer = setTimeout(connect, RETRY_MS)
    })
  }

  function disconnect() {
    if (retryTimer) {
      clearTimeout(retryTimer)
      retryTimer = null
    }
    if (es) {
      es.close()
      es = null
    }
    sseStatus.value = 'disconnected'
  }

  watch(projectIdRef, (newId, oldId) => {
    if (newId !== oldId) {
      disconnect()
      if (newId) connect()
    }
  }, { immediate: true })

  onUnmounted(disconnect)

  return { sseStatus, lastEvent }
}
