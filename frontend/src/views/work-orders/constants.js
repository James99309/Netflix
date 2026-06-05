// frontend/src/views/work-orders/constants.js
// 服务工单即时派发 — 状态/动作枚举单一真相源（spec §3）
// 工单单一共享状态
export const STATUS = {
  DISPATCHED: 'dispatched',
  IN_PROGRESS: 'in_progress',
  PAUSED: 'paused',
  COMPLETED: 'completed',
  CANCELLED: 'cancelled',
}
export const STATUS_LABEL = {
  dispatched: '已派发', in_progress: '执行中', paused: '已暂停',
  completed: '已完成', cancelled: '已取消',
}
export const STATUS_COLOR = {
  dispatched: '#3b82f6', in_progress: '#06b6d4', paused: '#f59e0b',
  completed: '#22c55e', cancelled: '#9ca3af',
}
// 事件动作
export const ACTION = {
  DISPATCHED: 'dispatched', DELIVERED: 'delivered', READ: 'read',
  START: 'start', PAUSE: 'pause', RESUME: 'resume',
  COMPLETE: 'complete', CANCEL: 'cancel',
}
export const ACTION_LABEL = {
  dispatched: '派发', delivered: '已送达', read: '已阅读',
  start: '开始执行', pause: '暂停', resume: '继续',
  complete: '完成', cancel: '取消',
  remove_recipient: '移除参与人',
}
// 合法流转：当前状态 -> 允许动作（任一参与人或管理员均可触发）
export const ALLOWED_ACTIONS = {
  dispatched: ['start', 'complete', 'cancel'],
  in_progress: ['pause', 'complete', 'cancel'],
  paused: ['resume', 'complete', 'cancel'],
  completed: [],
  cancelled: [],
}
// 动作 -> 落地后的工单状态（null = 不改工单状态，仅 recipient 回执/时间轴）
export const ACTION_TO_STATUS = {
  start: 'in_progress', pause: 'paused', resume: 'in_progress',
  complete: 'completed', cancel: 'cancelled',
  dispatched: 'dispatched', delivered: null, read: null,
}
export function isOverdue(order) {
  if (!order || !order.deadline_at) return false
  if (order.status === 'completed' || order.status === 'cancelled') return false
  return new Date(order.deadline_at).getTime() < Date.now()
}
