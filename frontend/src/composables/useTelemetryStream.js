// useTelemetryStream.js (Sprint S4-3, 2026-05-23)
// 设备中心 / 实时看板 — SSE 1Hz 推送 composable
//
// 管理一条 /api/telemetry/stream EventSource:
//  - 输入 subsRef: Ref<Array<{ d: number, m: string }>>
//  - 订阅集变化 → 关旧 SSE, 重开新 URL (后端不维持 mutation)
//  - 输出 lastFrame: Ref<{ ts, values: [{d, m, v, color, stale}] }>
//  - 输出 status: Ref<'idle' | 'connecting' | 'open' | 'error'>
//  - 页面 visibilitychange hidden 持续 30s → 自动断, 切回 → 自动重连
//
// 浏览器 EventSource 不支持自定义 header, JWT 走 query: ?token=<JWT>
import { ref, watch, onBeforeUnmount } from 'vue'

const HIDDEN_CLOSE_DELAY_MS = 30000

export function useTelemetryStream(subsRef) {
  const lastFrame = ref(null)
  const status = ref('idle')
  let es = null
  let hiddenTimer = null
  let visListener = null
  let lastSubsStr = ''

  function _subsToParam(subs) {
    return (subs || []).map(s => `${s.d}:${s.m}`).join(',')
  }

  function connect() {
    const subs = subsRef.value || []
    const subsStr = _subsToParam(subs)
    if (!subsStr) { _close(); lastSubsStr = ''; return }
    if (es && lastSubsStr === subsStr) return  // 订阅集未变 - 不重连
    _close()
    const token = localStorage.getItem('netflex_token')
    if (!token) { status.value = 'error'; return }
    const url = `/api/telemetry/stream?subs=${encodeURIComponent(subsStr)}&token=${encodeURIComponent(token)}`
    status.value = 'connecting'
    lastSubsStr = subsStr
    try {
      es = new EventSource(url)
    } catch (e) {
      status.value = 'error'
      return
    }
    es.addEventListener('hello', () => { status.value = 'open' })
    es.addEventListener('tick', (ev) => {
      try { lastFrame.value = JSON.parse(ev.data) } catch { /* ignore parse */ }
    })
    es.onerror = () => {
      // EventSource 会自动重连 (浏览器原生), 不主动 close
      // 但若长时间无响应, 标 error 给 UI 提示
      status.value = 'error'
    }
  }

  function _close() {
    if (es) {
      try { es.close() } catch {}
      es = null
    }
    status.value = 'idle'
  }

  function _onVisChange() {
    if (document.hidden) {
      if (hiddenTimer) clearTimeout(hiddenTimer)
      hiddenTimer = setTimeout(() => {
        if (document.hidden) _close()
      }, HIDDEN_CLOSE_DELAY_MS)
    } else {
      if (hiddenTimer) { clearTimeout(hiddenTimer); hiddenTimer = null }
      // 切回前台 + 当前 idle/error → 重连
      if (status.value !== 'open' && status.value !== 'connecting') {
        connect()
      }
    }
  }

  visListener = _onVisChange
  document.addEventListener('visibilitychange', visListener)

  // subs 变化 → 重连
  watch(subsRef, () => connect(), { immediate: true, deep: true })

  onBeforeUnmount(() => {
    if (hiddenTimer) clearTimeout(hiddenTimer)
    if (visListener) document.removeEventListener('visibilitychange', visListener)
    _close()
  })

  return { lastFrame, status, close: _close, reconnect: connect }
}
