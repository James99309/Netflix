/**
 * 定位 service 层的类型契约 (JSDoc, 跟 spec §5 一致).
 * 不强制运行时校验, 仅给 IDE / 阅读者参考.
 */

/**
 * @typedef {Object} OutdoorPosition
 * @property {number} lng
 * @property {number} lat
 */

/**
 * @typedef {Object} IndoorPosition
 * @property {number} area_id
 * @property {string} area_name
 * @property {number} floor_id
 * @property {string} floor_label
 * @property {number} x  - 米, 楼层图原点
 * @property {number} y
 * @property {number} [nearest_beacon_id]
 * @property {string} [nearest_beacon_name]
 * @property {number} [distance_to_beacon_m]
 */

/**
 * @typedef {Object} DevicePosition
 * @property {number} device_id
 * @property {'outdoor'|'indoor'|'static'|'unknown'} mode
 * @property {string} ts                  - ISO timestamp
 * @property {OutdoorPosition} [outdoor]
 * @property {IndoorPosition} [indoor]
 * @property {'engine'|'static'} source
 * @property {boolean} is_stale
 */

/**
 * @typedef {Object} PositionSnapshot
 * @property {string} ts
 * @property {DevicePosition[]} items
 * @property {number} total
 */

/**
 * @typedef {Object} TrajectoryStats
 * @property {number} total_distance_m
 * @property {number} total_duration_s
 * @property {number} floor_switches
 * @property {{area_id:number, area_name:string, duration_s:number}[]} area_dwell_top
 * @property {number} avg_speed_mps
 * @property {number} max_speed_mps
 */

/**
 * @typedef {Object} TrajectoryStop
 * @property {string} start_ts
 * @property {string} end_ts
 * @property {number} duration_s
 * @property {'outdoor'|'indoor'} mode
 * @property {OutdoorPosition} [outdoor]
 * @property {IndoorPosition} [indoor]
 */

/**
 * @typedef {Object} TrajectoryResponse
 * @property {number} device_id
 * @property {string} start
 * @property {string} end
 * @property {Array<{ts:string, mode:string, outdoor?:OutdoorPosition, indoor?:IndoorPosition}>} points
 * @property {TrajectoryStats} stats
 * @property {TrajectoryStop[]} stops
 */

/**
 * SSE 事件类型 (跟 spec §5.1 一致):
 *   - position_update: { ts, items: DevicePosition[] }
 *   - position_lost:   { ts, device_id, last_known: DevicePosition }
 *   - keepalive:       (无 payload, SSE comment)
 */

export {} // 仅类型, 无运行时导出
