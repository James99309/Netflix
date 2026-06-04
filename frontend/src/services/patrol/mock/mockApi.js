// src/services/patrol/mock/mockApi.js
// 镜像未来 /api/patrol/* 端点；带模拟延迟；增删改写 store。不做业务派生模拟。
import { store } from './store'

const delay = (ms = 150) => new Promise(r => setTimeout(r, ms))
async function ok(v) { await delay(); return JSON.parse(JSON.stringify(v)) }

function crud(name) {
  return {
    list: () => ok(store.list(name)),
    get: (id) => ok(store.get(name, id)),
    create: (obj) => ok(store.create(name, obj)),
    update: (id, patch) => ok(store.update(name, id, patch)),
    remove: (id) => ok(store.remove(name, id)),
  }
}

// 简单聚合（纯展示，非实时引擎）
function computeStats() {
  const tasks = store.list('tasks')
  const exceptions = store.list('exceptions')
  const total = tasks.length
  const completed = tasks.filter(t => ['completed','exception'].includes(t.status)).length
  const missed = tasks.filter(t => t.status === 'missed').length
  const byType = {}
  exceptions.forEach(e => { byType[e.type] = (byType[e.type] || 0) + 1 })
  return {
    completion_rate: total ? Math.round((completed / total) * 1000) / 10 : 0,
    total, completed, missed,
    exception_total: exceptions.length,
    exception_handled: exceptions.filter(e => e.status !== 'pending').length,
    exception_by_type: byType,
  }
}

export const mockApi = {
  checkpoints: crud('checkpoints'),
  routes: crud('routes'),
  plans: {
    ...crud('plans'),
    // 手动生成任务：简单插入一条今日 pending 任务（不跑周期/冲突引擎）
    generateTask: async (id) => {
      const p = store.get('plans', id)
      if (!p) return null
      const total = (p.route_ids || []).reduce((n, rid) => {
        const r = store.get('routes', rid); return n + (r ? r.points.length : 0)
      }, 0)
      return ok(store.create('tasks', {
        plan_id: p.id, plan_name: p.name, task_date: new Date().toISOString().slice(0, 10),
        assignee_ids: Object.values(p.route_assign || {}), assignee_names: [],
        time_start: p.time_start, time_end: p.time_end, status: 'pending',
        total_points: total, checked_points: 0, remark: '手动生成',
      }))
    },
  },
  tasks: {
    ...crud('tasks'),
    records: (taskId) => ok(store.list('records').filter(r => r.task_id === taskId)),
  },
  records: crud('records'),
  exceptions: {
    ...crud('exceptions'),
    handle: (id, result, remark) => ok(store.update('exceptions', id, {
      status: result === '待申诉' ? 'pending' : 'handled', handle_result: result,
      handle_remark: remark, handle_time: new Date().toISOString(),
    })),
  },
  settings: { get: () => ok(store.getSettings()), save: (s) => ok(store.saveSettings(s)) },
  stats: { summary: () => ok(computeStats()) },
}
