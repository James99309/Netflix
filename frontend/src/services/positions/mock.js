/**
 * 定位 service Mock 实现 — Sprint 0 阶段为前端 Sprint 1/2 开发提供假数据.
 * 阶段 2 后端 Mock 推流器落地后, 通过 VITE_USE_POSITIONS_MOCK=0 切到 http.js 实现.
 */

// Sprint 1 修订: outdoor 坐标对齐真实"测试区域" (area_id=8) 周边, indoor 设备绑定 area_id=8/floor_id=18 (Default1)
const MOCK_DEVICES = [
  { device_id: 101, name: 'Mock 对讲机-A-01', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'outdoor', base: { lng: 121.3770, lat: 31.2783 } },
  { device_id: 102, name: 'Mock 对讲机-A-02', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'outdoor', base: { lng: 121.3775, lat: 31.2780 } },
  // Default1 楼层 3200x2000 px / scale 12.1 px/m = 264m x 165m. 放在中心区域 (130, 80) 显眼些
  { device_id: 103, name: 'Mock 对讲机-B-01', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor', base: { area_id: 8, area_name: '测试区域', floor_id: 18, floor_label: 'Default1', x: 130.0, y: 80.0 } },
  { device_id: 104, name: 'Mock 对讲机-B-02', product_type_id: 0, icon_asset: null, is_alive: true, alarm_active: false, mode: 'indoor', base: { area_id: 8, area_name: '测试区域', floor_id: 18, floor_label: 'Default1', x: 140.0, y: 90.0 } },
]

/** 给 RealtimePositioning 拿 mock device meta, 合成 ghost device 用 */
export function getMockDeviceMeta() {
  return MOCK_DEVICES.map(d => ({
    device_id: d.device_id,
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
  // 生成假轨迹: 起点 outdoor, 中段 indoor F3, 结尾回 outdoor
  const startTs = new Date(start).getTime()
  const endTs = new Date(end).getTime()
  const span = endTs - startTs
  const N = 60
  const points = []
  for (let i = 0; i < N; i++) {
    const ts = new Date(startTs + (span * i) / N).toISOString()
    if (i < N / 3) {
      points.push({
        ts,
        mode: 'outdoor',
        outdoor: { lng: 121.4737 + i * 0.0001, lat: 31.2304 + i * 0.0001 },
      })
    } else if (i < (2 * N) / 3) {
      points.push({
        ts,
        mode: 'indoor',
        indoor: {
          area_id: 5, area_name: 'A 楼',
          floor_id: 12, floor_label: 'F3',
          x: 10 + (i - N / 3) * 0.5,
          y: 10 + (i - N / 3) * 0.3,
        },
      })
    } else {
      points.push({
        ts,
        mode: 'outdoor',
        outdoor: {
          lng: 121.4737 + (N - i) * 0.0001,
          lat: 31.2304 + (N - i) * 0.0001,
        },
      })
    }
  }
  return {
    device_id: deviceId,
    start, end,
    points,
    stats: {
      total_distance_m: 1234.5,
      total_duration_s: Math.floor((endTs - startTs) / 1000),
      floor_switches: 2,
      area_dwell_top: [
        { area_id: 5, area_name: 'A 楼', duration_s: Math.floor((endTs - startTs) / 3000) },
      ],
      avg_speed_mps: 0.8,
      max_speed_mps: 3.2,
    },
    stops: [
      {
        start_ts: new Date(startTs + span * 0.4).toISOString(),
        end_ts: new Date(startTs + span * 0.5).toISOString(),
        duration_s: Math.floor((span * 0.1) / 1000),
        mode: 'indoor',
        indoor: { area_id: 5, area_name: 'A 楼', floor_id: 12, floor_label: 'F3', x: 23, y: 18 },
      },
    ],
  }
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

export const mockPositionsService = {
  getPosition,
  getSnapshot,
  streamPositions,
  getTrajectory,
  getProjectStats,
}
