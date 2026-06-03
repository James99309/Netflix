/**
 * 定位 service 工厂 — 按 env 切 HTTP(真实后端) / Mock.
 *
 * 默认走 HTTP 真实后端 (snapshot/stream/trajectory/presence 全已实现)。
 * 离线纯 UI 调试可显式 `VITE_USE_POSITIONS_MOCK=1` 切回 mock (mock.js 保留作 fallback)。
 * 注: 不靠 .env 默认值反转 —— 默认就是 http, 杜绝"静默 mock 假数据"。
 */

import { mockPositionsService } from './mock'
import { httpPositionsService } from './http'

const useMock = import.meta.env.VITE_USE_POSITIONS_MOCK === '1'

export const positionsService = useMock ? mockPositionsService : httpPositionsService

if (typeof window !== 'undefined' && import.meta.env.DEV) {
  window.__positionsService = positionsService
  window.__positionsServiceMode = useMock ? 'mock' : 'http'
}
