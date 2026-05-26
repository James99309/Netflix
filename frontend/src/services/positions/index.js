/**
 * 定位 service 工厂 — 按 env 切 Mock / HTTP 实现.
 *
 * Sprint 0 默认 Mock (后端未落地). 阶段 2 后端 Mock 推流器落地后, 设置
 *   VITE_USE_POSITIONS_MOCK=0 切到 HTTP 实现.
 */

import { mockPositionsService } from './mock'
import { httpPositionsService } from './http'

const useMock = import.meta.env.VITE_USE_POSITIONS_MOCK !== '0'

export const positionsService = useMock ? mockPositionsService : httpPositionsService

if (typeof window !== 'undefined' && import.meta.env.DEV) {
  window.__positionsService = positionsService
  window.__positionsServiceMode = useMock ? 'mock' : 'http'
}
