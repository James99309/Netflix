// 5.13: 聚合显示项目级全局设置
//   - enabled / radiusM (聚合网格大小, 米) / minPxPerM (触发聚合的 px/m 阈值)
//   - 跨 FloorCalibrationView (设备地图标定页) + IndoorView (大屏室内模式) 共享同一份
//   - localStorage 持久化, key 以 projectId 区分; 切项目时 load() 重新读
import { defineStore } from 'pinia'
import { ref, watch } from 'vue'

const STORAGE_KEY = (pid) => `nf:cluster:${pid}`
const DEFAULTS = { enabled: false, radiusM: 30, minPxPerM: 10 }

export const useClusterSettings = defineStore('clusterSettings', () => {
  const projectId = ref(null)
  const enabled = ref(DEFAULTS.enabled)
  const radiusM = ref(DEFAULTS.radiusM)
  const minPxPerM = ref(DEFAULTS.minPxPerM)

  function load(pid) {
    if (!pid) {
      projectId.value = null
      enabled.value = DEFAULTS.enabled
      radiusM.value = DEFAULTS.radiusM
      minPxPerM.value = DEFAULTS.minPxPerM
      return
    }
    if (projectId.value === pid) return  // 已经是这个项目了, 别重读覆盖现场
    projectId.value = pid
    try {
      const raw = localStorage.getItem(STORAGE_KEY(pid))
      if (raw) {
        const o = JSON.parse(raw)
        enabled.value = !!o.enabled
        radiusM.value = Number(o.radiusM) > 0 ? Number(o.radiusM) : DEFAULTS.radiusM
        minPxPerM.value = Number(o.minPxPerM) > 0 ? Number(o.minPxPerM) : DEFAULTS.minPxPerM
        return
      }
    } catch (_) { /* ignore */ }
    enabled.value = DEFAULTS.enabled
    radiusM.value = DEFAULTS.radiusM
    minPxPerM.value = DEFAULTS.minPxPerM
  }

  function _save() {
    if (!projectId.value) return
    try {
      localStorage.setItem(STORAGE_KEY(projectId.value), JSON.stringify({
        enabled: enabled.value,
        radiusM: radiusM.value,
        minPxPerM: minPxPerM.value,
      }))
    } catch (_) { /* ignore quota */ }
  }

  // 任一字段变化 → 落盘
  watch([enabled, radiusM, minPxPerM], _save)

  return { projectId, enabled, radiusM, minPxPerM, load }
})
