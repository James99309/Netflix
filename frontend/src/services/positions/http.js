/**
 * 定位 service HTTP 实现 — 调用真实后端 API.
 * 默认实现 (positions/index.js 默认走 http; VITE_USE_POSITIONS_MOCK=1 才回 mock)。
 */

import { api } from '../../api'

async function getPosition(deviceId) {
  return api.get(`/api/devices/${deviceId}/position`)
}

async function getSnapshot(projectId, params = {}) {
  const qs = new URLSearchParams(params).toString()
  const suffix = qs ? `?${qs}` : ''
  return api.get(`/api/projects/${projectId}/positions/snapshot${suffix}`)
}

function streamPositions(projectId, { onUpdate, onLost, onError } = {}) {
  const token = localStorage.getItem('netflex_token')
  // EventSource 不支持自定义 header, 用 query 参数传 token (后端 SSE 路由要适配)
  const url = `/api/projects/${projectId}/positions/stream?token=${encodeURIComponent(token || '')}`
  const es = new EventSource(url)

  es.addEventListener('position_update', (ev) => {
    try { onUpdate?.(JSON.parse(ev.data)) } catch (err) { onError?.(err) }
  })
  es.addEventListener('position_lost', (ev) => {
    try { onLost?.(JSON.parse(ev.data)) } catch (err) { onError?.(err) }
  })
  es.onerror = (err) => { onError?.(err) }

  return {
    close() { es.close() },
  }
}

async function getTrajectory(deviceId, params = {}) {
  const qs = new URLSearchParams(params).toString()
  return api.get(`/api/devices/${deviceId}/trajectory?${qs}`)
}

async function getTrajectoriesBatch(projectId, deviceIds, params = {}) {
  const ids = (deviceIds || []).join(',')
  const qs = new URLSearchParams({ device_ids: ids, ...params }).toString()
  const resp = await api.get(`/api/projects/${projectId}/trajectories/batch?${qs}`)
  // 后端返回 { trajectories: [...] }; 消费方 (HistoryTrajectory.vue) 期望 mock 契约 { start, end, results }
  return { start: params.start, end: params.end, results: resp?.trajectories || [] }
}

async function getProjectStats(projectId) {
  return api.get(`/api/projects/${projectId}/positions/stats`)
}

async function getProjectPresence(projectId) {
  return api.get(`/api/projects/${projectId}/positions/presence`)
}

export const httpPositionsService = {
  getPosition,
  getSnapshot,
  streamPositions,
  getTrajectory,
  getTrajectoriesBatch,
  getProjectStats,
  getProjectPresence,   // RTP 定位分布
}
