<!-- src/components/patrol/SyncDevicesDialog.vue -->
<!-- Task 2.3: 同步设备 dialog — imports beacon devices, creates device-sourced checkpoints -->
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

          <!-- Body -->
          <div class="dialog-body">
            <!-- Loading state -->
            <div v-if="loading" class="state-loading">
              <span class="spin-icon">⟳</span>
              <span>加载中…</span>
            </div>

            <!-- Loaded -->
            <div v-else class="body-content">
              <!-- Summary bar -->
              <div class="summary-bar">
                <span class="sum-item sum-new">新增 <strong>{{ newDevices.length }}</strong></span>
                <span class="sum-sep">·</span>
                <span class="sum-item sum-synced">已同步 <strong>{{ syncedDevices.length }}</strong></span>
                <template v-if="removedCheckpoints.length">
                  <span class="sum-sep">·</span>
                  <span class="sum-item sum-removed">已移除 <strong>{{ removedCheckpoints.length }}</strong></span>
                </template>
              </div>

              <!-- Empty state -->
              <div v-if="!newDevices.length && !syncedDevices.length && !removedCheckpoints.length" class="empty-hint">
                暂无可同步设备
              </div>

              <!-- Device list -->
              <div v-else class="device-list">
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
          </div>

          <!-- Footer -->
          <div class="dialog-footer">
            <button class="btn-secondary" @click="close">取消</button>
            <button class="btn-primary" :disabled="saving || !checkedIds.length" @click="doSync">
              {{ saving ? '同步中…' : (checkedIds.length ? ('确认同步 (' + checkedIds.length + ')') : '确认同步') }}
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

// ─── state ───────────────────────────────────────────────────────────────────
const loading = ref(false)
const saving  = ref(false)

const beaconDevs  = ref([])
const existingCps = ref([])
const checkedIds  = ref([])

// ─── computed groups ──────────────────────────────────────────────────────────
// device_id set from existing device-sourced checkpoints
const existingDeviceIdSet = computed(() => {
  const s = new Set()
  for (const cp of existingCps.value) {
    if (cp.source_type === 'device' && cp.device_id) s.add(cp.device_id)
  }
  return s
})

// live beacon device id set
const liveDeviceIdSet = computed(() => {
  const s = new Set()
  for (const d of beaconDevs.value) s.add(d.id)
  return s
})

// New: beacon devices with no existing checkpoint
const newDevices = computed(() =>
  beaconDevs.value.filter(d => !existingDeviceIdSet.value.has(d.id))
)

// Synced: beacon devices that already have a checkpoint
const syncedDevices = computed(() =>
  beaconDevs.value.filter(d => existingDeviceIdSet.value.has(d.id))
)

// Removed: existing device-checkpoints whose device no longer in beacon list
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

// ─── load on open ─────────────────────────────────────────────────────────────
async function loadData() {
  loading.value = true
  beaconDevs.value  = []
  existingCps.value = []
  checkedIds.value  = []
  try {
    const [devs, cps] = await Promise.all([
      refData.beaconDevices(),
      patrolApi.checkpoints.list(),
    ])
    beaconDevs.value  = devs
    existingCps.value = cps
    // default-check all new devices
    checkedIds.value  = newDevices.value.map(d => d.id)
  } catch (e) {
    console.error('[SyncDevicesDialog] loadData', e)
  } finally {
    loading.value = false
  }
}

watch(() => props.visible, (v) => {
  if (v) {
    loadData()
  } else {
    beaconDevs.value  = []
    existingCps.value = []
    checkedIds.value  = []
  }
})

// ─── sync action ──────────────────────────────────────────────────────────────
async function doSync() {
  if (!checkedIds.value.length) return
  saving.value = true
  try {
    const toCreate = newDevices.value.filter(d => checkedIds.value.includes(d.id))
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

/* Loading */
.state-loading {
  display: flex; align-items: center; justify-content: center;
  gap: 8px; padding: 48px 0;
  color: var(--text-3); font-size: 14px;
}
.spin-icon {
  display: inline-block; font-size: 20px;
  animation: spin 1s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

/* Summary bar */
.summary-bar {
  display: flex; align-items: center; gap: 8px;
  margin-bottom: 14px; font-size: 13px;
}
.sum-item strong { font-weight: 700; }
.sum-new strong     { color: #16a34a; }
.sum-synced strong  { color: #2563eb; }
.sum-removed strong { color: #dc2626; }
.sum-sep { color: var(--text-3); }

/* Empty */
.empty-hint {
  text-align: center; padding: 40px 0;
  color: var(--text-3); font-size: 14px;
}

/* Device list */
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
