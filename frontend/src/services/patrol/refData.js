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
  beaconDevices: (projectId) => safe(async () => {
    const qs = projectId ? `?project_id=${projectId}` : ''
    const d = await api.get('/api/devices/positionable' + qs)
    const items = Array.isArray(d) ? d : (d.items || [])
    return items.filter(x =>
      ['天线', '信标'].includes(x.device_type) || /蓝牙/.test(x.name || ''))
  }, seed.checkpoints.filter(c => c.source_type === 'device').map(c => ({
    id: c.device_id, name: c.name, region: c.region, beacon_uuid: c.beacon_uuid,
    floor_id: c.floor_id, indoor_pos_x: c.indoor_pos_x, indoor_pos_y: c.indoor_pos_y, area_id: c.area_id,
  }))),
}
