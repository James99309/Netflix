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
  // 信标设备范围：蓝牙定位天线 + 蓝牙标签（用于同步设备生成巡更点）
  beaconDevices: () => safe(async () => {
    const d = await api.get('/api/devices')
    return (Array.isArray(d) ? d : (d.items || [])).filter(x =>
      /beacon|信标|蓝牙|定位天线|天线|标签|tag|antenna/i.test(x.type || x.product_type || '')
    )
  }, seed.checkpoints.filter(c => c.source_type === 'device').map(c => ({ id: c.device_id, name: c.name, region: c.region, beacon_uuid: c.beacon_uuid }))),
}
