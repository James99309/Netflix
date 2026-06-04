// src/services/patrol/refData.js
// 地图/人员/设备参考数据：优先真实接口，失败回落 seed。
import { api } from '../../api'
import { seed } from './mock/seed'

async function safe(fn, fallback) { try { const v = await fn(); return v ?? fallback } catch { return fallback } }

export const refData = {
  floors:    () => safe(() => api.get('/api/floors'), []),
  areas:     () => safe(() => api.get('/api/areas'), []),
  personnel: () => safe(() => api.get('/api/personnel'),
    Object.entries(seed.personnelName).map(([id, name]) => ({ id, name }))),
  // 信标设备范围：蓝牙定位天线 + 蓝牙标签（设备管理 positionable 接口，真实坐标）
  // to_dict 输出: 类型字段是 'type'（不是 'device_type'），坐标是 'indoorPos: [x, y]'（不是独立字段）
  beaconDevices: (projectId) => safe(async () => {
    const qs = projectId ? `?project_id=${projectId}` : ''
    const d = await api.get('/api/devices/positionable' + qs)
    const items = Array.isArray(d) ? d : (d.items || [])
    return items
      .filter(x => /蓝牙|天线|信标|标签/.test(x.type || '') || /蓝牙/.test(x.name || ''))
      .map(x => {
        const ip = Array.isArray(x.indoorPos) ? x.indoorPos : null
        return {
          ...x,
          indoor_pos_x: x.indoor_pos_x ?? (ip ? ip[0] : null),
          indoor_pos_y: x.indoor_pos_y ?? (ip ? ip[1] : null),
        }
      })
  }, seed.checkpoints.filter(c => c.source_type === 'device').map(c => ({
    id: c.device_id, name: c.name, region: c.region, beacon_uuid: c.beacon_uuid,
    floor_id: c.floor_id, indoor_pos_x: c.indoor_pos_x, indoor_pos_y: c.indoor_pos_y, area_id: c.area_id,
  }))),
  // 室外可关联设备：优先真实接口（有 position_lng/position_lat 的蓝牙类型），失败回落 seed.outdoorBeacons
  outdoorBeacons: (projectId) => safe(async () => {
    const qs = projectId ? `?project_id=${projectId}` : ''
    const d = await api.get('/api/devices/positionable' + qs)
    const items = Array.isArray(d) ? d : (d.items || [])
    const result = items
      .filter(x => (
        (/蓝牙|天线|信标|标签/.test(x.type || '') || /蓝牙/.test(x.name || '')) &&
        x.position_lng != null && x.position_lat != null
      ))
      .map(x => ({
        id: x.id,
        name: x.name || '',
        type: x.type || '',
        beacon_uuid: x.beacon_uuid || '',
        latitude: x.position_lat,
        longitude: x.position_lng,
        area_id: x.area_id ?? null,
      }))
    if (!result.length) throw new Error('empty')
    return result
  }, seed.outdoorBeacons),
}