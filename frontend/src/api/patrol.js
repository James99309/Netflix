// src/api/patrol.js
// 巡更数据门面：本阶段 USE_MOCK=true 走前端 mock；后端就绪后置 false 接 realApi。
import { mockApi } from '../services/patrol/mock/mockApi'

const USE_MOCK = true
// const realApi = { ... }  // 后端阶段补：映射到 /api/patrol/* 真实接口
export const patrolApi = USE_MOCK ? mockApi : /* realApi */ mockApi
