// src/services/patrol/mock/seed.js
// 巡更种子数据 —— 锚定真实系统数据（区域10「真实图纸区域」, project 1）。
// 设备点 device_id / floor_id / indoor_pos_x/y 全部取自设备管理真实蓝牙定位天线坐标。
import dayjs from 'dayjs'

const today = dayjs('2026-06-04')
const AREA_ID = 10
const AREA_NAME = '真实图纸区域'

// 设备型巡更点（真实蓝牙定位天线，坐标来自设备管理）
const checkpoints = [
  // 1F (floor_id 24)
  { id: 'cp_1', code: 'PT001', name: '1F-1#天线点', region: AREA_NAME, source_type: 'device',  point_type: 'indoor', map_type: 'indoor_positioning', device_id: 10861, beacon_uuid: '', area_id: AREA_ID, floor_id: 24, floor_name: '1F', indoor_pos_x: 32.12, indoor_pos_y: 21.80, latitude: null, longitude: null, radius: 10, status: 'enabled' },
  { id: 'cp_2', code: 'PT002', name: '1F-2#天线点', region: AREA_NAME, source_type: 'device',  point_type: 'indoor', map_type: 'indoor_positioning', device_id: 10862, beacon_uuid: '', area_id: AREA_ID, floor_id: 24, floor_name: '1F', indoor_pos_x: 48.92, indoor_pos_y: 17.24, latitude: null, longitude: null, radius: 10, status: 'enabled' },
  { id: 'cp_3', code: 'PT003', name: '1F-3#天线点', region: AREA_NAME, source_type: 'device',  point_type: 'indoor', map_type: 'indoor_positioning', device_id: 10863, beacon_uuid: '', area_id: AREA_ID, floor_id: 24, floor_name: '1F', indoor_pos_x: 43.50, indoor_pos_y: 34.79, latitude: null, longitude: null, radius: 10, status: 'enabled' },
  { id: 'cp_4', code: 'PT004', name: '1F-4#天线点', region: AREA_NAME, source_type: 'device',  point_type: 'indoor', map_type: 'indoor_positioning', device_id: 10864, beacon_uuid: '', area_id: AREA_ID, floor_id: 24, floor_name: '1F', indoor_pos_x: 67.51, indoor_pos_y: 37.21, latitude: null, longitude: null, radius: 10, status: 'enabled' },
  // 1F 虚拟点
  { id: 'cp_v1', code: 'PT005', name: '1F西侧巡查点', region: AREA_NAME, source_type: 'virtual', point_type: 'indoor', map_type: 'indoor_positioning', device_id: null, beacon_uuid: '', area_id: AREA_ID, floor_id: 24, floor_name: '1F', indoor_pos_x: 22.0, indoor_pos_y: 30.0, latitude: null, longitude: null, radius: 8, status: 'enabled' },
  // 3F (floor_id 21)
  { id: 'cp_7', code: 'PT007', name: '3F-7#天线点', region: AREA_NAME, source_type: 'device',  point_type: 'indoor', map_type: 'indoor_positioning', device_id: 10867, beacon_uuid: '', area_id: AREA_ID, floor_id: 21, floor_name: '3F', indoor_pos_x: 57.03, indoor_pos_y: 21.80, latitude: null, longitude: null, radius: 10, status: 'enabled' },
  { id: 'cp_8', code: 'PT008', name: '3F-8#天线点', region: AREA_NAME, source_type: 'device',  point_type: 'indoor', map_type: 'indoor_positioning', device_id: 10868, beacon_uuid: '', area_id: AREA_ID, floor_id: 21, floor_name: '3F', indoor_pos_x: 29.07, indoor_pos_y: 14.63, latitude: null, longitude: null, radius: 10, status: 'disabled' },
  // 室外巡更点 (area10 GPS, mock 演示)
  { id:'cp_o1', code:'PT101', name:'大门巡查点', region:'', source_type:'device',  point_type:'outdoor', map_type:'outdoor_gps', device_id:90001, beacon_uuid:'OUT-90001', area_id:10, floor_id:null, floor_name:'', latitude:31.27740, longitude:121.37600, radius:20, status:'enabled' },
  { id:'cp_o2', code:'PT102', name:'停车场巡查点', region:'', source_type:'virtual', point_type:'outdoor', map_type:'outdoor_gps', device_id:null, beacon_uuid:'', area_id:10, floor_id:null, floor_name:'', latitude:31.27680, longitude:121.37700, radius:20, status:'enabled' },
  { id:'cp_o3', code:'PT103', name:'东围墙巡查点', region:'', source_type:'device',  point_type:'outdoor', map_type:'outdoor_gps', device_id:90002, beacon_uuid:'OUT-90002', area_id:10, floor_id:null, floor_name:'', latitude:31.27730, longitude:121.37720, radius:20, status:'enabled' },
]

const outdoorBeacons = [
  { id: 90003, name:'室外信标A', type:'信标', beacon_uuid:'OUT-90003', latitude:31.27670, longitude:121.37580, area_id:10 },
  { id: 90004, name:'室外信标B', type:'天线', beacon_uuid:'OUT-90004', latitude:31.27760, longitude:121.37680, area_id:10 },
]

const routes = [
  { id: 'rt_1', name: '1F楼层巡查', description: '一楼蓝牙点位巡查', estimated_min: 25, map_type: 'indoor', area_id: AREA_ID, floor_id: 24, status: 'enabled',
    points: [
      { checkpoint_id: 'cp_1', order: 1, eta_offset_min: 0 },
      { checkpoint_id: 'cp_2', order: 2, eta_offset_min: 6 },
      { checkpoint_id: 'cp_3', order: 3, eta_offset_min: 12 },
      { checkpoint_id: 'cp_4', order: 4, eta_offset_min: 18 },
      { checkpoint_id: 'cp_v1', order: 5, eta_offset_min: 22 },
    ], polyline_path: [] },
  { id: 'rt_2', name: '3F楼层巡查', description: '三楼蓝牙点位巡查', estimated_min: 15, map_type: 'indoor', area_id: AREA_ID, floor_id: 21, status: 'enabled',
    points: [
      { checkpoint_id: 'cp_7', order: 1, eta_offset_min: 0 },
      { checkpoint_id: 'cp_8', order: 2, eta_offset_min: 8 },
    ], polyline_path: [] },
  { id: 'rt_3', name: '综合巡查（室外→1F→3F）', description: '跨室内外/楼层综合巡查', estimated_min: 30, map_type: 'indoor_outdoor', area_id: AREA_ID, floor_id: 24, status: 'enabled', route_mode: 'ordered',
    points: [
      { checkpoint_id: 'cp_o1', order: 1, eta_offset_min: 0 },
      { checkpoint_id: 'cp_1',  order: 2, eta_offset_min: 8 },
      { checkpoint_id: 'cp_7',  order: 3, eta_offset_min: 18 },
    ], polyline_path: { version: 2, segments: [
      { from: 'cp_o1', to: 'cp_1', surface: null, cross: true, waypoints: [] },
      { from: 'cp_1',  to: 'cp_7', surface: null, cross: true, waypoints: [] },
    ] } },
]

const plans = [
  { id: 'pl_1', name: '日间巡查',  description: '白班 1F 巡查', plan_type: 'recurring', route_ids: ['rt_1'], exec_order: ['rt_1'], route_exec_mode: 'sequential', point_order: 'strict', time_start: '09:00', time_end: '12:00', rrule_text: '每天', valid_from: '2026-05-01', valid_until: '2026-12-31', holiday_policy: 'skip', break_interval: 0, overtime_thr: 5, check_radius_out: 20, check_radius_in: 10, beacon_rssi: -75, double_check: false, route_assign: { rt_1: 'p_zhang' }, status: 'enabled' },
  { id: 'pl_2', name: '夜间巡查',  description: '夜班 1F+3F 综合', plan_type: 'recurring', route_ids: ['rt_1','rt_2'], exec_order: ['rt_1','rt_2'], route_exec_mode: 'parallel', point_order: 'loose', time_start: '22:00', time_end: '06:00', rrule_text: '每天', valid_from: '2026-01-01', valid_until: '2026-12-31', holiday_policy: 'skip', break_interval: 5, overtime_thr: 5, check_radius_out: 20, check_radius_in: 10, beacon_rssi: -75, double_check: true, route_assign: { rt_1: 'p_zhang', rt_2: 'p_li' }, status: 'enabled' },
  { id: 'pl_3', name: '3F专项',   description: '临时加强', plan_type: 'single', route_ids: ['rt_2'], exec_order: ['rt_2'], route_exec_mode: 'sequential', point_order: 'strict', time_start: '10:00', time_end: '11:00', rrule_text: '', valid_from: '2026-06-04', valid_until: '2026-06-04', holiday_policy: 'skip', break_interval: 0, overtime_thr: 5, check_radius_out: 20, check_radius_in: 10, beacon_rssi: -75, double_check: false, route_assign: { rt_2: 'p_zhang' }, status: 'disabled' },
  { id: 'pl_4', name: '综合巡查计划', description: '跨室内外综合巡查', plan_type: 'recurring', route_ids: ['rt_3'], exec_order: ['rt_3'], route_exec_mode: 'sequential', point_order: 'strict', time_start: '14:00', time_end: '16:00', rrule_text: '每天', valid_from: '2026-05-01', valid_until: '2026-12-31', holiday_policy: 'skip', break_interval: 0, overtime_thr: 5, check_radius_out: 20, check_radius_in: 10, beacon_rssi: -75, double_check: false, route_assign: { rt_3: 'p_zhang' }, status: 'enabled' },
]

const personnelName = { p_zhang: '张三', p_li: '李四', p_wang: '王五' }

const STATUS_CYCLE = ['completed','completed','completed','exception','missed','completed','skipped']
const tasks = []
for (let d = 29; d >= 0; d--) {
  const date = today.subtract(d, 'day').format('YYYY-MM-DD')
  const st = d === 0 ? 'in_progress' : STATUS_CYCLE[d % STATUS_CYCLE.length]
  tasks.push({ id: `tk_${date}_a`, plan_id: 'pl_1', plan_name: '日间巡查', task_date: date, assignee_ids: ['p_zhang'], assignee_names: ['张三'], time_start: '09:00', time_end: '12:00', status: st, total_points: 5, checked_points: (st === 'completed' || st === 'exception') ? 5 : (st === 'in_progress' ? 2 : (st === 'missed' ? 3 : 0)), remark: '' })
}
tasks.push({ id: 'tk_today_night', plan_id: 'pl_2', plan_name: '夜间巡查', task_date: today.format('YYYY-MM-DD'), assignee_ids: ['p_li'], assignee_names: ['李四'], time_start: '22:00', time_end: '06:00', status: 'pending', total_points: 7, checked_points: 0, remark: '' })
const combTaskId = 'tk_today_comb'
tasks.push({ id: combTaskId, plan_id: 'pl_4', plan_name: '综合巡查计划', task_date: today.format('YYYY-MM-DD'), route_ids: ['rt_3'], assignee_ids: ['p_zhang'], assignee_names: ['张三'], time_start: '14:00', time_end: '16:00', status: 'completed', total_points: 3, checked_points: 2, remark: '' })

const exTaskId = tasks.find(t => t.status === 'exception')?.id || 'tk_x'
const missTaskId = tasks.find(t => t.status === 'missed')?.id || 'tk_y'

const ipTask = tasks.find(t => t.status === 'in_progress')
if (ipTask) ipTask.current_pos = { surface: 'floor:24', coord: [45.0, 26.0], name: (ipTask.assignee_names && ipTask.assignee_names[0]) || '巡更员' }
const ipRecords = ipTask ? [
  { id: 're_ip1', task_id: ipTask.id, checkpoint_id: 'cp_1', checkpoint_name: '1F-1#天线点', staff_id: 'p_zhang', staff_name: '张三', expected_time: '09:00', check_time: '09:01:30', status: 'normal', beacon_rssi: -67, latitude: null, longitude: null, photo_url: '', remark: '' },
  { id: 're_ip2', task_id: ipTask.id, checkpoint_id: 'cp_2', checkpoint_name: '1F-2#天线点', staff_id: 'p_zhang', staff_name: '张三', expected_time: '09:06', check_time: '09:07:10', status: 'normal', beacon_rssi: -69, latitude: null, longitude: null, photo_url: '', remark: '' },
] : []
const doneTaskId = tasks.find(t => t.status === 'completed' && t.plan_id === 'pl_1')?.id || 'tk_done'
const doneRecords = ['cp_1', 'cp_2', 'cp_3', 'cp_4', 'cp_v1'].map((cid, i) => ({ id: 're_done_' + i, task_id: doneTaskId, checkpoint_id: cid, checkpoint_name: '', staff_id: 'p_zhang', staff_name: '张三', expected_time: '', check_time: '09:0' + i + ':00', status: 'normal', beacon_rssi: -68, latitude: null, longitude: null, photo_url: '', remark: '' }))
const records = [
  { id: 're_1', task_id: exTaskId, checkpoint_id: 'cp_1', checkpoint_name: '1F-1#天线点', staff_id: 'p_zhang', staff_name: '张三', expected_time: '09:00', check_time: '09:01:23', status: 'normal',    beacon_rssi: -68, latitude: null, longitude: null, photo_url: '', remark: '' },
  { id: 're_2', task_id: exTaskId, checkpoint_id: 'cp_2', checkpoint_name: '1F-2#天线点', staff_id: 'p_zhang', staff_name: '张三', expected_time: '09:06', check_time: '09:07:45', status: 'normal',    beacon_rssi: -70, latitude: null, longitude: null, photo_url: '', remark: '' },
  { id: 're_3', task_id: exTaskId, checkpoint_id: 'cp_3', checkpoint_name: '1F-3#天线点', staff_id: 'p_zhang', staff_name: '张三', expected_time: '09:12', check_time: '09:40:10', status: 'exception', beacon_rssi: -74, latitude: null, longitude: null, photo_url: '', remark: '迟到' },
  { id: 're_o1', task_id: combTaskId, checkpoint_id: 'cp_o1', checkpoint_name: '大门巡查点', staff_id: 'p_zhang', staff_name: '张三', expected_time: '14:00', check_time: '14:02:10', status: 'normal',    beacon_rssi: -66, gps_accuracy: 8, latitude: null, longitude: null, photo_url: '', remark: '' },
  { id: 're_c1', task_id: combTaskId, checkpoint_id: 'cp_1',  checkpoint_name: '1F-1#天线点', staff_id: 'p_zhang', staff_name: '张三', expected_time: '14:08', check_time: '14:35:00', status: 'exception', beacon_rssi: -72, latitude: null, longitude: null, photo_url: '', remark: '迟到 27 分钟' },
  ...doneRecords,
  ...ipRecords,
]

const exceptions = [
  { id: 'ex_1', task_id: missTaskId, record_id: null,  checkpoint_id: 'cp_4', checkpoint_name: '1F-4#天线点', plan_name: '日间巡查', type: 'missed',     severity: 'high',   description: '任务时段结束未打卡', staff_name: '张三', status: 'pending', handler_id: null, handle_result: '', handle_time: null, appeal_content: '', appeal_time: null, created_at: today.subtract(2,'day').toISOString() },
  { id: 'ex_2', task_id: exTaskId,   record_id: 're_3', checkpoint_id: 'cp_3', checkpoint_name: '1F-3#天线点', plan_name: '日间巡查', type: 'delayed',    severity: 'low',    description: '到点时间超出预期 28 分钟', staff_name: '张三', status: 'handled', handler_id: 'admin', handle_result: '核查通过', handle_time: today.toISOString(), appeal_content: '设备标定延迟', appeal_time: today.subtract(1,'day').toISOString(), created_at: today.subtract(1,'day').toISOString() },
  { id: 'ex_3', task_id: exTaskId,   record_id: null,  checkpoint_id: 'cp_2', checkpoint_name: '1F-2#天线点', plan_name: '夜间巡查', type: 'skip',       severity: 'low',    description: '严格模式下跳过前一点位', staff_name: '李四', status: 'pending', handler_id: null, handle_result: '', handle_time: null, appeal_content: '', appeal_time: null, created_at: today.subtract(3,'day').toISOString() },
  { id: 'ex_4', task_id: exTaskId,   record_id: null,  checkpoint_id: 'cp_1', checkpoint_name: '1F-1#天线点', plan_name: '夜间巡查', type: 'overtime',   severity: 'low',    description: '点位间间隔远超预期', staff_name: '李四', status: 'pending', handler_id: null, handle_result: '', handle_time: null, appeal_content: '', appeal_time: null, created_at: today.subtract(4,'day').toISOString() },
  { id: 'ex_5', task_id: exTaskId,   record_id: null,  checkpoint_id: 'cp_7', checkpoint_name: '3F-7#天线点', plan_name: '夜间巡查', type: 'suspicious', severity: 'medium', description: '3秒内跨越200米', staff_name: '李四', status: 'closed',  handler_id: 'admin', handle_result: '确认异常', handle_time: today.toISOString(), appeal_content: '', appeal_time: null, created_at: today.subtract(5,'day').toISOString() },
  { id: 'ex_6', task_id: exTaskId,   record_id: null,  checkpoint_id: 'cp_v1', checkpoint_name: '1F西侧巡查点', plan_name: '夜间巡查', type: 'report',     severity: 'medium', description: '巡更员上报：消防通道堵塞', staff_name: '李四', photo_url: 'data:image/svg+xml,%3Csvg%20xmlns=%27http://www.w3.org/2000/svg%27%20width=%27240%27%20height=%27150%27%3E%3Crect%20width=%27240%27%20height=%27150%27%20fill=%27%23475569%27/%3E%3Ctext%20x=%27120%27%20y=%2785%27%20fill=%27%23e2e8f0%27%20font-size=%2718%27%20text-anchor=%27middle%27%3ESITE%20PHOTO%3C/text%3E%3C/svg%3E', status: 'pending', handler_id: null, handle_result: '', handle_time: null, appeal_content: '', appeal_time: null, created_at: today.toISOString() },
  { id: 'ex_7', task_id: exTaskId,   record_id: null,  checkpoint_id: 'cp_2', checkpoint_name: '1F-2#天线点', plan_name: '日间巡查', type: 'duplicate',  severity: 'low',    description: '同点位重复打卡', staff_name: '张三', status: 'handled', handler_id: 'admin', handle_result: '核查通过', handle_time: today.toISOString(), appeal_content: '', appeal_time: null, created_at: today.subtract(6,'day').toISOString() },
  { id: 'ex_8', task_id: combTaskId, record_id: 're_c1', checkpoint_id: 'cp_1', checkpoint_name: '1F-1#天线点', plan_name: '综合巡查计划', type: 'delayed', severity: 'medium', description: '到点时间超出预期 27 分钟', staff_name: '张三', status: 'pending', handler_id: null, handle_result: '', handle_time: null, appeal_content: '', appeal_time: null, created_at: today.toISOString() },
]

const settings = {
  radius_outdoor: 20, radius_indoor: 10, beacon_rssi: -75, gps_accuracy: 30, beacon_hold_sec: 3,
  default_point_order: 'strict', overtime_thr: 5, allow_early_min: 0, allow_late_signin_min: 15, double_check_default: false,
  suspicious_speed_kmh: 60, missed_retry_min: 30, auto_mark_missed: true,
  exception_types: [
    { key: 'missed',     label: '漏检',     enabled: true, default_severity: 'high',   description: '任务时段结束仍未在该点位完成打卡' },
    { key: 'delayed',    label: '迟到',     enabled: true, default_severity: 'low',    description: '到点时间晚于预期到点时间' },
    { key: 'skip',       label: '跳点',     enabled: true, default_severity: 'medium', description: '严格顺序模式下跳过了前序点位' },
    { key: 'overtime',   label: '超时',     enabled: true, default_severity: 'low',    description: '相邻点位间隔时长超过设定阈值' },
    { key: 'suspicious', label: '轨迹异常', enabled: true, default_severity: 'medium', description: '位移速度异常，疑似代打卡/作弊' },
    { key: 'report',     label: '上报',     enabled: true, default_severity: 'medium', description: '巡更员现场主动上报的事件（含描述/照片）' },
    { key: 'duplicate',  label: '重复打卡', enabled: true, default_severity: 'low',    description: '同一点位短时间内重复打卡' },
  ],
}

export const seed = { checkpoints, routes, plans, tasks, records, exceptions, settings, personnelName, outdoorBeacons }
