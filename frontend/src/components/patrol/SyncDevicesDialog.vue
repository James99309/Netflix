<!-- src/components/patrol/SyncDevicesDialog.vue -->
<!-- Task 2R.4: 同步设备 dialog — progress animation → result summary → details-on-demand -->
<template>
  <Teleport to="body">
    <Transition name="dialog">
      <div v-if="visible" class="dialog-mask" @click.self="close">
        <div class="sync-dev-dialog">
          <!-- Header -->
          <div class="dialog-header">
            <h3>同步设备点位</h3>
            <button class="icon-btn" @click="close">✕</button>
          </div>

          <!-- Body: syncing phase -->
          <div v-if="phase === 'syncing'" class="dialog-body">
            <div class="state-syncing">
              <div class="css-spinner"></div>
              <p class="syncing-text">正在从设备管理同步蓝牙定位天线/标签…</p>
            </div>
          </div>

          <!-- Body: result phase -->
          <div v-else class="dialog-body">
            <!-- Result summary -->
            <div class="result-summary">
              <span class="result-check">✓</span>
              <span class="sum-item sum-new">新增 <strong>{{ newDevices.length }}</strong></span>
              <span class="sum-sep">·</span>
              <span class="sum-item sum-synced">已同步 <strong>{{ syncedDevices.length }}</strong></span>
              <template v-if="removedCheckpoints.length">
                <span class="sum-sep">·</span>
                <span class="sum-item sum-removed">已移除 <strong>{{ removedCheckpoints.length }}</strong></span>
              </template>
              <button class="toggle-details-btn" @click="showDetails = !showDetails">
                {{ showDetails ? '收起详情' : '查看详情' }}
                <span class="toggle-arrow" :class="{ 'arrow-up': showDetails }">▾</span>
              </button>
            </div>

            <!-- Empty state (no devices at all) -->
            <div v-if="!newDevices.length && !syncedDevices.length && !removedCheckpoints.length" class="empty-hint">
              暂无可同步设备
            </div>

            <!-- Details section (toggled) -->
            <div v-if="showDetails" class="device-list">
              <!-- Select-all row (only when there are new devices) -->
              <div v-if="newDevices.length" class="list-section-title">
                <label class="row-check-label">
                  <input type="checkbox" :checked="allNewChecked" :indeterminate.prop="someNewChecked && !allNewChecked" @change="toggleSelectAll" />
                  <span>新增设备（{{ newDevices.length }}）— 勾选后将创建点位</span>
                </label>
              </div>

              <!-- New devices rows -->
              <div v-for="dev in newDevices" :key="dev.id" class="device-row row-new">
                <label class="row-check-label">
                  <input type="checkbox" :value="dev.id" v-model="checkedIds" />
                  <span class="type-badge badge-new">新增</span>
                  <span class="dev-name">{{ dev.name }}</span>
                  <span class="dev-region muted">{{ dev.region || '—' }}</span>
                  <span class="dev-uuid muted mono">{{ dev.beacon_uuid || dev.id }}</span>
                </label>
              </div>

              <!-- Synced section -->
              <div v-if="syncedDevices.length" class="list-section-title muted">已同步设备（{{ syncedDevices.length }}）</div>
              <div v-for="dev in syncedDevices" :key="dev.id" class="device-row row-synced">
                <span class="row-check-placeholder"></span>
                <span class="type-badge badge-synced">已同步</span>
                <span class="dev-name muted">{{ dev.name }}</span>
                <span class="dev-region muted">{{ dev.region || '—' }}</span>
                <span class="dev-uuid muted mono">{{ dev.beacon_uuid || dev.id }}</span>
              </div>

              <!-- Removed section -->
              <div v-if="removedCheckpoints.length" class="list-section-title warning-title">已移除设备的点位（建议清理）</div>
              <div v-for="cp in removedCheckpoints" :key="cp.id" class="device-row row-removed">
                <span class="row-check-placeholder"></span>
                <span class="type-badge badge-removed">已移除</span>
                <span class="dev-name muted">{{ cp.name }}</span>
                <span class="dev-region muted">{{ cp.region || '—' }}</span>
                <span class="dev-uuid muted mono">{{ cp.device_id }}</span>
              </div>
            </div>
          </div>

          <!-- Footer -->
          <div class="dialog-footer">
            <button class="btn-secondary" @click="close">取消</button>
            <button
              class="btn-primary"
              :disabled="phase === 'syncing' || saving || syncCount === 0"
              @click="doSync"
            >
              {{ saving ? '同步中…' : syncBtnLabel }}
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { refData } from '../../services/patrol/refData'
import { patrolApi } from '../../api/patrol'

const props = defineProps({
  visible: { type: Boolean, default: false },
})
const emit = defineEmits(['update:visible', 'synced'])

// ─── phase: 'syncing' | 'result' ─────────────────────────────────────────────
const phase       = ref('syncing')
const showDetails = ref(false)
const saving      = ref(false)

const beaconDevs  = ref([])
const existingCps = ref([])
const checkedIds  = ref([])

// ─── computed groups ──────────────────────────────────────────────────────────
const existingDeviceIdSet = computed(() => {
  const s = new Set()
  for (const cp of existingCps.value) {
    if (cp.source_type === 'device' && cp.device_id) s.add(cp.device_id)
  }
  return s
})

const liveDeviceIdSet = computed(() => {
  const s = new Set()
  for (const d of beaconDevs.value) s.add(d.id)
  return s
})

const newDevices = computed(() =>
  beaconDevs.value.filter(d => !existingDeviceIdSet.value.has(d.id))
)

const syncedDevices = computed(() =>
  beaconDevs.value.filter(d => existingDeviceIdSet.value.has(d.id))
)

const removedCheckpoints = computed(() =>
  existingCps.value.filter(cp =>
    cp.source_type === 'device' && cp.device_id && !liveDeviceIdSet.value.has(cp.device_id)
  )
)

// Select-all helpers
const allNewChecked = computed(() =>
  newDevices.value.length > 0 &&
  newDevices.value.every(d => checkedIds.value.includes(d.id))
)
const someNewChecked = computed(() =>
  newDevices.value.some(d => checkedIds.value.includes(d.id))
)

function toggleSelectAll() {
  if (allNewChecked.value) {
    checkedIds.value = []
  } else {
    checkedIds.value = newDevices.value.map(d => d.id)
  }
}

// sync button: when details collapsed all new; when details expanded only checked
const syncCount = computed(() => {
  if (showDetails.value) return checkedIds.value.length
  return newDevices.value.length
})

const syncBtnLabel = computed(() => {
  if (syncCount.value === 0) return '确认同步'
  return '确认同步 (' + syncCount.value + ')'
})

// ─── load on open with minimum animation duration ─────────────────────────────
const MIN_SYNC_MS = 700

async function loadData() {
  phase.value       = 'syncing'
  showDetails.value = false
  beaconDevs.value  = []
  existingCps.value = []
  checkedIds.value  = []

  const [dataResult] = await Promise.all([
    (async () => {
      try {
        const [devs, cps] = await Promise.all([
          refData.beaconDevices(),
          patrolApi.checkpoints.list(),
        ])
        return { devs, cps }
      } catch (e) {
        console.error('[SyncDevicesDialog] loadData', e)
        return { devs: [], cps: [] }
      }
    })(),
    new Promise(resolve => setTimeout(resolve, MIN_SYNC_MS)),
  ])

  beaconDevs.value  = dataResult.devs
  existingCps.value = dataResult.cps
  // default-check all new devices
  checkedIds.value  = newDevices.value.map(d => d.id)
  phase.value = 'result'
}

watch(() => props.visible, (v) => {
  if (v) {
    loadData()
  } else {
    phase.value       = 'syncing'
    showDetails.value = false
    beaconDevs.value  = []
    existingCps.value = []
    checkedIds.value  = []
  }
})

// ─── sync action ──────────────────────────────────────────────────────────────
async function doSync() {
  // When details collapsed: sync all new; when details expanded: sync only checked
  const idsToSync = showDetails.value
    ? checkedIds.value
    : newDevices.value.map(d => d.id)

  if (!idsToSync.length) return
  saving.value = true
  try {
    const toCreate = newDevices.value.filter(d => idsToSync.includes(d.id))
    for (const dev of toCreate) {
      await patrolApi.checkpoints.create({
        name: dev.name,
        code: '',
        region: dev.region || '',
        source_type: 'device',
        point_type: 'outdoor',
        map_type: 'outdoor_gps',
        device_id: dev.id,
        beacon_uuid: dev.beacon_uuid || '',
        latitude: dev.latitude ?? null,
        longitude: dev.longitude ?? null,
        radius: 10,
        status: 'enabled',
      })
    }
    emit('synced')
    close()
  } catch (e) {
    console.error('[SyncDevicesDialog] doSync', e)
  } finally {
    saving.value = false
  }
}

function close() {
  emit('update:visible', false)
}
</script>

<style scoped>
/* ─── Overlay ─────────────────────────────────────────────────────────────── */
.dialog-mask {
  position: fixed; inset: 0;
  background: rgba(0, 0, 0, 0.35);
  backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
  z-index: 700;
}

/* ─── Dialog panel ────────────────────────────────────────────────────────── */
.sync-dev-dialog {
  background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 560px; max-width: 94vw;
  max-height: 80vh;
  display: flex; flex-direction: column;
  overflow: hidden;
}

/* ─── Header ──────────────────────────────────────────────────────────────── */
.dialog-header {
  flex-shrink: 0;
  display: flex; align-items: center; justify-content: space-between;
  padding: 16px 24px;
  border-bottom: 1px solid var(--border);
}
.dialog-header h3 { font-size: 15px; font-weight: 600; margin: 0; }
.icon-btn {
  width: 28px; height: 28px; border: none; background: none;
  border-radius: 4px; cursor: pointer; font-size: 14px;
  display: flex; align-items: center; justify-content: center;
  color: var(--text-3);
}
.icon-btn:hover { background: var(--surface); color: var(--text); }

/* ─── Body ────────────────────────────────────────────────────────────────── */
.dialog-body {
  flex: 1; overflow-y: auto;
  padding: 20px 24px;
}

/* ─── Syncing phase ───────────────────────────────────────────────────────── */
.state-syncing {
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 16px; padding: 52px 0;
  color: var(--text-3);
}

.css-spinner {
  width: 36px; height: 36px;
  border: 3px solid var(--border);
  border-top-color: var(--text);
  border-radius: 50%;
  animation: sd-spin 0.8s linear infinite;
}

@keyframes sd-spin {
  to { transform: rotate(360deg); }
}

.syncing-text {
  font-size: 13.5px; color: var(--text-3);
  margin: 0; text-align: center;
}

/* ─── Result summary bar ──────────────────────────────────────────────────── */
.result-summary {
  display: flex; align-items: center; flex-wrap: wrap; gap: 8px;
  margin-bottom: 14px; font-size: 13px;
}

.result-check {
  font-size: 15px; font-weight: 700;
  color: #16a34a; flex-shrink: 0;
}

.sum-item strong { font-weight: 700; }
.sum-new strong     { color: #16a34a; }
.sum-synced strong  { color: #2563eb; }
.sum-removed strong { color: #dc2626; }
.sum-sep { color: var(--text-3); }

.toggle-details-btn {
  margin-left: auto;
  border: 1px solid var(--border);
  background: var(--white);
  border-radius: var(--radius-btn);
  padding: 3px 10px;
  font-size: 12px; color: var(--text-3);
  cursor: pointer;
  display: flex; align-items: center; gap: 3px;
  transition: background 0.15s;
}
.toggle-details-btn:hover { background: var(--surface); color: var(--text); }

.toggle-arrow {
  display: inline-block;
  transition: transform 0.2s;
}
.toggle-arrow.arrow-up { transform: rotate(180deg); }

/* ─── Empty ───────────────────────────────────────────────────────────────── */
.empty-hint {
  text-align: center; padding: 40px 0;
  color: var(--text-3); font-size: 14px;
}

/* ─── Device list ─────────────────────────────────────────────────────────── */
.device-list { display: flex; flex-direction: column; gap: 2px; }

.list-section-title {
  font-size: 12px; font-weight: 600; color: var(--text-3);
  letter-spacing: 0.3px;
  padding: 10px 0 4px;
  border-bottom: 1px solid var(--border-light);
  margin-bottom: 4px;
}
.warning-title { color: #d97706; }

.device-row {
  display: flex; align-items: center; gap: 10px;
  padding: 7px 8px; border-radius: var(--radius-sm);
  font-size: 13px;
}
.device-row:hover { background: var(--surface); }

.row-check-label {
  display: flex; align-items: center; gap: 10px;
  cursor: pointer; flex: 1; min-width: 0;
}
.row-check-label input[type="checkbox"] { flex-shrink: 0; cursor: pointer; }
.row-check-placeholder { width: 16px; flex-shrink: 0; }

/* Type badges */
.type-badge {
  flex-shrink: 0;
  display: inline-flex; align-items: center;
  padding: 2px 7px; border-radius: 10px;
  font-size: 11px; font-weight: 600;
}
.badge-new     { background: #dcfce7; color: #16a34a; }
.badge-synced  { background: #dbeafe; color: #2563eb; }
.badge-removed { background: #fee2e2; color: #dc2626; }

/* Name / region / uuid */
.dev-name   { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.dev-region { flex-shrink: 0; font-size: 12px; }
.dev-uuid   { flex-shrink: 0; font-size: 11.5px; max-width: 140px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.muted { color: var(--text-3); }
.mono  { font-family: var(--font-num, monospace); }

/* ─── Footer ──────────────────────────────────────────────────────────────── */
.dialog-footer {
  flex-shrink: 0;
  display: flex; justify-content: flex-end; gap: 12px;
  padding: 14px 24px;
  border-top: 1px solid var(--border);
  background: var(--surface);
}
.btn-secondary,
.btn-primary {
  padding: 8px 18px; border-radius: var(--radius-btn);
  font-size: 13.5px; font-family: var(--font-cn);
  cursor: pointer; transition: all var(--duration) var(--ease);
  border: 1px solid transparent;
}
.btn-secondary { background: var(--white); color: var(--text); border-color: var(--border); }
.btn-secondary:hover { background: var(--surface); }
.btn-primary { background: var(--text); color: var(--white); font-weight: 600; }
.btn-primary:hover:not(:disabled) { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.4; cursor: not-allowed; }

/* ─── Transition ──────────────────────────────────────────────────────────── */
.dialog-enter-active { transition: all 0.2s var(--ease, ease); }
.dialog-leave-active { transition: all 0.15s var(--ease, ease); }
.dialog-enter-from, .dialog-leave-to { opacity: 0; }
.dialog-enter-from .sync-dev-dialog { transform: scale(0.96); }
.dialog-leave-to .sync-dev-dialog   { transform: scale(0.96); }
</style>
