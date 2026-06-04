// src/services/patrol/mock/seed.js
// 巡更种子数据：覆盖两类点位来源、室内外路线、周期/单次计划、全部任务状态、7 类异常。
import dayjs from 'dayjs'

const today = dayjs('2026-06-04') // 固定基准，避免随时间漂移；展示用

const checkpoints = [
  { id: 'cp_1', code: 'PT001', name: '1号门',     region: 'A区', source_type: 'device',  point_type: 'outdoor', map_type: 'outdoor_gps',        device_id: 'dev_b001', beacon_uuid: 'B-0001', latitude: 23.4561, longitude: 113.7891, floor_id: null, floor_name: '', radius: 20, status: 'enabled' },
  { id: 'cp_2', code: 'PT002', name: '东侧围墙',   region: 'A区', source_type: 'device',  point_type: 'outdoor', map_type: 'outdoor_gps',        device_id: 'dev_b002', beacon_uuid: 'B-0002', latitude: 23.4565, longitude: 113.7898, floor_id: null, floor_name: '', radius: 20, status: 'enabled' },
  { id: 'cp_3', code: 'PT003', name: '北侧仓库门口', region: 'C区', source_type: 'virtual', point_type: 'outdoor', map_type: 'outdoor_gps',        device_id: null,       beacon_uuid: '',       latitude: 23.4570, longitude: 113.7902, floor_id: null, floor_name: '', radius: 20, status: 'enabled' },
  { id: 'cp_4', code: 'PT004', name: '3F走廊中部', region: 'B区', source_type: 'virtual', point_type: 'indoor',  map_type: 'indoor_positioning', device_id: null,       beacon_uuid: '',       latitude: null, longitude: null, floor_id: null, floor_name: '3F', indoor_pos_x: 12.5, indoor_pos_y: 8.0, radius: 5, status: 'enabled' },
  { id: 'cp_5', code: 'PT005', name: '消防栓1号',   region: 'B区', source_type: 'device',  point_type: 'indoor',  map_type: 'indoor_positioning', device_id: 'dev_b005', beacon_uuid: 'B-0005', latitude: null, longitude: null, floor_id: null, floor_name: '1F', indoor_pos_x: 5.0,  indoor_pos_y: 3.2, radius: 10, status: 'disabled' },
]

const routes = [
  { id: 'rt_1', name: 'A区外围线', description: '厂区外围安全巡查', estimated_min: 30, map_type: 'outdoor', status: 'enabled',
    points: [{ checkpoint_id: 'cp_1', order: 1, eta_offset_min: 0 }, { checkpoint_id: 'cp_2', order: 2, eta_offset_min: 7 }, { checkpoint_id: 'cp_3', order: 3, eta_offset_min: 14 }] },
  { id: 'rt_2', name: 'B区内部线', description: '楼内巡查', estimated_min: 40, map_type: 'indoor', status: 'enabled',
    points: [{ checkpoint_id: 'cp_4', order: 1, eta_offset_min: 0 }, { checkpoint_id: 'cp_5', order: 2, eta_offset_min: 6 }] },
  { id: 'rt_3', name: 'C区仓库线', description: '仓库专项', estimated_min: 20, map_type: 'indoor_outdoor', status: 'enabled',
    points: [{ checkpoint_id: 'cp_3', order: 1, eta_offset_min: 0 }] },
]

const plans = [
  { id: 'pl_1', name: '日间巡查',  description: '白班外围', plan_type: 'recurring', route_ids: ['rt_1'], exec_order: ['rt_1'], route_exec_mode: 'sequential', point_order: 'strict', time_start: '09:00', time_end: '12:00', rrule_text: '每天', valid_from: '2026-05-01', valid_until: '2026-12-31', holiday_policy: 'skip', break_interval: 0, overtime_thr: 5, check_radius_out: 20, check_radius_in: 10, beacon_rssi: -75, double_check: false, route_assign: { rt_1: 'p_zhang' }, status: 'enabled' },
  { id: 'pl_2', name: '夜间巡查',  description: '夜班综合', plan_type: 'recurring', route_ids: ['rt_1','rt_2','rt_3'], exec_order: ['rt_1','rt_2','rt_3'], route_exec_mode: 'parallel', point_order: 'loose', time_start: '22:00', time_end: '06:00', rrule_text: '每天', valid_from: '2026-01-01', valid_until: '2026-12-31', holiday_policy: 'skip', break_interval: 5, overtime_thr: 5, check_radius_out: 20, check_radius_in: 10, beacon_rssi: -75, double_check: true, route_assign: { rt_1: 'p_zhang', rt_2: 'p_li', rt_3: 'p_wang' }, status: 'enabled' },
  { id: 'pl_3', name: '仓库专项',  description: '临时加强', plan_type: 'single', route_ids: ['rt_3'], exec_order: ['rt_3'], route_exec_mode: 'sequential', point_order: 'strict', time_start: '10:00', time_end: '11:00', rrule_text: '', valid_from: '2026-06-04', valid_until: '2026-06-04', holiday_policy: 'skip', break_interval: 0, overtime_thr: 5, check_radius_out: 20, check_radius_in: 10, beacon_rssi: -75, double_check: false, route_assign: { rt_3: 'p_zhang' }, status: 'disabled' },
]

const personnelName = { p_zhang: '张三', p_li: '李四', p_wang: '王五' }

// 任务：近 30 天，状态轮转覆盖 pending/in_progress/completed/exception/missed/cancelled/skipped
const STATUS_CYCLE = ['completed','completed','completed','exception','missed','completed','skipped']
const tasks = []
for (let d = 29; d >= 0; d--) {
  const date = today.subtract(d, 'day').format('YYYY-MM-DD')
  const st = d === 0 ? 'in_progress' : STATUS_CYCLE[d % STATUS_CYCLE.length]
  tasks.push({ id: `tk_${date}_a`, plan_id: 'pl_1', plan_name: '日间巡查', task_date: date, assignee_ids: ['p_zhang'], assignee_names: ['张三'], time_start: '09:00', time_end: '12:00', status: st, total_points: 3, checked_points: st === 'completed' || st === 'exception' ? 3 : (st === 'in_progress' ? 1 : (st === 'missed' ? 2 : 0)), remark: '' })
}
tasks.push({ id: 'tk_today_night', plan_id: 'pl_2', plan_name: '夜间巡查', task_date: today.format('YYYY-MM-DD'), assignee_ids: ['p_wang'], assignee_names: ['王五'], time_start: '22:00', time_end: '06:00', status: 'pending', total_points: 6, checked_points: 0, remark: '' })

// 某条已完成任务的打卡明细 + 一条迟检
const records = [
  { id: 're_1', task_id: tasks.find(t => t.status === 'exception')?.id || 'tk_x', checkpoint_id: 'cp_1', checkpoint_name: '1号门',     staff_id: 'p_zhang', staff_name: '张三', expected_time: '09:00', check_time: '09:01:23', status: 'normal',    beacon_rssi: -68, latitude: 23.4561, longitude: 113.7891, photo_url: '', remark: '' },
  { id: 're_2', task_id: tasks.find(t => t.status === 'exception')?.id || 'tk_x', checkpoint_id: 'cp_2', checkpoint_name: '东侧围墙',   staff_id: 'p_zhang', staff_name: '张三', expected_time: '09:07', check_time: '09:08:45', status: 'normal',    beacon_rssi: -70, latitude: 23.4565, longitude: 113.7898, photo_url: '', remark: '' },
  { id: 're_3', task_id: tasks.find(t => t.status === 'exception')?.id || 'tk_x', checkpoint_id: 'cp_3', checkpoint_name: '北侧仓库门口', staff_id: 'p_zhang', staff_name: '张三', expected_time: '09:14', check_time: '09:42:10', status: 'exception', beacon_rssi: -74, latitude: 23.4570, longitude: 113.7902, photo_url: '', remark: '迟到' },
]

// 7 类异常各至少一条
const exTask = tasks.find(t => t.status === 'exception')?.id || 'tk_x'
const missTask = tasks.find(t => t.status === 'missed')?.id || 'tk_y'
const exceptions = [
  { id: 'ex_1', task_id: missTask, record_id: null,  checkpoint_id: 'cp_3', checkpoint_name: '北侧仓库门口', plan_name: '仓库专项', type: 'missed',     severity: 'high',   description: '任务时段结束未打卡', staff_name: '张三', status: 'pending', handler_id: null, handle_result: '', handle_time: null, appeal_content: '', appeal_time: null, created_at: today.subtract(2,'day').toISOString() },
  { id: 'ex_2', task_id: exTask,   record_id: 're_3', checkpoint_id: 'cp_3', checkpoint_name: '北侧仓库门口', plan_name: '日间巡查', type: 'delayed',    severity: 'low',    description: '到点时间超出预期 28 分钟', staff_name: '张三', status: 'handled', handler_id: 'admin', handle_result: '核查通过', handle_time: today.toISOString(), appeal_content: '门锁故障', appeal_time: today.subtract(1,'day').toISOString(), created_at: today.subtract(1,'day').toISOString() },
  { id: 'ex_3', task_id: exTask,   record_id: null,  checkpoint_id: 'cp_2', checkpoint_name: '东侧围墙', plan_name: '夜间巡查', type: 'skip',       severity: 'low',    description: '严格模式下跳过前一点位', staff_name: '李四', status: 'pending', handler_id: null, handle_result: '', handle_time: null, appeal_content: '', appeal_time: null, created_at: today.subtract(3,'day').toISOString() },
  { id: 'ex_4', task_id: exTask,   record_id: null,  checkpoint_id: 'cp_1', checkpoint_name: '1号门', plan_name: '夜间巡查', type: 'overtime',   severity: 'low',    description: '点位间间隔远超预期', staff_name: '王五', status: 'pending', handler_id: null, handle_result: '', handle_time: null, appeal_content: '', appeal_time: null, created_at: today.subtract(4,'day').toISOString() },
  { id: 'ex_5', task_id: exTask,   record_id: null,  checkpoint_id: 'cp_1', checkpoint_name: '1号门', plan_name: '夜间巡查', type: 'suspicious', severity: 'medium', description: '3秒内跨越200米', staff_name: '王五', status: 'closed',  handler_id: 'admin', handle_result: '确认异常', handle_time: today.toISOString(), appeal_content: '', appeal_time: null, created_at: today.subtract(5,'day').toISOString() },
  { id: 'ex_6', task_id: exTask,   record_id: null,  checkpoint_id: 'cp_4', checkpoint_name: '3F走廊中部', plan_name: '夜间巡查', type: 'report',     severity: 'medium', description: '巡更员上报：设备损坏', staff_name: '李四', status: 'pending', handler_id: null, handle_result: '', handle_time: null, appeal_content: '', appeal_time: null, created_at: today.toISOString() },
  { id: 'ex_7', task_id: exTask,   record_id: null,  checkpoint_id: 'cp_2', checkpoint_name: '东侧围墙', plan_name: '日间巡查', type: 'duplicate',  severity: 'low',    description: '同点位重复打卡', staff_name: '张三', status: 'handled', handler_id: 'admin', handle_result: '核查通过', handle_time: today.toISOString(), appeal_content: '', appeal_time: null, created_at: today.subtract(6,'day').toISOString() },
]

const settings = {
  radius_outdoor: 20, radius_indoor: 10, beacon_rssi: -75, gps_accuracy: 30, beacon_hold_sec: 3,
  default_point_order: 'strict', overtime_thr: 5, allow_early_min: 0, allow_late_signin_min: 15, double_check_default: false,
  suspicious_speed_kmh: 60, missed_retry_min: 30, auto_mark_missed: true,
}

export const seed = { checkpoints, routes, plans, tasks, records, exceptions, settings, personnelName }
