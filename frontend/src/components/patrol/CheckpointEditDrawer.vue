<!--
  CheckpointEditDrawer.vue -- 巡更点 新增/编辑 右滑抽屉.
  props: visible(Boolean), checkpoint(Object|null), mode('create'|'edit'), pendingPos(Object|null)
  emits: update:visible, save(payload), cancel
-->
<template>
  <Teleport to="body">
    <Transition name="drawer-mask-fade">
      <div v-if="visible" class="ced-mask" @click.self="onCancel" />
    </Transition>
    <Transition name="drawer-slide-right">
      <aside v-if="visible" class="ced-panel" role="dialog" aria-modal="true">
        <header class="ced-header">
          <h3 class="ced-title">{{ mode === 'create' ? '新增巡更点' : '编辑巡更点' }}</h3>
          <button class="ced-close" type="button" @click="onCancel">
            <X :size="18" />
          </button>
        </header>
        <div class="ced-body">
          <form class="ced-form" @submit.prevent="onSave">

            <div class="ced-row">
              <label class="ced-label">名称 <span class="req">*</span></label>
              <input v-model="form.name" class="ced-input" placeholder="如：1号门" maxlength="50" />
            </div>

            <div class="ced-row">
              <label class="ced-label">编号</label>
              <input v-model="form.code" class="ced-input" placeholder="如：PT001" maxlength="20" />
            </div>

            <div class="ced-row">
              <label class="ced-label">区域</label>
              <input v-model="form.region" class="ced-input" placeholder="如：A区" maxlength="30" />
            </div>

            <div class="ced-row">
              <label class="ced-label">类型</label>
              <div class="ced-radio-group">
                <label class="ced-radio" :class="{ disabled: isDeviceSource }">
                  <input type="radio" v-model="form.point_type" value="outdoor" :disabled="isDeviceSource" />
                  <span>室外</span>
                </label>
                <label class="ced-radio" :class="{ disabled: isDeviceSource }">
                  <input type="radio" v-model="form.point_type" value="indoor" :disabled="isDeviceSource" />
                  <span>室内</span>
                </label>
              </div>
              <div v-if="isDeviceSource" class="ced-hint">设备信标来源，类型已锁定</div>
            </div>

            <div class="ced-row">
              <label class="ced-label">打卡半径 (m)</label>
              <input v-model.number="form.radius" type="number" min="1" max="500" step="1"
                     class="ced-input mono" placeholder="20" />
            </div>

            <div class="ced-row">
              <label class="ced-label">状态</label>
              <div class="ced-radio-group">
                <label class="ced-radio">
                  <input type="radio" v-model="form.status" value="enabled" />
                  <span>启用</span>
                </label>
                <label class="ced-radio">
                  <input type="radio" v-model="form.status" value="disabled" />
                  <span>停用</span>
                </label>
              </div>
            </div>

            <template v-if="isDeviceSource">
              <div class="ced-row">
                <label class="ced-label">关联设备</label>
                <span class="ced-value-ro">{{ form.device_id || '—' }}</span>
              </div>
              <div class="ced-row">
                <label class="ced-label">Beacon UUID</label>
                <span class="ced-value-ro mono">{{ form.beacon_uuid || '—' }}</span>
              </div>
            </template>

            <div v-if="coordDisplay" class="ced-row">
              <label class="ced-label">位置</label>
              <div class="ced-coord-box">
                <template v-if="coordDisplay.type === 'outdoor'">
                  <span class="ced-coord-item">经度 {{ coordDisplay.lng }}</span>
                  <span class="ced-coord-item">纬度 {{ coordDisplay.lat }}</span>
                </template>
                <template v-else>
                  <span class="ced-coord-item">{{ coordDisplay.floor_name || '室内' }}</span>
                  <span class="ced-coord-item">x={{ coordDisplay.x }} y={{ coordDisplay.y }}</span>
                </template>
                <span v-if="pendingPos" class="ced-coord-live">拖拽中…</span>
              </div>
            </div>

          </form>
        </div>
        <footer class="ced-footer">
          <button class="ced-btn ced-btn-cancel" type="button" @click="onCancel">取消</button>
          <button class="ced-btn ced-btn-save" type="button" @click="onSave">保存</button>
        </footer>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { reactive, computed, watch } from 'vue'
import { X } from 'lucide-vue-next'

const props = defineProps({
  visible:    { type: Boolean, default: false },
  checkpoint: { type: Object,  default: null  },
  mode:       { type: String,  default: 'create' },
  pendingPos: { type: Object,  default: null  },
})
const emit = defineEmits(['update:visible', 'save', 'cancel'])

const form = reactive({
  name: '', code: '', region: '', point_type: 'outdoor',
  radius: 20, status: 'enabled',
  source_type: 'virtual', device_id: null, beacon_uuid: '',
  latitude: null, longitude: null,
  floor_id: null, floor_name: '', indoor_pos_x: null, indoor_pos_y: null,
  map_type: 'outdoor_gps',
})

const isDeviceSource = computed(() => form.source_type === 'device')

watch(() => props.checkpoint, (cp) => {
  if (!cp) {
    Object.assign(form, {
      name: '', code: '', region: '', point_type: 'outdoor',
      radius: 20, status: 'enabled',
      source_type: 'virtual', device_id: null, beacon_uuid: '',
      latitude: null, longitude: null,
      floor_id: null, floor_name: '', indoor_pos_x: null, indoor_pos_y: null,
      map_type: 'outdoor_gps',
    })
  } else {
    Object.assign(form, {
      name: cp.name || '', code: cp.code || '', region: cp.region || '',
      point_type: cp.point_type || 'outdoor', radius: cp.radius ?? 20,
      status: cp.status || 'enabled', source_type: cp.source_type || 'virtual',
      device_id: cp.device_id || null, beacon_uuid: cp.beacon_uuid || '',
      latitude: cp.latitude ?? null, longitude: cp.longitude ?? null,
      floor_id: cp.floor_id ?? null, floor_name: cp.floor_name || '',
      indoor_pos_x: cp.indoor_pos_x ?? null, indoor_pos_y: cp.indoor_pos_y ?? null,
      map_type: cp.map_type || 'outdoor_gps',
    })
  }
}, { immediate: true })

watch(() => props.pendingPos, (pos) => {
  if (!pos) return
  if (pos.lat != null && pos.lng != null) {
    form.latitude = pos.lat; form.longitude = pos.lng
    form.point_type = 'outdoor'; form.map_type = 'outdoor_gps'
  }
  if (pos.indoor_pos_x != null) {
    form.indoor_pos_x = pos.indoor_pos_x; form.indoor_pos_y = pos.indoor_pos_y
    if (pos.floor_id)   form.floor_id   = pos.floor_id
    if (pos.floor_name) form.floor_name = pos.floor_name
    form.point_type = 'indoor'; form.map_type = 'indoor_positioning'
  }
})

const coordDisplay = computed(() => {
  const pos = props.pendingPos
  if (pos) {
    if (pos.lat != null && pos.lng != null)
      return { type: 'outdoor', lng: pos.lng.toFixed(6), lat: pos.lat.toFixed(6) }
    if (pos.indoor_pos_x != null)
      return { type: 'indoor', floor_name: pos.floor_name || form.floor_name,
               x: Number(pos.indoor_pos_x).toFixed(1), y: Number(pos.indoor_pos_y).toFixed(1) }
  }
  if (form.latitude != null && form.longitude != null)
    return { type: 'outdoor', lng: Number(form.longitude).toFixed(6), lat: Number(form.latitude).toFixed(6) }
  if (form.indoor_pos_x != null)
    return { type: 'indoor', floor_name: form.floor_name,
             x: Number(form.indoor_pos_x).toFixed(1), y: Number(form.indoor_pos_y).toFixed(1) }
  return null
})

function onSave() {
  if (!form.name.trim()) return
  const pos = props.pendingPos
  if (pos) {
    if (pos.lat != null) { form.latitude = pos.lat; form.longitude = pos.lng }
    if (pos.indoor_pos_x != null) {
      form.indoor_pos_x = pos.indoor_pos_x; form.indoor_pos_y = pos.indoor_pos_y
      if (pos.floor_id) form.floor_id = pos.floor_id
      if (pos.floor_name) form.floor_name = pos.floor_name
    }
  }
  const payload = { ...form }
  if (props.mode === 'edit' && props.checkpoint?.id) payload.id = props.checkpoint.id
  emit('save', payload)
}

function onCancel() {
  emit('cancel')
  emit('update:visible', false)
}
</script>

<style scoped>
.ced-mask { position: fixed; inset: 0; background: rgba(0,0,0,0.35); backdrop-filter: blur(2px); z-index: 900; }
.ced-panel {
  position: fixed; top: 0; right: 0; height: 100%; width: 360px; max-width: 95vw;
  display: flex; flex-direction: column;
  background: var(--bg, #0f172a);
  border-left: 1px solid var(--border-light, rgba(255,255,255,0.1));
  box-shadow: -8px 0 40px rgba(0,0,0,0.4); z-index: 901; overflow: hidden;
}
.ced-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 16px 20px; border-bottom: 1px solid var(--border-light, rgba(255,255,255,0.08)); flex-shrink: 0;
}
.ced-title { font-size: 15px; font-weight: 600; color: var(--text-primary, #e5e7eb); margin: 0; }
.ced-close {
  background: none; border: none; color: var(--text-secondary, #94a3b8);
  cursor: pointer; padding: 4px; border-radius: 4px; display: flex; align-items: center;
}
.ced-close:hover { color: var(--text-primary, #e5e7eb); }
.ced-body { flex: 1; overflow-y: auto; padding: 16px 20px; }
.ced-form { display: flex; flex-direction: column; gap: 14px; }
.ced-row { display: flex; flex-direction: column; gap: 4px; }
.ced-label { font-size: 12px; font-weight: 500; color: var(--text-secondary, #94a3b8); }
.req { color: #ef4444; margin-left: 2px; }
.ced-input {
  background: var(--input-bg, rgba(255,255,255,0.06));
  border: 1px solid var(--border-light, rgba(255,255,255,0.1));
  border-radius: 6px; color: var(--text-primary, #e5e7eb);
  font-size: 13px; padding: 7px 10px; outline: none; width: 100%; box-sizing: border-box; transition: border-color 0.15s;
}
.ced-input:focus { border-color: #06b6d4; }
.ced-input.mono { font-family: monospace; }
.ced-radio-group { display: flex; gap: 16px; }
.ced-radio {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; color: var(--text-primary, #e5e7eb); cursor: pointer;
}
.ced-radio.disabled { opacity: 0.5; cursor: not-allowed; }
.ced-hint { font-size: 11px; color: #f59e0b; }
.ced-value-ro { font-size: 13px; color: var(--text-secondary, #94a3b8); padding: 6px 0; }
.ced-value-ro.mono { font-family: monospace; }
.ced-coord-box {
  display: flex; flex-wrap: wrap; gap: 6px; align-items: center;
  background: rgba(6,182,212,0.06); border: 1px solid rgba(6,182,212,0.2);
  border-radius: 6px; padding: 6px 10px;
}
.ced-coord-item { font-size: 12px; color: #67e8f9; font-family: monospace; }
.ced-coord-live { font-size: 11px; color: #f59e0b; animation: ced-blink 1s ease-in-out infinite; }
@keyframes ced-blink { 50% { opacity: 0.4; } }
.ced-footer {
  display: flex; gap: 10px; justify-content: flex-end; padding: 14px 20px;
  border-top: 1px solid var(--border-light, rgba(255,255,255,0.08)); flex-shrink: 0;
}
.ced-btn { padding: 8px 20px; border-radius: 6px; font-size: 13px; font-weight: 500; cursor: pointer; border: none; }
.ced-btn-cancel {
  background: var(--input-bg, rgba(255,255,255,0.08));
  color: var(--text-secondary, #94a3b8);
  border: 1px solid var(--border-light, rgba(255,255,255,0.1));
}
.ced-btn-cancel:hover { color: var(--text-primary, #e5e7eb); }
.ced-btn-save { background: #06b6d4; color: #0f172a; }
.ced-btn-save:hover { background: #0891b2; }
.drawer-mask-fade-enter-active, .drawer-mask-fade-leave-active { transition: opacity 0.25s ease; }
.drawer-mask-fade-enter-from, .drawer-mask-fade-leave-to { opacity: 0; }
.drawer-slide-right-enter-active, .drawer-slide-right-leave-active { transition: transform 0.28s cubic-bezier(0.32,0,0.67,0); }
.drawer-slide-right-enter-from, .drawer-slide-right-leave-to { transform: translateX(100%); }
</style>
