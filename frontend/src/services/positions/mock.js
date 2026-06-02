/**
 * 定位 service Mock 实现 — Sprint 0 阶段为前端 Sprint 1/2 开发提供假数据.
 * 阶段 2 后端 Mock 推流器落地后, 通过 VITE_USE_POSITIONS_MOCK=0 切到 http.js 实现.
 */

// Sprint 1 修订: outdoor 坐标对齐真实"测试区域" (area_id=8) 周边, indoor 设备绑定 area_id=8/floor_id=18 (Default1)
// Sprint 2A 修订: 每个 device 加 trajectoryTemplate, 用于 getTrajectory 生成多模式衔接轨迹
const MOCK_DEVICES = [
  { device_id: 101, name: 'Mock 对讲机-A-01', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'outdoor',
    base: { lng: 121.3770, lat: 31.2783 },
    trajectoryTemplate: 'outdoor-loop'   // 全程 outdoor 在测试区域附近巡回
  },
  { device_id: 102, name: 'Mock 对讲机-A-02', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'outdoor',
    base: { lng: 121.3775, lat: 31.2780 },
    trajectoryTemplate: 'out-in-out'     // outdoor → indoor (测试区域 Default1) → outdoor
  },
  { device_id: 103, name: 'Mock 对讲机-B-01', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor',
    base: { area_id: 10, area_name: '真实图纸区域', floor_id: 21, floor_label: '3F', x: 130.0, y: 80.0 },
    trajectoryTemplate: 'indoor-cross-floor'  // 2026-06-01: indoor 跨 3 楼层 (24→25→21, 1F→2F→3F)
  },
  { device_id: 104, name: 'Mock 对讲机-B-02', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor',
    base: { area_id: 10, area_name: '真实图纸区域', floor_id: 26, floor_label: '6F', x: 140.0, y: 90.0 },
    trajectoryTemplate: 'long-dwell'     // 2026-06-01: outdoor 短 → indoor(真实区域 6F) 长停 → outdoor 短
  },
  // 2026-06-01: 真实图纸区域 (area 10) 落点演示人员绑定的对讲机 (DB device_bindings: 560-564 ↔ 11256-11260).
  //   live 用 base; 2026-06-02 回放改用各自独立 legs (跨楼层场景, 不再共用 long-dwell 导致轨迹重叠).
  //   area 10 楼层: 1F=24 / 2F=25 / 3F=21 / 6F=26. 各设备 x/y 分带 + 楼层序列各异 (含逐层 & 跳层).
  { device_id: 11256, name: '演示对讲机-A', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor',
    base: { area_id: 10, area_name: '真实图纸区域', floor_id: 24, floor_label: '1F', x: 25.0, y: 20.0 },
    trajectoryTemplate: 'legs',
    // 坐标须落在图纸内: area10 ≈ 86.4m(x) × 61.1m(y); 统一约束 x∈[8,78] y∈[8,52]
    legs: [ // 逐层上行 1F→2F→3F
      { floor: 24, label: '1F', x0: 12, y0: 12, x1: 42, y1: 30, w: 1 },
      { floor: 25, label: '2F', x0: 42, y0: 30, x1: 20, y1: 22, w: 1 },
      { floor: 21, label: '3F', x0: 20, y0: 22, x1: 40, y1: 46, w: 1.5 },
    ] },
  { device_id: 11257, name: '演示对讲机-B', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor',
    base: { area_id: 10, area_name: '真实图纸区域', floor_id: 21, floor_label: '3F', x: 70.0, y: 25.0 },
    trajectoryTemplate: 'legs',
    legs: [ // 3F 长走 → 跳 6F (电梯式跨层)
      { floor: 21, label: '3F', x0: 46, y0: 12, x1: 72, y1: 38, w: 1.5 },
      { floor: 26, label: '6F', x0: 50, y0: 24, x1: 68, y1: 48, w: 1.5 },
    ] },
  { device_id: 11258, name: '演示对讲机-C', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor',
    base: { area_id: 10, area_name: '真实图纸区域', floor_id: 24, floor_label: '1F', x: 100.0, y: 30.0 },
    trajectoryTemplate: 'legs',
    legs: [ // 室外 → 1F → 跳 6F → 回 1F
      { out: true, lng0: 121.3775, lat0: 31.2780, lng1: 121.3779, lat1: 31.2782, w: 0.5 },
      { floor: 24, label: '1F', x0: 48, y0: 14, x1: 74, y1: 40, w: 1 },
      { floor: 26, label: '6F', x0: 56, y0: 28, x1: 72, y1: 48, w: 1 },
      { floor: 24, label: '1F', x0: 74, y0: 40, x1: 50, y1: 14, w: 0.5 },
    ] },
  { device_id: 11259, name: '演示对讲机-D', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor',
    base: { area_id: 10, area_name: '真实图纸区域', floor_id: 26, floor_label: '6F', x: 40.0, y: 30.0 },
    trajectoryTemplate: 'legs',
    legs: [ // 逐层下行 6F→3F→2F→1F
      { floor: 26, label: '6F', x0: 16, y0: 16, x1: 40, y1: 40, w: 1 },
      { floor: 21, label: '3F', x0: 40, y0: 40, x1: 22, y1: 20, w: 1 },
      { floor: 25, label: '2F', x0: 22, y0: 20, x1: 46, y1: 38, w: 1 },
      { floor: 24, label: '1F', x0: 46, y0: 38, x1: 26, y1: 16, w: 1 },
    ] },
  { device_id: 11260, name: '演示对讲机-E', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor',
    base: { area_id: 10, area_name: '真实图纸区域', floor_id: 25, floor_label: '2F', x: 90.0, y: 20.0 },
    trajectoryTemplate: 'legs',
    legs: [ // 2F↔3F 来回, 3F 长停
      { floor: 25, label: '2F', x0: 50, y0: 12, x1: 70, y1: 36, w: 1 },
      { floor: 21, label: '3F', x0: 58, y0: 34, x1: 59, y1: 35, w: 1.5 },
      { floor: 25, label: '2F', x0: 70, y0: 36, x1: 48, y1: 16, w: 1 },
    ] },
]

/** 给 RealtimePositioning 拿 mock device meta, 合成 ghost device 用 */
export function getMockDeviceMeta() {
  return MOCK_DEVICES.map(d => ({
    device_id: d.device_id,
    id: d.device_id,                  // 2026-05-29 RTP-PL S1: 跟真实 Device.to_dict 的 id 字段对齐, PersonnelListPanel 用 d.id
    product_type: '对讲机',            // 2026-05-29 RTP-PL S1: 让 filterTalkieDevices 能识别 mock 是对讲机
    device_code: d.name,              // PersonnelListPanel orphan 行展示用
    name: d.name,
    product_type_id: d.product_type_id,
    icon_asset: d.icon_asset,
    is_alive: d.is_alive,
    alarm_active: d.alarm_active,
    _is_mock: true,
  }))
}

function _jitter(value, amplitude) {
  return value + (Math.random() - 0.5) * amplitude
}

function _generateOne(mock) {
  if (mock.mode === 'outdoor') {
    return {
      device_id: mock.device_id,
      mode: 'outdoor',
      ts: new Date().toISOString(),
      outdoor: {
        lng: _jitter(mock.base.lng, 0.0005),
        lat: _jitter(mock.base.lat, 0.0005),
      },
      source: 'engine',
      is_stale: false,
    }
  }
  return {
    device_id: mock.device_id,
    mode: 'indoor',
    ts: new Date().toISOString(),
    indoor: {
      area_id: mock.base.area_id,
      area_name: mock.base.area_name,
      floor_id: mock.base.floor_id,
      floor_label: mock.base.floor_label,
      x: _jitter(mock.base.x, 1.5),
      y: _jitter(mock.base.y, 1.5),
      nearest_beacon_id: 88,
      nearest_beacon_name: '信标-A3-08',
      distance_to_beacon_m: 3.2 + Math.random() * 2,
    },
    source: 'engine',
    is_stale: false,
  }
}

/** @returns {Promise<import('./types').DevicePosition>} */
async function getPosition(deviceId) {
  const mock = MOCK_DEVICES.find(d => d.device_id === deviceId)
  if (!mock) {
    return {
      device_id: deviceId,
      mode: 'unknown',
      ts: new Date().toISOString(),
      source: 'engine',
      is_stale: true,
    }
  }
  return _generateOne(mock)
}

/** @returns {Promise<import('./types').PositionSnapshot>} */
async function getSnapshot(projectId, params = {}) {
  const items = MOCK_DEVICES.map(_generateOne)
  return {
    ts: new Date().toISOString(),
    items,
    total: items.length,
  }
}

/**
 * 模拟 SSE: 返回一个 EventTarget-like 对象, 1Hz 发 position_update 事件.
 * 接口跟原生 EventSource 兼容: addEventListener / close.
 */
function streamPositions(projectId, { onUpdate, onLost, onError } = {}) {
  let timer = null
  let alive = true

  const tick = () => {
    if (!alive) return
    const items = MOCK_DEVICES.map(_generateOne)
    onUpdate?.({ ts: new Date().toISOString(), items })
  }

  timer = setInterval(tick, 1000)
  tick()  // 立即推一次

  return {
    close() {
      alive = false
      if (timer) { clearInterval(timer); timer = null }
    },
  }
}

/** @returns {Promise<import('./types').TrajectoryResponse>} */
async function getTrajectory(deviceId, { start, end, simplify = true, epsilon_m = 1.0 } = {}) {
  const startTs = new Date(start).getTime()
  const endTs = new Date(end).getTime()
  const span = endTs - startTs
  const mock = MOCK_DEVICES.find(d => d.device_id === deviceId)
  if (!mock) {
    return { device_id: deviceId, start, end, points: [], stats: _emptyStats(span), stops: [] }
  }
  const template = mock.trajectoryTemplate || 'outdoor-loop'
  const points = _generateTemplate(template, mock, startTs, endTs)
  const stops = _detectStopsInPoints(points)
  const stats = _computeStats(points, span, stops)
  return { device_id: deviceId, start, end, points, stats, stops }
}

function _emptyStats(span) {
  return {
    total_distance_m: 0,
    total_duration_s: Math.floor(span / 1000),
    floor_switches: 0,
    area_dwell_top: [],
    avg_speed_mps: 0,
    max_speed_mps: 0,
  }
}

/**
 * 按模板生成 trajectory points.
 * 4 个模板对应 mock 4 个设备的演示场景, spec §4.2.
 */
function _generateTemplate(template, mock, startTs, endTs) {
  const span = endTs - startTs
  const N = 80  // 总点数
  const points = []

  // 2026-06-02: legs 模板 — 按 mock.legs 顺序走段 (indoor 跨楼层 / outdoor), 各设备独立路径
  if (template === 'legs') return _generateLegsTemplate(mock, startTs, endTs, N)

  if (template === 'outdoor-loop') {
    // 全程 outdoor, 在 mock.base 附近巡回 (圆形 radius ~80m)
    const cx = mock.base.lng, cy = mock.base.lat
    for (let i = 0; i < N; i++) {
      const ts = new Date(startTs + (span * i) / N).toISOString()
      const angle = (i / N) * Math.PI * 2
      points.push({
        ts,
        mode: 'outdoor',
        outdoor: {
          lng: cx + Math.cos(angle) * 0.0008,
          lat: cy + Math.sin(angle) * 0.0008,
        },
      })
    }
  } else if (template === 'out-in-out') {
    // outdoor 5min → indoor (area 8 floor 18) 长停 → outdoor 5min
    // 比例: outdoor 25% / indoor 50% / outdoor 25%
    const outdoorCx = mock.base.lng, outdoorCy = mock.base.lat
    for (let i = 0; i < N; i++) {
      const ts = new Date(startTs + (span * i) / N).toISOString()
      const t = i / N
      if (t < 0.25) {
        // outdoor 段 1: 向 area 8 走
        const p = t / 0.25
        points.push({
          ts,
          mode: 'outdoor',
          outdoor: {
            lng: outdoorCx + p * 0.0004,
            lat: outdoorCy - p * 0.0003,
          },
        })
      } else if (t < 0.75) {
        // indoor 段
        const p = (t - 0.25) / 0.5
        points.push({
          ts,
          mode: 'indoor',
          indoor: {
            area_id: 8, area_name: '测试区域',
            floor_id: 18, floor_label: 'Default1',
            x: 50 + p * 100,   // 50→150 m (264m 总宽)
            y: 40 + Math.sin(p * Math.PI * 2) * 20,  // 上下波动
          },
        })
      } else {
        // outdoor 段 2: 出来回程
        const p = (t - 0.75) / 0.25
        points.push({
          ts,
          mode: 'outdoor',
          outdoor: {
            lng: outdoorCx + 0.0004 - p * 0.0006,
            lat: outdoorCy - 0.0003 + p * 0.0005,
          },
        })
      }
    }
  } else if (template === 'indoor-cross-floor') {
    // 2026-06-01: 全程 indoor (area 10 真实图纸区域), 跨 3 楼层 (1F 24 → 2F 25 → 3F 21)
    const floors = [
      { id: 24, label: '1F' },
      { id: 25, label: '2F' },
      { id: 21, label: '3F' },
    ]
    for (let i = 0; i < N; i++) {
      const ts = new Date(startTs + (span * i) / N).toISOString()
      const t = i / N
      const floorIdx = Math.min(2, Math.floor(t * 3))
      const fp = (t * 3) - floorIdx  // 0-1 within floor
      points.push({
        ts,
        mode: 'indoor',
        indoor: {
          area_id: 10, area_name: '真实图纸区域',
          floor_id: floors[floorIdx].id,
          floor_label: floors[floorIdx].label,
          // area10 ≈ 86×61m, 约束在图纸内
          x: 15 + fp * 55,
          y: 30 + Math.cos(fp * Math.PI * 2) * 16,
        },
      })
    }
  } else if (template === 'long-dwell') {
    // outdoor 短(10%) → indoor 长停 (60%) → outdoor 短(30%)
    const outdoorCx = mock.base.lng || 121.3775
    const outdoorCy = mock.base.lat || 31.2780
    const dwellX = 45, dwellY = 35   // area10 图纸内 (≈86×61m)
    for (let i = 0; i < N; i++) {
      const ts = new Date(startTs + (span * i) / N).toISOString()
      const t = i / N
      if (t < 0.1) {
        const p = t / 0.1
        points.push({
          ts,
          mode: 'outdoor',
          outdoor: {
            lng: outdoorCx + p * 0.0002,
            lat: outdoorCy + p * 0.0001,
          },
        })
      } else if (t < 0.7) {
        // 长停: 几乎不动 + 微抖
        points.push({
          ts,
          mode: 'indoor',
          indoor: {
            area_id: 10, area_name: '真实图纸区域',   // 2026-06-01: 长停在真实区域 6F
            floor_id: 26, floor_label: '6F',
            x: dwellX + (Math.random() - 0.5) * 2,
            y: dwellY + (Math.random() - 0.5) * 2,
          },
        })
      } else {
        const p = (t - 0.7) / 0.3
        points.push({
          ts,
          mode: 'outdoor',
          outdoor: {
            lng: outdoorCx + 0.0002 + p * 0.0005,
            lat: outdoorCy + 0.0001 - p * 0.0002,
          },
        })
      }
    }
  }

  return points
}

/**
 * 2026-06-02: legs 模板生成器 — 按 mock.legs 顺序分段, 每段按 w 占比分配点数, 段内线性插值.
 * leg: indoor { floor, label, x0,y0,x1,y1, w } | outdoor { out:true, lng0,lat0,lng1,lat1, w }
 */
function _generateLegsTemplate(mock, startTs, endTs, N) {
  const span = endTs - startTs
  const legs = mock.legs || []
  const points = []
  if (!legs.length) return points
  const totalW = legs.reduce((s, l) => s + (l.w || 1), 0) || 1
  // 累计分数边界
  let acc = 0
  const bounds = legs.map(l => {
    const start = acc
    acc += (l.w || 1) / totalW
    return { l, start, end: acc }
  })
  for (let i = 0; i < N; i++) {
    const t = N > 1 ? i / (N - 1) : 0   // 0..1 闭区间, 末点到达终点
    const ts = new Date(startTs + span * t).toISOString()
    const seg = bounds.find(b => t <= b.end + 1e-9) || bounds[bounds.length - 1]
    const local = seg.end > seg.start ? (t - seg.start) / (seg.end - seg.start) : 0
    const l = seg.l
    if (l.out) {
      points.push({
        ts, mode: 'outdoor',
        outdoor: {
          lng: l.lng0 + (l.lng1 - l.lng0) * local,
          lat: l.lat0 + (l.lat1 - l.lat0) * local,
        },
      })
    } else {
      points.push({
        ts, mode: 'indoor',
        indoor: {
          area_id: mock.base.area_id, area_name: mock.base.area_name,
          floor_id: l.floor, floor_label: l.label,
          x: l.x0 + (l.x1 - l.x0) * local,
          y: l.y0 + (l.y1 - l.y0) * local,
        },
      })
    }
  }
  return points
}

/**
 * Mock 简化停留点检测: 找连续 ≥ 8 个点位置变化 <3m 的区段.
 * 真实 detection 在 trajectoryStats.js (客户端做), 此处 mock 内置避免空 stops 数组.
 */
function _detectStopsInPoints(points) {
  const stops = []
  let i = 0
  while (i < points.length) {
    if (points[i].mode !== 'indoor') { i++; continue }
    const startI = i
    let j = i + 1
    while (j < points.length && points[j].mode === 'indoor' &&
      Math.abs(points[j].indoor.x - points[startI].indoor.x) < 3 &&
      Math.abs(points[j].indoor.y - points[startI].indoor.y) < 3) {
      j++
    }
    if (j - startI >= 8) {
      stops.push({
        start_ts: points[startI].ts,
        end_ts: points[j - 1].ts,
        duration_s: Math.floor((new Date(points[j - 1].ts) - new Date(points[startI].ts)) / 1000),
        mode: 'indoor',
        indoor: { ...points[startI].indoor },
      })
    }
    i = j
  }
  return stops
}

/**
 * Mock 简化统计: 真实 stats 在 trajectoryStats.js 算, 这里给个粗略值.
 */
function _computeStats(points, span, stops) {
  // 总距离: outdoor 段 Haversine 逐对累加 (km/m), indoor 段 米坐标欧氏距离累加
  let total_distance_m = 0
  let max_speed = 0
  for (let i = 1; i < points.length; i++) {
    const p1 = points[i - 1], p2 = points[i]
    if (p1.mode !== p2.mode) continue
    let d = 0
    if (p1.mode === 'outdoor' && p1.outdoor && p2.outdoor) {
      d = _haversine(p1.outdoor, p2.outdoor)
    } else if (p1.mode === 'indoor' && p1.indoor && p2.indoor && p1.indoor.floor_id === p2.indoor.floor_id) {
      d = Math.hypot(p2.indoor.x - p1.indoor.x, p2.indoor.y - p1.indoor.y)
    }
    total_distance_m += d
    const dt = (new Date(p2.ts) - new Date(p1.ts)) / 1000
    if (dt > 0) max_speed = Math.max(max_speed, d / dt)
  }
  const total_duration_s = Math.floor(span / 1000)
  // 跨楼层
  let floor_switches = 0
  for (let i = 1; i < points.length; i++) {
    if (points[i - 1].mode === 'indoor' && points[i].mode === 'indoor'
      && points[i - 1].indoor.floor_id !== points[i].indoor.floor_id) {
      floor_switches++
    }
  }
  // 区域停留 (按 area_id 累计时长)
  const dwell = {}
  for (let i = 1; i < points.length; i++) {
    if (points[i].mode !== 'indoor') continue
    const aid = points[i].indoor.area_id
    const dt = (new Date(points[i].ts) - new Date(points[i - 1].ts)) / 1000
    dwell[aid] = (dwell[aid] || { area_id: aid, area_name: points[i].indoor.area_name, duration_s: 0 })
    dwell[aid].duration_s += dt
  }
  const area_dwell_top = Object.values(dwell).sort((a, b) => b.duration_s - a.duration_s).slice(0, 5)
  return {
    total_distance_m,
    total_duration_s,
    floor_switches,
    area_dwell_top,
    avg_speed_mps: total_duration_s ? total_distance_m / total_duration_s : 0,
    max_speed_mps: max_speed,
  }
}

function _haversine(a, b) {
  const R = 6371000  // 地球半径 m
  const dLat = (b.lat - a.lat) * Math.PI / 180
  const dLng = (b.lng - a.lng) * Math.PI / 180
  const A = Math.sin(dLat / 2) ** 2 + Math.cos(a.lat * Math.PI / 180) * Math.cos(b.lat * Math.PI / 180) * Math.sin(dLng / 2) ** 2
  return R * 2 * Math.atan2(Math.sqrt(A), Math.sqrt(1 - A))
}

/**
 * Sprint 2A: 批量查询多目标 trajectory.
 * 走 Promise.all 并发拉, 等真后端 batch 端点落地无缝切.
 */
async function getTrajectoriesBatch(projectId, deviceIds, { start, end, simplify = true, epsilon_m = 1.0 } = {}) {
  const trajectories = await Promise.all(
    (deviceIds || []).map(id => getTrajectory(id, { start, end, simplify, epsilon_m }))
  )
  return { start, end, results: trajectories }
}

/** 项目级统计 — 从 MOCK_DEVICES 派生, 避免硬编码不一致 */
async function getProjectStats(projectId) {
  const outdoorCount = MOCK_DEVICES.filter(d => d.mode === 'outdoor').length
  const indoorCount = MOCK_DEVICES.filter(d => d.mode === 'indoor').length
  // 简单 sparkline 数据 (12 点, online 稳定 + alarm 抖动)
  const now = Date.now()
  const series = []
  for (let i = 11; i >= 0; i--) {
    series.push({
      ts: new Date(now - i * 5 * 60_000).toISOString(),
      online: MOCK_DEVICES.length - (i % 3 === 0 ? 1 : 0),
      alarm: i % 4 === 0 ? 1 : 0,
    })
  }
  return {
    ts: new Date().toISOString(),
    overview: { online: MOCK_DEVICES.length, offline: 0, alarm: 0 },
    areas: [
      { area_id: 8, area_name: '测试区域', device_count: indoorCount, alarm_count: 0, online_rate: 1.0, alarm_severity: 'normal' },
      { area_id: 0, area_name: '室外', device_count: outdoorCount, alarm_count: 0, online_rate: 1.0, alarm_severity: 'normal' },
    ],
    timeseries_1h: series,
  }
}

async function getProjectPresence(projectId) {
  const talkies = MOCK_DEVICES  // all 4 mock devices are talkies
  const onlineN = talkies.length
  const offlineN = 2  // mock fixed offline count
  const now = Date.now()
  function makeSeries(base) {
    const arr = []
    for (let i = 11; i >= 0; i--) {
      arr.push({
        ts: new Date(now - i * 5 * 60_000).toISOString(),
        online: Math.max(0, base + Math.round(Math.sin(i / 2) * 2)),
      })
    }
    return arr
  }
  return {
    ts: new Date().toISOString(),
    overview: { online: onlineN, offline: offlineN },
    areas: [
      { area_id: 8, area_name: '测试区域', online_count: Math.floor(onlineN / 2), series: makeSeries(Math.floor(onlineN / 2)) },
      { area_id: null, area_name: '室外', online_count: Math.ceil(onlineN / 2),  series: makeSeries(Math.ceil(onlineN / 2)) },
    ],
  }
}

export const mockPositionsService = {
  getPosition,
  getSnapshot,
  streamPositions,
  getTrajectory,
  getTrajectoriesBatch,
  getProjectStats,
  getProjectPresence,   // RTP 定位分布
}
