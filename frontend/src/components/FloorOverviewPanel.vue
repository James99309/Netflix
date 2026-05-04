<!--
  FloorOverviewPanel.vue — 楼层全览只读面板 (Sprint 2 Phase D)

  轻量复用 FloorCalibrationView 的米→像素渲染逻辑.
  无 drag / zoom / pan, 只 fit 到容器静态展示 + click marker 出回调.

  Props:
    floor    Floor 对象 (id, name, scale, image_width, image_height, hasFloorPlan)
    devices  array of device objects (含 indoorPos 或 indoor_pos_x/y)

  Emits:
    marker-click: device — 用户点击 marker
-->
<template>
  <div class="overview-canvas" ref="canvasRef">
    <div v-if="loading" class="ov-loading">加载中...</div>
    <div v-else-if="!floor" class="ov-empty">请选择楼层</div>
    <div v-else-if="!floor.hasFloorPlan || !floor.scale" class="ov-empty">
      <p>该楼层未上传图纸或未标定比例尺</p>
      <p class="ov-hint">请到 [地图区域 → 楼层向导] 完成标定</p>
    </div>
    <div v-else class="ov-stage" :style="stageStyle">
      <img v-if="imageUrl" :src="imageUrl" class="ov-image" :style="imageStyle" alt="floor" @load="onImageLoad" />
      <!-- 设备 markers -->
      <div
        v-for="d in devices"
        :key="'ov-' + d.id"
        class="ov-marker"
        :style="markerStyle(d)"
        :title="markerTitle(d)"
      >
        <div class="ov-marker-inner" :style="innerStyle" @click.stop="$emit('marker-click', d)">
          <IconAssetThumb v-if="d.icon_asset" :asset="d.icon_asset" :size="28" :color="d.display_color" />
          <span v-else class="ov-fallback">●</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onUnmounted } from 'vue'
import IconAssetThumb from './IconAssetThumb.vue'

const props = defineProps({
  floor: { type: Object, default: null },
  devices: { type: Array, default: () => [] },
})
defineEmits(['marker-click'])

const canvasRef = ref(null)
const imageUrl = ref('')
const loading = ref(false)
const fitScale = ref(1)
const fitTx = ref(0)
const fitTy = ref(0)

watch(() => props.floor?.id, async (id) => {
  if (imageUrl.value) {
    URL.revokeObjectURL(imageUrl.value)
    imageUrl.value = ''
  }
  if (!id || !props.floor.hasFloorPlan) return
  loading.value = true
  try {
    const r = await fetch(`/api/floors/${id}/image`, { credentials: 'include' })
    if (r.ok) {
      const blob = await r.blob()
      imageUrl.value = URL.createObjectURL(blob)
    }
  } catch (e) {
    console.error('floor image fetch failed', e)
  } finally {
    loading.value = false
  }
}, { immediate: true })

onUnmounted(() => {
  if (imageUrl.value) URL.revokeObjectURL(imageUrl.value)
})

function onImageLoad() {
  computeFit()
}

function computeFit() {
  if (!canvasRef.value || !props.floor) return
  const rect = canvasRef.value.getBoundingClientRect()
  const iw = props.floor.image_width || 1
  const ih = props.floor.image_height || 1
  const cw = rect.width
  const ch = rect.height
  const s = Math.min(cw / iw, ch / ih) * 0.95
  fitScale.value = s
  fitTx.value = (cw - iw * s) / 2
  fitTy.value = (ch - ih * s) / 2
}

const stageStyle = computed(() => ({
  transform: `translate(${fitTx.value}px, ${fitTy.value}px) scale(${fitScale.value})`,
  transformOrigin: '0 0',
  width: (props.floor?.image_width || 0) + 'px',
  height: (props.floor?.image_height || 0) + 'px',
  position: 'absolute',
  top: '0', left: '0',
}))

const imageStyle = computed(() => ({
  width: (props.floor?.image_width || 0) + 'px',
  height: (props.floor?.image_height || 0) + 'px',
  display: 'block', userSelect: 'none', pointerEvents: 'none',
}))

const innerStyle = computed(() => {
  const inv = fitScale.value > 0 ? (1 / fitScale.value) : 1
  return {
    transform: `translate(-50%, -50%) scale(${inv})`,
    transformOrigin: '50% 50%',
    width: '34px', height: '34px',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
  }
})

function markerStyle(d) {
  const ip = Array.isArray(d.indoorPos) ? d.indoorPos : [d.indoor_pos_x, d.indoor_pos_y]
  const sc = props.floor?.scale || 1
  const px = (ip[0] || 0) * sc
  const py = (ip[1] || 0) * sc
  return { left: px + 'px', top: py + 'px' }
}

function markerTitle(d) {
  const ip = Array.isArray(d.indoorPos) ? d.indoorPos : [d.indoor_pos_x, d.indoor_pos_y]
  const x = ip[0]?.toFixed(2) ?? '?'
  const y = ip[1]?.toFixed(2) ?? '?'
  return `${d.name} (${x}, ${y})`
}
</script>

<style scoped>
.overview-canvas {
  position: relative;
  width: 100%;
  height: 100%;
  background: #f5f5f5;
  overflow: hidden;
  border-radius: 4px;
}
.ov-loading, .ov-empty {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  flex-direction: column; gap: 6px;
  color: #999; font-size: 14px;
}
.ov-hint { font-size: 12px; color: #aaa; }

.ov-stage {
  position: absolute;
}
.ov-image {
  position: absolute; top: 0; left: 0;
}

.ov-marker {
  position: absolute;
  z-index: 10;
}
.ov-marker-inner {
  background: #fff;
  border: 2px solid #1976D2;
  border-radius: 50%;
  box-shadow: 0 2px 6px rgba(0,0,0,0.15);
  cursor: pointer;
  pointer-events: auto;
  transition: box-shadow .15s;
}
.ov-marker-inner:hover {
  box-shadow: 0 3px 12px rgba(25,118,210,0.4);
}
.ov-fallback {
  font-size: 18px; color: #1976D2;
}
</style>
