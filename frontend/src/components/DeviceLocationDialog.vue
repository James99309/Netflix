<!--
  DeviceLocationDialog — 设备位置查看 dialog (Sprint H.6)

  通俗讲: 在设备列表点"位置"按钮, 弹出小窗口显示设备坐标和位置描述, 不打开新页.
          要修改位置请走"编辑设备 → 详情抽屉"路径 (这里只读).

  Props:
    visible
    device   设备对象 (含 pos / area_id / floor_id / indoor_pos_x/y / location_desc)

  Emits:
    update:visible
-->
<template>
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="visible" class="dlg-mask" @click="close" />
    </Transition>
    <Transition name="zoom">
      <div v-if="visible" class="dlg-panel" role="dialog">
        <header class="dlg-header">
          <h3>设备位置</h3>
          <button class="icon-btn" @click="close" aria-label="关闭">
            <X :size="18" />
          </button>
        </header>

        <div class="dlg-body">
          <section v-if="device" class="info-grid">
            <div class="info-item">
              <div class="info-label">设备名称</div>
              <div class="info-val main-val">{{ device.name }}</div>
            </div>
            <div class="info-item">
              <div class="info-label">位置描述</div>
              <div class="info-val">{{ device.location_desc || '—' }}</div>
            </div>
            <template v-if="hasIndoor">
              <div class="info-item">
                <div class="info-label">所在楼层</div>
                <div class="info-val">{{ floorName || '—' }}</div>
              </div>
              <div class="info-item">
                <div class="info-label">楼内坐标 (米)</div>
                <div class="info-val mono">
                  X: {{ formatNum(device.indoor_pos_x) }} m,
                  Y: {{ formatNum(device.indoor_pos_y) }} m
                </div>
              </div>
            </template>
            <template v-if="hasOutdoor">
              <div class="info-item span-2">
                <div class="info-label">经纬度</div>
                <div class="info-val mono">
                  {{ formatNum(device.pos[0], 6) }}, {{ formatNum(device.pos[1], 6) }}
                </div>
              </div>
            </template>
            <div v-if="!hasIndoor && !hasOutdoor" class="info-item span-2">
              <div class="info-empty">
                <MapPin :size="20" style="opacity:0.4" />
                <p>该设备尚未定位</p>
                <p class="hint">在"详情抽屉"中点击地图设置位置</p>
              </div>
            </div>
          </section>

          <section v-if="hasIndoor && floorImageUrl" class="floor-preview">
            <div class="section-label">楼层平面图 (位置标记)</div>
            <div class="floor-canvas" ref="canvasEl">
              <img :src="floorImageUrl" alt="floor plan" @load="onImgLoad" />
              <div v-if="markerStyle" class="floor-marker" :style="markerStyle">
                <MapPin :size="16" />
              </div>
            </div>
          </section>
        </div>

        <footer class="dlg-footer">
          <button class="ctrl ctrl-ghost" @click="close">关闭</button>
        </footer>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { X, MapPin } from 'lucide-vue-next'

const props = defineProps({
  visible: { type: Boolean, default: false },
  device:  { type: Object,  default: null },
  floors:  { type: Array,   default: () => [] },
})

const emit = defineEmits(['update:visible'])

const canvasEl = ref(null)
const imgSize = ref({ w: 0, h: 0 })

const hasIndoor = computed(() =>
  props.device && props.device.floor_id && props.device.indoor_pos_x != null
)
const hasOutdoor = computed(() =>
  props.device && Array.isArray(props.device.pos) && props.device.pos[0] != null
)

const floorName = computed(() => {
  if (!props.device || !props.device.floor_id) return ''
  const f = (props.floors || []).find(x => x.id === props.device.floor_id)
  return f ? f.name : ''
})

const floorImageUrl = computed(() => {
  if (!props.device || !props.device.floor_id) return ''
  const f = (props.floors || []).find(x => x.id === props.device.floor_id)
  return (f && f.hasFloorPlan) ? `/api/floors/${f.id}/image` : ''
})

const markerStyle = computed(() => {
  if (!hasIndoor.value || !imgSize.value.w) return null
  const f = (props.floors || []).find(x => x.id === props.device.floor_id)
  if (!f || !f.scale || !f.image_width || !f.image_height) return null
  const xPct = (props.device.indoor_pos_x * f.scale / f.image_width) * 100
  const yPct = (props.device.indoor_pos_y * f.scale / f.image_height) * 100
  return { left: xPct + '%', top: yPct + '%' }
})

function onImgLoad(e) {
  imgSize.value = { w: e.target.naturalWidth, h: e.target.naturalHeight }
}

function formatNum(v, digits = 2) {
  if (v == null) return '—'
  const n = Number(v)
  if (isNaN(n)) return '—'
  return n.toFixed(digits)
}

function close() { emit('update:visible', false) }

watch(() => props.visible, (v) => {
  if (!v) imgSize.value = { w: 0, h: 0 }
})
</script>

<style scoped>
.dlg-mask {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.4);
  backdrop-filter: blur(4px);
  z-index: 600;
}
.dlg-panel {
  position: fixed;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  width: 920px; max-width: 94vw;
  max-height: 90vh;
  background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: 0 8px 32px rgba(0,0,0,0.18);
  display: flex; flex-direction: column;
  z-index: 601;
  overflow: hidden;
}
.dlg-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 14px 20px;
  border-bottom: 1px solid var(--border-light);
}
.dlg-header h3 { font-size: 15px; font-weight: 600; color: var(--text); }
.icon-btn {
  width: 28px; height: 28px;
  border: none; background: none;
  border-radius: var(--radius-sm);
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-3);
}
.icon-btn:hover { background: var(--surface); color: var(--text); }

.dlg-body {
  flex: 1; padding: 16px 20px;
  overflow-y: auto;
}

.info-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px 16px;
}
.info-item { display: flex; flex-direction: column; gap: 2px; }
.info-item.span-2 { grid-column: 1 / -1; }
.info-label { font-size: 11px; color: var(--text-3); }
.info-val { font-size: 13px; color: var(--text); word-break: break-all; }
.main-val { font-weight: 600; font-size: 14px; }
.mono { font-family: var(--font-num, monospace); }
.info-empty {
  text-align: center; padding: 20px;
  background: var(--surface);
  border-radius: var(--radius-sm);
  color: var(--text-3);
}
.info-empty .hint { font-size: 12px; margin-top: 4px; }

.floor-preview { margin-top: 16px; }
.section-label {
  font-size: 12px; color: var(--text-3);
  margin-bottom: 6px;
}
.floor-canvas {
  position: relative;
  background: var(--surface);
  border-radius: var(--radius-sm);
  overflow: hidden;
  display: flex; align-items: center; justify-content: center;
  min-height: 380px;
  max-height: 60vh;
}
.floor-canvas img {
  max-width: 100%; max-height: 60vh;
  display: block;
}
.floor-marker {
  position: absolute;
  transform: translate(-50%, -100%);
  width: 24px; height: 24px;
  border-radius: 50%;
  background: var(--accent, #d97757);
  color: var(--white);
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 2px 6px rgba(0,0,0,0.25);
}

.dlg-footer {
  padding: 10px 20px;
  border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end;
  flex-shrink: 0;
}
.ctrl {
  display: inline-flex; align-items: center; gap: 6px;
  height: 32px; padding: 0 14px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--white); color: var(--text);
  font-size: 13px; cursor: pointer;
  font-family: var(--font-cn);
}
.ctrl-ghost { background: transparent; }
.ctrl-ghost:hover { background: var(--surface); }

.fade-enter-active, .fade-leave-active { transition: opacity 0.2s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
.zoom-enter-active, .zoom-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}
.zoom-enter-from, .zoom-leave-to {
  opacity: 0; transform: translate(-50%, -50%) scale(0.95);
}
</style>
