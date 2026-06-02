<!--
  HistoryIndoorView.vue — 定位地图 / 历史轨迹的 indoor 段独立渲染.
  Sprint 2B Plan B (2026-05-27): 复制自 IndoorViewEmbedded.vue, 作为第 3 份独立副本.

  设计原则: 故障域隔离 (vs Plan A 抽件方案翻车).
    - 大屏: IndoorView.vue
    - 实时定位: IndoorViewEmbedded.vue
    - 历史轨迹: HistoryIndoorView.vue ← 本文件
  三份独立, 改一份不影响其他.

  vs IndoorViewEmbedded.vue 的差异:
    - 移除 live device/person markers (history 用 fixed trajectories)
    - 移除搜索 / 跨层 popover / 设备详情面板
    - 加 multi-target trajectory SVG 叠加 (在 .board 内, 跟随 boardTransform)
    - 加每目标当前帧 marker (从 trajectoriesMap + currentPlaybackTs 插值)
    - 加楼层切换箭头 (transient)
    - props: trajectoriesMap / currentPlaybackTs / initialAreaId / initialFloorId
    - emits: exit / floor:change / area:change
-->
<template>
  <!-- P1_LAYOUT_REFLOW: 全屏布局 + 室外地图背景 -->
  <div class="indoor-screen" :class="{ 'indoor-floating': floatingLayout }">
    <img v-if="bgMapUrl" :src="bgMapUrl" class="bg-map" alt="" />
    <div class="bg-overlay"></div>

    <div class="indoor-body">
      <!-- 左栏: 搜索/退出 + 区域树 + 楼层列表 -->
      <!-- 2026-06-02: 左栏选择面板 → 楼栋垂直 spine (回放楼层切换主可视化) -->
      <aside class="indoor-spine">
        <div class="spine-stack">
          <div v-for="f in spineFloors" :key="f.id"
               class="spine-floor"
               :class="{ 'is-current': currentFloor?.id === f.id }"
               :style="{ '--ut-color': useTypeColor(f.use_type) }"
               @click="selectFloor(f)"
               :title="f.name || (f.floor_num != null ? f.floor_num + 'F' : '')">
            <span class="spine-floor-label">{{ f.floor_num != null ? f.floor_num + 'F' : (f.name || '?') }}</span>
            <!-- 该层目标名称 tip, 右对齐 -->
            <span class="spine-floor-tgts">
              <span v-for="s in targetsOnFloor(f.id)" :key="'st-' + s.device_id"
                    class="spine-tgt" :style="{ color: s.color, borderColor: s.color }" :title="s.name">{{ s.name }}</span>
            </span>
          </div>
          <div v-if="!spineFloors.length" class="spine-empty">无涉及楼层</div>
        </div>
      </aside>

      <!-- T4_FLOORPLAN_3D: 楼层平面图 + CSS 3D 透视 -->
      <!-- P3_WHEEL_AXIS_FIX: 事件挂稳定父 -->
      <main class="indoor-center" ref="centerEl"
            :class="{ 'has-marker-hover': !!hoverTip }"
            @mousedown="onMouseDown"
            @mousemove="onFloorHover"
            @mouseleave="hideTip"
            @contextmenu.prevent>
        <div v-if="loading" class="center-state">加载中…</div>
        <div v-else-if="!currentFloor" class="center-state">
          <Building2 :size="64" class="state-icon" />
          <p>请从左侧选择区域和楼层</p>
        </div>
        <div v-else-if="!floorHasImage" class="center-state">
          <ImageOff :size="56" class="state-icon" />
          <p>该楼层未上传图纸</p>
          <p class="state-sub">floor_id: {{ currentFloor.id }} · 去 我的项目 → 楼层配置 上传</p>
        </div>
        <div v-else class="center-floor">
          <div class="floor-stage">
            <!-- P3D_MARKER_PIN: orbit 绕视口中心旋转, board 平移缩放 -->
            <div class="floor-orbit"
                 :class="{ interacting: isInteracting }"
                 :style="{ transform: orbitTransform }">
            <div class="floor-board"
                 :class="{ interacting: isInteracting }"
                 :style="{ transform: boardTransform }">
              <!-- P3B_CROP_CLIP_PATH: 图纸裁切 -->
              <img :src="floorImgUrl" class="floor-img"
                   :style="cropPath ? { clipPath: cropPath, WebkitClipPath: cropPath } : null"
                   @load="onFloorImgLoad" @error="onFloorImgError" />
              <!-- 2026-06-02: 室内静态层 — 设备 + 标识物 (在轨迹层之下, 跟随 boardTransform) -->
              <!-- 设备 marker — 照搬实时室内: 3D 大头针 (stem billboard + cap + line + glow), 状态三色, 悬浮气泡 -->
              <div v-if="layers.device" class="indoor-static-layer indoor-dev-layer" :style="{ '--inv-zoom': markerInvScale }">
                <div v-for="d in floorDevices" :key="'dev-' + (d.id ?? d.device_id)"
                     class="dev-marker" :class="`mk-${devKind(d)}`" :style="deviceStyle(d)">
                  <div class="dev-pin-stem" :style="capBillboard">
                    <div class="dev-pin-line"></div>
                    <div class="dev-pin-cap" :data-htip="'dev:' + (d.id ?? d.device_id)">
                      <span class="dev-pin-label">{{ devShort(d) }}</span>
                    </div>
                  </div>
                  <div class="dev-pin-glow"></div>
                </div>
              </div>
              <!-- 标识物 marker — 照搬实时室内: 居中 billboard 内层 + IconAssetThumb + 悬浮气泡 -->
              <div v-if="layers.landmark" class="indoor-static-layer indoor-lm-layer" :style="{ '--inv-zoom': markerInvScale }">
                <div v-for="lm in floorLandmarks" :key="'lm-' + lm.id"
                     class="lm-marker" :style="landmarkStyle(lm)">
                  <div class="lm-inner" :style="landmarkBillboard" :data-htip="'lm:' + lm.id">
                    <IconAssetThumb v-if="lm.icon_asset" :asset="lm.icon_asset" :size="30" />
                    <span v-else class="lm-fallback">◆</span>
                    <span v-if="lm.name" class="lm-label">{{ lm.name }}</span>
                  </div>
                </div>
              </div>
              <!-- Sprint 2B Plan B: 轨迹 SVG 层 + 当前帧 markers (跟随 .floor-board boardTransform) -->
              <svg v-if="currentFloor"
                   class="trajectory-overlay"
                   :viewBox="`0 0 ${currentFloor.image_width || 1} ${currentFloor.image_height || 1}`"
                   preserveAspectRatio="none">
                <!-- 已播路径: 描边 + 主色 (受 trajectory 图层控制) -->
                <g v-if="layers.trajectory">
                <template v-for="t in trackedAll" :key="`played-bg-${t.device_id}`">
                  <polyline v-if="floorPathOf(t).played.length >= 2"
                            :points="pointsToSvgD(floorPathOf(t).played)"
                            fill="none"
                            stroke="#ffffff"
                            :stroke-width="trajectoryStrokeWidth * 1.8"
                            stroke-linecap="round"
                            stroke-linejoin="round"
                            opacity="0.85" />
                </template>
                <template v-for="t in trackedAll" :key="`played-${t.device_id}`">
                  <polyline v-if="floorPathOf(t).played.length >= 2"
                            :points="pointsToSvgD(floorPathOf(t).played)"
                            fill="none"
                            :stroke="t.color"
                            :stroke-width="trajectoryStrokeWidth"
                            stroke-linecap="round"
                            stroke-linejoin="round" />
                </template>
                <template v-for="t in trackedAll" :key="`future-${t.device_id}`">
                  <polyline v-if="floorPathOf(t).future.length >= 2"
                            :points="pointsToSvgD(floorPathOf(t).future)"
                            fill="none"
                            :stroke="t.color"
                            :stroke-width="trajectoryStrokeWidth * 0.7"
                            :stroke-dasharray="`${trajectoryStrokeWidth * 2} ${trajectoryStrokeWidth * 1.3}`"
                            opacity="0.55" />
                </template>
                </g>
                <g v-if="layers.stops">
                <circle v-for="(s, si) in floorStops" :key="`stop-${si}`"
                        :cx="s.x * (currentFloor.scale || 1)"
                        :cy="s.y * (currentFloor.scale || 1)"
                        :r="trajectoryStrokeWidth * 2.5"
                        :fill="s.color"
                        :fill-opacity="0.3"
                        :stroke="s.color"
                        :stroke-width="trajectoryStrokeWidth * 0.6" />
                </g>
                <!-- Sprint 2C: A2 跨楼层起点 pulse circle (CSS animation 2 次) -->
                <circle v-if="_floorStartPulse"
                        class="trajectory-start-pulse"
                        :cx="_floorStartPulse.x * (currentFloor.scale || 1)"
                        :cy="_floorStartPulse.y * (currentFloor.scale || 1)"
                        :r="trajectoryStrokeWidth * 2"
                        :stroke="_floorStartPulse.color"
                        fill="none"
                        :style="{ '--pulse-stroke-w': trajectoryStrokeWidth }" />
              </svg>
              <div class="history-markers-layer" :style="{ '--inv-zoom': markerInvScale }">
                <template v-for="t in trackedAll" :key="`mk-${t.device_id}`">
                  <!-- 查询对象当前位置 — 立体大头针 (复用实时 dev-pin 结构), 每对象一色 (--mk-color=t.color) -->
                  <div v-if="currentMarkerOf(t)"
                       class="dev-marker hm-track"
                       :class="{ playing: props.playing }"
                       :style="historyMarkerStyle(t)">
                    <div class="dev-pin-stem" :style="capBillboard">
                      <div class="dev-pin-line"></div>
                      <div class="dev-pin-cap">
                        <span class="dev-pin-label">{{ trackShort(t) }}</span>
                      </div>
                      <div class="hm-track-label">{{ t._device?.name || `设备 ${t.device_id}` }}</div>
                    </div>
                    <div class="dev-pin-glow"></div>
                  </div>
                </template>
                <!-- 2026-06-02: 主对象在本层的 进/出 点徽标 (轨迹起止点, 替代顶部 banner) -->
                <div v-for="m in mainFloorTransitions" :key="'ft-' + m.kind"
                     class="dev-marker ftrans" :style="_staticStyle(m.x, m.y)">
                  <div class="dev-pin-stem" :style="capBillboard">
                    <div class="ftrans-dot" :class="`ftrans--${m.kind}`"></div>
                    <div class="ftrans-badge" :class="`ftrans--${m.kind}`">
                      <span class="ftrans-arrow">{{ m.arrow }}</span><span class="ftrans-text">{{ m.text }}</span>
                    </div>
                  </div>
                </div>
                <!-- Sprint 2C: A4 停留点时长 label (HTML 层, 受 dwellLabelVisible 控制) -->
                <!-- Vue 3 风格: v-if 外层 template, v-for 内层 div, 不在同一标签上同时用 -->
                <template v-if="dwellLabelVisible && layers.stops">
                  <div v-for="(s, si) in floorStops" :key="`stoplabel-${si}`"
                       class="stop-label"
                       :style="stopLabelStyle(s)">
                    {{ formatDwellShort(s.duration_s) }}
                  </div>
                </template>
              </div>
            </div>
            </div>
          </div>
          <!-- 楼栋视图已上移为左侧常驻 spine (2026-06-02) -->

          <!-- 2026-06-02: 主对象当前楼层进/出提示已移到轨迹起止点 (见 markers 层 .ftrans);
               顶部仅保留"其它对象/其它楼层"的进出提示 -->

          <!-- 2026-06-02: 非主对象楼层切换提示 (视图不跟随) -->
          <transition-group name="ofm" tag="div" class="other-floor-msgs">
            <div v-for="m in otherFloorMsgs" :key="m.key" class="ofm-item" :style="{ borderColor: m.color }">
              <span class="ofm-dot" :style="{ background: m.color }"></span>
              <span class="ofm-arrow">{{ m.dir === 'up' ? '↑' : '↓' }}</span>
              <span>{{ m.name }} 切换至 {{ m.floorLabel }}</span>
            </div>
          </transition-group>

          <div class="floor-meta">
            <span class="floor-meta-name">{{ currentFloor.name || ('F' + currentFloor.floor_num) }}</span>
            <span class="floor-meta-sep">·</span>
            <span class="floor-meta-info">{{ currentFloor.image_width || '?' }} × {{ currentFloor.image_height || '?' }}</span>
            <span class="floor-meta-sep" v-if="currentFloor.use_type">·</span>
            <span class="floor-meta-ut" v-if="currentFloor.use_type"
                  :style="{ '--ut-color': useTypeColor(currentFloor.use_type) }">{{ currentFloor.use_type }}</span>
          </div>
          <div class="floor-controls">
            <button @click="setMode('flat')" :class="{ active: mapMode === 'flat' }" title="平面视角">
              <Square :size="13" /><span>平面</span>
            </button>
            <button @click="setMode('perspective')" :class="{ active: mapMode === 'perspective' }" title="透视 (中键拖动旋转+倾角)">
              <Box :size="13" /><span>透视</span>
            </button>
            <div class="ctrl-divider"></div>
            <button class="ctrl-icon-btn" @click="resetView" title="复位视图">
              <RotateCcw :size="13" />
            </button>
            <div class="ctrl-zoom">{{ Math.round(zoom * 100) }}%</div>
          </div>
        </div>
      </main>
      <!-- 2026-06-02: 移除室内右侧目标列表 (与左下 spine 的"楼层-对象"信息 + 右侧统计卡重复) -->
    </div>

    <!-- 2026-06-02: 室内 marker 悬浮信息气泡 (照搬实时, Teleport 到 body 避免祖先 transform 影响 fixed) -->
    <Teleport to="body">
      <div v-if="hoverTip" class="indoor-hover-tip" :class="`iht-${hoverTip.kind}`"
           :style="{ left: hoverTip.x + 'px', top: hoverTip.y + 'px' }">
        <div class="iht-title">
          <span class="iht-dot" :class="`st-${hoverTip.status}`"></span>{{ hoverTip.title }}
        </div>
        <div v-for="(ln, i) in hoverTip.lines" :key="i" class="iht-line">{{ ln }}</div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, watchEffect } from 'vue'
import { useRouter } from 'vue-router'
import { Building2, LogOut, Square, Box, ImageOff, ChevronDown, Cpu, Users, RotateCcw } from 'lucide-vue-next'
import { api } from '../../api'
import { interpolatePosition, splitFloorPointsByPlayback } from './history/trajectoryInterp'
import IconAssetThumb from '../../components/IconAssetThumb.vue'

const router = useRouter()

// Sprint 2B Plan B (2026-05-27): History 模式专属 props
const props = defineProps({
  projectId: { type: Number, default: null },
  initialAreaId: { type: Number, default: null },
  initialFloorId: { type: Number, default: null },
  // History mode 专属
  trajectoriesMap: { type: globalThis.Map, default: () => new globalThis.Map() },
  currentPlaybackTs: { type: Number, default: 0 },
  // Sprint 2C
  playing: { type: Boolean, default: false },          // A3: 控制 marker 光圈
  dwellLabelVisible: { type: Boolean, default: true }, // A4: 控制停留时长 label 显示
  // HT-S3 (2026-05-28): 浮窗模式 — 历史轨迹入口默认 true, 把三栏布局重排为左右浮窗叠在中央楼层图之上
  floatingLayout: { type: Boolean, default: false },
  // 2026-06-02: 图层显隐 (由父级 HistoryTrajectory 的图层 popover 控制)
  layers: { type: Object, default: () => ({ device: true, landmark: true, stops: true, trajectory: true }) },
  // 2026-06-02: 主对象 device_id (= statsActiveId), 用于楼层切换提示区分主/其他对象
  activeId: { type: [Number, String], default: null },
})
const emit = defineEmits(['exit', 'floor:change', 'area:change'])

const projectId = computed(() => props.projectId || null)
const projectName = ref('项目')

// ============ Sprint 2B Plan B: 当前帧目标计算 (history mode) ============
const trackedAll = computed(() => {
  const arr = []
  for (const [, t] of (props.trajectoriesMap || new globalThis.Map())) {
    arr.push(t)
  }
  return arr
})

function _findPointAtTs(trajectory, ts) {
  if (!trajectory?.points?.length) return null
  let prev = null
  for (const p of trajectory.points) {
    const pTs = new Date(p.ts).getTime()
    if (pTs <= ts) prev = p
    else break
  }
  return prev
}

function hasCurrentPoint(t) {
  return !!_findPointAtTs(t, props.currentPlaybackTs)
}

function currentPointMode(t) {
  return _findPointAtTs(t, props.currentPlaybackTs)?.mode || null
}

function currentPointFloorLabel(t) {
  const p = _findPointAtTs(t, props.currentPlaybackTs)
  return p?.indoor?.floor_label || null
}

function isOnCurrentFloor(t) {
  const p = _findPointAtTs(t, props.currentPlaybackTs)
  if (!p || p.mode !== 'indoor' || !p.indoor) return false
  return p.indoor.floor_id === currentFloor.value?.id
}

const trackedDevicesOnFloor = computed(() =>
  trackedAll.value.filter(t => isOnCurrentFloor(t))
)

const playbackTimeLabel = computed(() => {
  if (!props.currentPlaybackTs) return '--'
  const d = new Date(props.currentPlaybackTs)
  return `${String(d.getHours()).padStart(2,'0')}:${String(d.getMinutes()).padStart(2,'0')}:${String(d.getSeconds()).padStart(2,'0')}`
})

// ---- Sprint 2B Plan B: 轨迹 SVG + 当前帧 marker helpers ----
function floorPathOf(t) {
  if (!currentFloor.value) return { played: [], future: [] }
  // 2026-06-02: 只画"当前帧在本层"的对象轨迹; 已离开本层的对象不在本层残留轨迹线
  if (currentFloorIdOf(t) !== currentFloor.value.id) return { played: [], future: [] }
  const { playedPoints, futurePoints } = splitFloorPointsByPlayback(
    t.points || [],
    currentFloor.value.id,
    props.currentPlaybackTs,
  )
  // 2026-06-02: 已播线末端补当前插值点 = marker 位置, 未播线从该点起, 避免线落后/超过 marker
  const cur = currentMarkerOf(t)   // 仅当前在本层 indoor 时非空
  if (!cur) return { played: playedPoints, future: futurePoints }
  return {
    played: [...playedPoints, cur],
    future: futurePoints.length ? [cur, ...futurePoints.slice(1)] : [],
  }
}

function pointsToSvgD(pts) {
  if (!currentFloor.value) return ''
  const scale = currentFloor.value.scale || 1
  return pts.map(p => `${(p.indoor.x * scale).toFixed(2)},${(p.indoor.y * scale).toFixed(2)}`).join(' ')
}

function currentMarkerOf(t) {
  const interp = interpolatePosition(t.points || [], props.currentPlaybackTs)
  if (!interp || interp.mode !== 'indoor' || !interp.indoor) return null
  if (interp.indoor.floor_id !== currentFloor.value?.id) return null
  return interp
}

function historyMarkerStyle(t) {
  const interp = currentMarkerOf(t)
  if (!interp || !currentFloor.value) return { display: 'none' }
  const W = currentFloor.value.image_width || 1
  const H = currentFloor.value.image_height || 1
  const scale = currentFloor.value.scale || 1
  const xPct = (interp.indoor.x * scale / W * 100)
  const yPct = (interp.indoor.y * scale / H * 100)
  // .dev-marker 自身 0×0 锚点 + transform:scale(--inv-zoom) origin bottom, 故这里只给 left/top + 颜色, 不加 transform
  return {
    position: 'absolute',
    left: `${xPct.toFixed(2)}%`,
    top: `${yPct.toFixed(2)}%`,
    '--mk-color': t.color || '#3b82f6',
  }
}
// 大头针帽内首字母 (查询对象)
function trackShort(t) {
  const s = t._device?.name || `${t.device_id}`
  return (s + '').trim().charAt(0).toUpperCase()
}

// 轨迹线宽 (SVG viewBox 单位 = 楼层原像素): 取图宽 0.6%, 最小 6 unit
// 2026-06-02: SVG 随 .floor-board scale(zoom) 一起放大, 故除以 zoom 逆缩放, 保持屏幕恒定粗细 (同 marker --inv-zoom)
const trajectoryStrokeWidth = computed(() => {
  const W = currentFloor.value?.image_width || 1000
  const base = Math.max(W * 0.006, 6)
  return base / (zoom.value || 1)
})

const floorStops = computed(() => {
  if (!currentFloor.value) return []
  const arr = []
  for (const t of trackedAll.value) {
    for (const s of (t.stops || [])) {
      if (s.mode !== 'indoor' || !s.indoor) continue
      if (s.indoor.floor_id !== currentFloor.value.id) continue
      arr.push({
        x: s.indoor.x,
        y: s.indoor.y,
        duration_s: s.duration_s,
        color: t.color,
      })
    }
  }
  return arr
})

// Sprint 2C: A4 停留点 label 位置 (HTML 层, 跟 marker 同款百分比)
function stopLabelStyle(s) {
  const W = currentFloor.value?.image_width || 1
  const H = currentFloor.value?.image_height || 1
  const scale = currentFloor.value?.scale || 1
  return {
    position: 'absolute',
    left: `${(s.x * scale / W * 100).toFixed(2)}%`,
    top: `${(s.y * scale / H * 100).toFixed(2)}%`,
    transform: 'translate(-50%, -130%)',
    '--label-color': s.color,
  }
}

function formatDwellShort(seconds) {
  const sec = Math.round(seconds || 0)
  if (sec < 60) return `${sec}秒`
  if (sec < 3600) return `${Math.floor(sec / 60)}min`
  return `${Math.floor(sec / 3600)}h${Math.floor((sec % 3600) / 60)}min`
}
// ============ /Sprint 2B Plan B ============

// T3_USETYPE_GRID: 8 种业态 映射 8 色板
const USE_TYPE_COLORS = {
  '商业':         '#06b6d4',
  '办公':         '#3b82f6',
  '停车场':       '#f59e0b',
  '机房':         '#ef4444',
  '公寓/住宅':   '#a855f7',
  '大堂/公共区域': '#10b981',
  '餐饮':         '#f97316',
  '其他':         '#64748b',
  '__unset':      '#475569',
}
const activeUseType = ref(null)
const hoverUseType = ref(null)
// P1_COLLAPSE_SCROLL: 左栏 section 折叠状态
const sectionOpen = ref({ areas: true, useType: true, floors: true, building: true })
function toggleSection(k) { sectionOpen.value[k] = !sectionOpen.value[k] }
const areas = ref([])
const currentArea = ref(null)
const currentFloor = ref(null)
const loading = ref(true)

const floors = computed(() => {
  if (!currentArea.value?.floors) return []
  let arr = [...currentArea.value.floors].sort((a, b) => (b.floor_num ?? 0) - (a.floor_num ?? 0))
  if (activeUseType.value) {
    arr = arr.filter(f => (f.use_type || '__unset') === activeUseType.value)
  }
  return arr
})
// S6.A 楼栋迷你视图 (plan §8.3): 整栋楼缩略, 每层一条
//   5.13 改: 底色用业态色 (与左栏业态 chip 同色), alarm 仍 pulse 提醒但不覆盖底色; 当前层高亮; 高度按楼层数自适应
const buildingMiniFloors = computed(() => {
  // 与 floors 顺序一致 (从顶层到底层), 直接复用排序
  return floors.value.map(f => {
    const b = floorBadges.value[f.id] || {}
    let status = 'empty'
    if (b.alarm_count > 0) status = 'alarm'
    else if (b.device_count > 0) status = 'normal'
    const utColor = f.use_type
      ? (USE_TYPE_COLORS[f.use_type] || USE_TYPE_COLORS['其他'])
      : 'rgba(148,163,184,0.22)'  // 未分类 → 中性灰
    return {
      ...f,
      _status: status,
      _label: f.floor_num != null ? `${f.floor_num}F` : (f.name || ''),
      _statusText: status === 'alarm' ? `${b.alarm_count} 告警 · ${b.device_count || 0} 设备`
                  : status === 'normal' ? `${b.device_count} 设备`
                  : '无设备',
      _useTypeColor: utColor,
      _useTypeLabel: f.use_type || '未分类',
    }
  })
})
// 浮动楼栋视图: 用 flex 让色块条按容器高度拉伸
//  - <=10 层: 每条较高 + 显示楼层号
//  - 10~30 层: 中等
//  - >30 层: 紧凑, 不显示楼层号
const bmFloorFlex = computed(() => '1 1 0')  // 平均填满
const bmShowLabel = computed(() => (floors.value.length || 0) <= 12)

// T3_USETYPE_GRID: 当前区域业态分布 (按楼层数降序)
const useTypeChips = computed(() => {
  if (!currentArea.value?.floors) return []
  const groups = {}
  for (const f of currentArea.value.floors) {
    const ut = f.use_type || '__unset'
    groups[ut] = (groups[ut] || 0) + 1
  }
  return Object.entries(groups).map(([key, count]) => ({
    key, count,
    name: key === '__unset' ? '未分类' : key,
    color: USE_TYPE_COLORS[key] || '#64748b',
  })).sort((a, b) => b.count - a.count)
})
function toggleUseType(key) {
  activeUseType.value = (activeUseType.value === key) ? null : key
}
function useTypeColor(ut) {
  return USE_TYPE_COLORS[ut] || USE_TYPE_COLORS.其他
}
// P2_FLOOR_GRID_ALIGN: 业态首字 + 角标 count getter
function useTypeShort(ut) {
  if (!ut) return '—'
  return String(ut).charAt(0)
}
function getCount(f, k) {
  return floorBadges.value[f.id]?.[k] || 0
}
function isFloorHighlighted(f) {
  if (!hoverUseType.value) return false
  return (f.use_type || '__unset') === hoverUseType.value
}

// ===== 2026-06-02: 楼栋 spine — 目标当前所在层 + dot top% =====
function currentFloorIdOf(t) {
  const pts = t.points
  if (!Array.isArray(pts) || !pts.length) return null
  let prev = null
  for (const p of pts) {
    if (new Date(p.ts).getTime() <= props.currentPlaybackTs) prev = p
    else break
  }
  return (prev?.mode === 'indoor' && prev.indoor) ? prev.indoor.floor_id : null
}
const spineTargets = computed(() => trackedAll.value.map(t => ({
  device_id: t.device_id,
  color: t.color,
  name: t._device?.name || `设备 ${t.device_id}`,
  floorId: currentFloorIdOf(t),
})))
// 2026-06-02: spine 只显查询轨迹实际涉及的楼层 (各目标 indoor 点的 floor_id 并集), 不显区域全部楼层
const involvedFloorIds = computed(() => {
  const set = new globalThis.Set()
  for (const t of trackedAll.value) {
    for (const p of (t.points || [])) {
      if (p.mode === 'indoor' && p.indoor) set.add(p.indoor.floor_id)
    }
  }
  return set
})
const spineFloors = computed(() => floors.value.filter(f => involvedFloorIds.value.has(f.id)))
// 该层当前帧上的目标 (右对齐名称 tip 用)
function targetsOnFloor(floorId) {
  return spineTargets.value.filter(s => s.floorId === floorId)
}

// ===== 2026-06-02: 室内静态层 — 标识物(POI) + 设备 (按当前楼层加载) =====
const floorLandmarks = ref([])
const floorDevices = ref([])

async function loadFloorStatics(floorId) {
  if (!floorId) { floorLandmarks.value = []; floorDevices.value = []; return }
  try {
    const r = await api.get(`/api/floors/${floorId}/building-markers`)
    const list = Array.isArray(r) ? r : (r.items || [])
    floorLandmarks.value = list.filter(lm => lm.indoor_pos_x != null && lm.indoor_pos_y != null)
  } catch (e) { console.error('[HistoryIndoor] landmarks', e); floorLandmarks.value = [] }
  try {
    const r = await api.get(`/api/devices/positionable?floor_id=${floorId}`)
    const list = Array.isArray(r) ? r : (r.items || [])
    floorDevices.value = list.filter(d => {
      const ip = Array.isArray(d.indoorPos) ? d.indoorPos : [d.indoor_pos_x, d.indoor_pos_y]
      return ip[0] != null && ip[1] != null
    })
  } catch (e) { console.error('[HistoryIndoor] devices', e); floorDevices.value = [] }
}
watch(() => currentFloor.value?.id, (id) => loadFloorStatics(id), { immediate: true })

// 米坐标 → 楼层图百分比 (照抄 IndoorViewEmbedded 公式)
function _staticStyle(xM, yM) {
  const f = currentFloor.value
  if (!f?.scale || !f.image_width || !f.image_height) return { display: 'none' }
  const pxX = (xM || 0) * f.scale
  const pxY = (yM || 0) * f.scale
  return { left: `${(pxX / f.image_width) * 100}%`, top: `${(pxY / f.image_height) * 100}%` }
}
function landmarkStyle(lm) { return _staticStyle(lm.indoor_pos_x, lm.indoor_pos_y) }
function deviceStyle(d) {
  const ip = Array.isArray(d.indoorPos) ? d.indoorPos : [d.indoor_pos_x, d.indoor_pos_y]
  return _staticStyle(ip[0], ip[1])
}
// 2026-06-02: 设备状态三色 (移植实时 IndoorViewEmbedded)，静态背景层不带交互(无 click/跨层角标)
function devKind(d) {
  const s = (d.status || '').toLowerCase()
  if (d.active_alarm_count > 0 || s === 'alarm' || s === 'error') return 'alarm'
  if (s === 'offline' || s === 'inactive' || d.online === false) return 'offline'
  return 'online'
}
function devShort(d) {
  const s = d.device_category || d.name || d.device_type || '?'
  return (s + '').trim().charAt(0).toUpperCase()
}
function devKindLabel(k) {
  if (k === 'alarm') return '告警'
  if (k === 'offline') return '离线'
  return '在线'
}

// 2026-06-02: 悬浮信息气泡 (照搬实时 IndoorViewEmbedded) — 3D 下原生 hover 不可靠,
//   在地图区域挂 mousemove, 用 getBoundingClientRect 反查光标命中的 marker.
const hoverTip = ref(null)   // { kind, title, status, lines:[], x, y }
function _setDevTip(d, x, y) {
  const k = devKind(d)
  hoverTip.value = {
    kind: 'dev', status: k,
    title: d.name || d.device_type || '设备',
    lines: [
      d.product_type || d.device_category || d.product_name || d.device_type,
      devKindLabel(k),
      d.location_desc,
    ].filter(Boolean),
    x, y,
  }
}
function _setLandmarkTip(lm, x, y) {
  hoverTip.value = {
    kind: 'landmark', status: 'landmark',
    title: lm.name || (lm.icon_asset && lm.icon_asset.name) || '标识物',
    lines: [lm.icon_asset?.category?.name, lm.notes].filter(Boolean),
    x, y,
  }
}
function hideTip() { if (hoverTip.value) hoverTip.value = null }
// 委托式命中: getBoundingClientRect 反查 (2D/3D 通用)
function _hitTest(sel, x, y) {
  const root = centerEl.value
  if (!root) return null
  let best = null, bestDist = Infinity
  for (const el of root.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect()
    if (r.width === 0 && r.height === 0) continue
    if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) {
      const cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2
      const d = (x - cx) * (x - cx) + (y - cy) * (y - cy)
      if (d < bestDist) { bestDist = d; best = el }
    }
  }
  return best
}
let _hoverRaf = 0
function onFloorHover(e) {
  if (isInteracting.value) { hideTip(); return }   // 拖拽/旋转中不弹
  const x = e.clientX, y = e.clientY
  if (_hoverRaf) return
  _hoverRaf = requestAnimationFrame(() => { _hoverRaf = 0; _resolveHover(x, y) })
}
function _resolveHover(x, y) {
  const best = _hitTest('[data-htip]', x, y)
  if (!best) { hideTip(); return }
  const [kind, idStr] = (best.getAttribute('data-htip') || '').split(':')
  const id = Number(idStr)
  if (kind === 'dev') { const o = floorDevices.value.find(v => (v.id ?? v.device_id) === id); if (o) _setDevTip(o, x, y) }
  else if (kind === 'lm') { const o = floorLandmarks.value.find(v => v.id === id); if (o) _setLandmarkTip(o, x, y) }
}

// 2026-06-02: 主对象在【当前视图楼层】的进/出点徽标 (轨迹起止点) — 替代顶部楼层切换 banner.
//   仅当前楼层 + 主对象; 其它对象/其它楼层的进出信息仍走顶部 toast (otherFloorMsgs).
function _floorNumOf(p) {
  if (p?.mode !== 'indoor' || p.indoor?.floor_id == null) return null
  return _floorById(p.indoor.floor_id)?.floor_num ?? null
}
function _floorLabelOf(p) {
  if (p == null) return null
  if (p.mode === 'indoor') return p.indoor?.floor_label || (p.indoor?.floor_id != null ? `层${p.indoor.floor_id}` : null)
  if (p.mode === 'outdoor') return '室外'
  return null
}
const mainFloorTransitions = computed(() => {
  const f = currentFloor.value
  if (!f?.scale) return []
  const t = trackedAll.value.find(x => x.device_id === props.activeId) || trackedAll.value[0]
  const pts = t?.points
  if (!Array.isArray(pts) || !pts.length) return []
  const curNum = f.floor_num
  let firstIdx = -1, lastIdx = -1
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i]
    if (p.mode === 'indoor' && p.indoor?.floor_id === f.id) {
      if (firstIdx < 0) firstIdx = i
      lastIdx = i
    }
  }
  if (firstIdx < 0) return []
  const out = []
  // 进入点 = 本层轨迹起点; 方向看前一个点的楼层 (从高层来=下到本层)
  const before = firstIdx > 0 ? pts[firstIdx - 1] : null
  const fromLabel = _floorLabelOf(before)
  const fp = pts[firstIdx]
  if (fromLabel) {
    const fn = _floorNumOf(before)
    const dir = fn == null ? 'flat' : (fn > curNum ? 'down' : 'up')
    out.push({ kind: 'entry', x: fp.indoor.x, y: fp.indoor.y, arrow: dir === 'down' ? '↓' : dir === 'up' ? '↑' : '→', text: `自 ${fromLabel} 进入` })
  } else {
    out.push({ kind: 'entry', x: fp.indoor.x, y: fp.indoor.y, arrow: '◉', text: '轨迹起点' })
  }
  // 离开点 = 本层轨迹终点; 方向看后一个点的楼层
  const after = lastIdx < pts.length - 1 ? pts[lastIdx + 1] : null
  const toLabel = _floorLabelOf(after)
  const lp = pts[lastIdx]
  if (toLabel) {
    const tn = _floorNumOf(after)
    const dir = tn == null ? 'flat' : (tn > curNum ? 'up' : 'down')
    out.push({ kind: 'exit', x: lp.indoor.x, y: lp.indoor.y, arrow: dir === 'up' ? '↑' : dir === 'down' ? '↓' : '→', text: `去 ${toLabel}` })
  } else {
    out.push({ kind: 'exit', x: lp.indoor.x, y: lp.indoor.y, arrow: '◉', text: '轨迹终点' })
  }
  return out
})
// T6_FLOOR_BADGES: 楼层设备数 + 告警数聚合
const floorBadges = ref({})  // { floor_id: { device_count, alarm_count } }
let _badgeTimer = null
async function loadFloorBadges() {
  if (!projectId.value) return
  try {
    const [devResp, almResp, prsResp] = await Promise.all([
      api.get(`/api/devices/positionable?project_id=${projectId.value}`),
      api.get(`/api/alarms?project_id=${projectId.value}&real_time=1&page_size=200`),
      api.get(`/api/personnel?page_size=1000`).catch(() => ({ items: [] })),
    ])
    const allDevs = devResp?.items || []
    const alms = almResp?.items || []
    const persons = prsResp?.items || (Array.isArray(prsResp) ? prsResp : [])
    const dev2floor = {}
    const devByFloor = {}
    for (const d of allDevs) {
      dev2floor[d.id] = d.floor_id
      if (d.floor_id) devByFloor[d.floor_id] = (devByFloor[d.floor_id] || 0) + 1
    }
    const almByFloor = {}
    for (const a of alms) {
      const fid = dev2floor[a.device_id]
      if (!fid) continue
      almByFloor[fid] = (almByFloor[fid] || 0) + 1
    }
    const prsByFloor = {}
    for (const p of persons) {
      if (!p.floor_id) continue
      prsByFloor[p.floor_id] = (prsByFloor[p.floor_id] || 0) + 1
    }
    const merged = {}
    const allFids = new Set([
      ...Object.keys(devByFloor).map(Number),
      ...Object.keys(almByFloor).map(Number),
      ...Object.keys(prsByFloor).map(Number),
    ])
    for (const fid of allFids) {
      merged[fid] = {
        device_count: devByFloor[fid] || 0,
        alarm_count: almByFloor[fid] || 0,
        person_count: prsByFloor[fid] || 0,
      }
    }
    floorBadges.value = merged
  } catch (e) {
    console.warn('[Indoor] loadFloorBadges error', e)
  }
}

async function loadAreas() {
  if (!projectId.value) {
    loading.value = false
    return
  }
  try {
    const list = await api.get('/api/areas')
    const arr = Array.isArray(list) ? list : (list?.items || [])
    areas.value = arr.filter(a => !a.project_id || a.project_id === projectId.value)
    // 自动选择
    const qAreaId = props.initialAreaId || null
    const qFloorId = props.initialFloorId || null
    let area = qAreaId ? areas.value.find(a => a.id === qAreaId) : null
    if (!area) area = areas.value.find(a => Array.isArray(a.floors) && a.floors.length) || areas.value[0]
    if (area) {
      currentArea.value = area
      const sorted = [...(area.floors || [])].sort((a, b) => (a.floor_num ?? 999) - (b.floor_num ?? 999))
      let floor = qFloorId ? sorted.find(f => f.id === qFloorId) : null
      if (!floor) floor = sorted.find(f => f.is_basis) || sorted.find(f => f.floor_num === 1) || sorted[0]
      currentFloor.value = floor || null
    }
  } catch (e) {
    console.warn('[Indoor] loadAreas error', e)
  } finally {
    loading.value = false
  }
}

async function loadProject() {
  if (!projectId.value) return
  try {
    const list = await api.get('/api/projects')
    const p = (list || []).find(x => x.id === projectId.value)
    projectName.value = p?.name || `项目 #${projectId.value}`
  } catch (_) {}
}

function selectArea(a) {
  currentArea.value = a
  const sorted = [...(a.floors || [])].sort((x, y) => (x.floor_num ?? 999) - (y.floor_num ?? 999))
  currentFloor.value = sorted.find(f => f.is_basis) || sorted.find(f => f.floor_num === 1) || sorted[0] || null
}

function selectFloor(f) {
  currentFloor.value = f
}

// Sprint 2B Plan B: 父组件 props 变化时 (随播放 currentTs 跨 area/floor) 跟踪切换
watch(() => props.initialAreaId, (newId) => {
  if (!newId || newId === currentArea.value?.id) return
  const a = areas.value.find(x => x.id === newId)
  if (a) currentArea.value = a
})
watch(() => props.initialFloorId, (newId) => {
  if (!newId || newId === currentFloor.value?.id) return
  // 在当前 area 找; 找不到则跨 area 找
  let f = (currentArea.value?.floors || []).find(x => x.id === newId)
  if (!f) {
    for (const a of areas.value) {
      f = (a.floors || []).find(x => x.id === newId)
      if (f) { currentArea.value = a; break }
    }
  }
  if (f) currentFloor.value = f
})
// P3_MAP_INTERACTION: 模式 + transform state
const mapMode = ref('perspective')  // 'flat' | 'perspective'
const pitch = ref(30)  // 透视倾角, flat 模式时 effectivePitch 强制 0
const yaw = ref(0)     // 水平旋转 (rotateZ)
const zoom = ref(1)    // 缩放倍率
const panX = ref(0)    // 平移 X (px)
const panY = ref(0)    // 平移 Y (px)
const isInteracting = ref(false)  // 拖拽中: 关 transition
const centerEl = ref(null)
const effectivePitch = computed(() => mapMode.value === 'flat' ? 0 : pitch.value)
// P3D_MARKER_PIN: orbit 求 rotation, board 求 pan/zoom
const orbitTransform = computed(() =>
  `rotateX(${effectivePitch.value}deg) rotateZ(${yaw.value}deg)`
)
const boardTransform = computed(() =>
  `translate(${panX.value}px, ${panY.value}px) scale(${zoom.value})`
)
// cap billboard: 抵消 orbit rotation, 始终面向相机 (逆序 Rx*Rz)
const capBillboard = computed(() => ({
  transform: `translateX(-50%) rotateZ(${-yaw.value}deg) rotateX(${-effectivePitch.value}deg)`,
}))
// 5.13: cluster bubble 用的 billboard: 居中 (X+Y 都要 -50%) 而非只 X (cluster 圆心要居中在 0,0 锚点)
const clusterBillboard = computed(() => ({
  transform: `translate(-50%, -50%) rotateZ(${-yaw.value}deg) rotateX(${-effectivePitch.value}deg)`,
}))
// 2026-06-02: 反向缩放 + 标识物 billboard (照搬实时 IndoorViewEmbedded, 让大头针/标识物固定屏幕尺寸 + 始终面向相机)
const markerInvScale = computed(() => 1 / (zoom.value || 1))
const landmarkBillboard = computed(() => ({
  transform: `translate(-50%, -50%) rotateZ(${-yaw.value}deg) rotateX(${-effectivePitch.value}deg) scale(${markerInvScale.value})`,
}))
function setMode(m) {
  mapMode.value = m
  if (m === 'flat') yaw.value = 0  // 平面模式重置旋转
  else if (pitch.value === 0) pitch.value = 30  // 切回透视给默认
}
function resetView() {
  panX.value = 0; panY.value = 0
  zoom.value = 1; yaw.value = 0
  pitch.value = mapMode.value === 'perspective' ? 30 : 0
}
// 滚轮 zoom (锚定鼠标点) — rAF 节流避免高 zoom 时事件堆积造成的卡顿
let _pendingZoomDelta = 0
let _zoomRafScheduled = false
function _flushZoom() {
  _zoomRafScheduled = false
  if (_pendingZoomDelta === 0) return
  zoom.value = Math.max(0.3, Math.min(10, zoom.value + _pendingZoomDelta))
  _pendingZoomDelta = 0
}
function onWheel(e) {
  e.preventDefault()
  _pendingZoomDelta += e.deltaY > 0 ? -0.1 : 0.1
  if (!_zoomRafScheduled) {
    _zoomRafScheduled = true
    requestAnimationFrame(_flushZoom)
  }
}
// drag state
let _drag = null
// P3_WHEEL_AXIS_FIX: wheel 绑定响应 centerEl mount
let _wheelTarget = null
function _bindWheel() {
  if (_wheelTarget && _wheelTarget !== centerEl.value) {
    _wheelTarget.removeEventListener('wheel', onWheel)
    _wheelTarget = null
  }
  if (centerEl.value && _wheelTarget !== centerEl.value) {
    centerEl.value.addEventListener('wheel', onWheel, { passive: false })
    _wheelTarget = centerEl.value
  }
}
const AXIS_LOCK_THRESHOLD = 8  // px
function onMouseDown(e) {
  // S6.B + S7.C 兜底: 跨层角标 / popover / marker 上的点击不应触发 pan 拖拽
  // (3D transform + preserve-3d 下 stopPropagation 偶尔不可靠, 此处 target 自检兜底)
  if (e.target && e.target.closest && (
    e.target.closest('.cf-badge') ||
    e.target.closest('.cf-popover') ||
    e.target.closest('.dev-marker')
  )) {
    return
  }
  if (e.button === 0) {
    _drag = { mode: 'pan', x: e.clientX, y: e.clientY, panX: panX.value, panY: panY.value }
    isInteracting.value = true
    e.preventDefault()
  } else if (e.button === 1) {
    if (mapMode.value !== 'perspective') return
    _drag = { mode: 'rotate', x: e.clientX, y: e.clientY,
              yaw: yaw.value, pitch: pitch.value, axis: null }
    isInteracting.value = true
    e.preventDefault()
  }
}
function onMouseMoveGlobal(e) {
  if (!_drag) return
  const dx = e.clientX - _drag.x
  const dy = e.clientY - _drag.y
  if (_drag.mode === 'pan') {
    panX.value = _drag.panX + dx
    panY.value = _drag.panY + dy
  } else if (_drag.mode === 'rotate') {
    // P3_WHEEL_AXIS_FIX: 首次拖过阈值锁主轴, 避免倾角和旋转频繁交替
    if (!_drag.axis) {
      if (Math.abs(dx) > AXIS_LOCK_THRESHOLD || Math.abs(dy) > AXIS_LOCK_THRESHOLD) {
        _drag.axis = Math.abs(dx) > Math.abs(dy) ? 'yaw' : 'pitch'
      }
    }
    if (_drag.axis === 'yaw') {
      yaw.value = _drag.yaw + dx * 0.3
    } else if (_drag.axis === 'pitch') {
      pitch.value = Math.max(0, Math.min(75, _drag.pitch + dy * 0.2))
    }
  }
}
function onMouseUpGlobal() {
  if (_drag) {
    _drag = null
    isInteracting.value = false
  }
}
const SVG_LARGE_THRESHOLD = 5 * 1024 * 1024
// P3B_CROP_CLIP_PATH: 图纸裁切 polygon (图纸像素→百分比)
const cropPath = computed(() => {
  const f = currentFloor.value
  if (!f?.crop_polygon || !Array.isArray(f.crop_polygon) || f.crop_polygon.length < 3) return null
  if (!f.image_width || !f.image_height) return null
  const pts = f.crop_polygon.map(p => {
    const x = Array.isArray(p) ? p[0] : (p?.x ?? 0)
    const y = Array.isArray(p) ? p[1] : (p?.y ?? 0)
    return `${(x / f.image_width * 100).toFixed(3)}% ${(y / f.image_height * 100).toFixed(3)}%`
  })
  return `polygon(${pts.join(', ')})`
})
const floorHasImage = computed(() => {
  const f = currentFloor.value
  if (!f?.id) return false
  return !!(f.hasFloorPlan || f.has_preview || f.has_source || f.image_width)
})
const floorImgUrl = computed(() => {
  const f = currentFloor.value
  if (!f?.id) return ''
  const isRaster = f.image_type === 'png' || (f.svg_size && f.svg_size > SVG_LARGE_THRESHOLD)
  return isRaster ? `/api/floors/${f.id}/preview` : `/api/floors/${f.id}/image`
})
function onFloorImgLoad() { /* placeholder, 实际需求再扩 */ }
function onFloorImgError() { console.warn('[Indoor] floor image load failed') }
// Sprint 2B Plan B: 把 [米] 坐标 → 楼层图百分比 (Task 6 trajectory marker 可能复用)
function posStyle(xM, yM) {
  const f = currentFloor.value
  if (!f?.scale || !f.image_width || !f.image_height) return { display: 'none' }
  const pxX = (xM || 0) * f.scale
  const pxY = (yM || 0) * f.scale
  return {
    left: `${(pxX / f.image_width) * 100}%`,
    top:  `${(pxY / f.image_height) * 100}%`,
  }
}
function exit() {
  // Sprint 2B Plan B: 始终 emit('exit'), 由父 HistoryTrajectory 决定如何回退
  emit('exit')
}

function onKey(e) {
  if (e.key === 'Escape') exit()
}

// P1_LAYOUT_REFLOW: 室外地图 staticmap 背景 URL
const AMAP_KEY = 'dbabe7d0f6436daec6a6a8e398b61432'
const bgMapUrl = computed(() => {
  const a = currentArea.value
  if (!a?.center_lng || !a?.center_lat) return null
  // 大尺寸 PNG + dark style + 18 zoom 给模糊留细节
  const w = Math.min(2048, Math.round((window.innerWidth || 1920) * 0.6))
  const h = Math.min(2048, Math.round((window.innerHeight || 1080) * 0.6))
  return `https://restapi.amap.com/v3/staticmap?key=${AMAP_KEY}&location=${a.center_lng},${a.center_lat}&zoom=17&size=${w}*${h}&style=8&traffic=0`
})

// Sprint 2B Plan B: 楼层切换垂直箭头 (transient)
const floorArrow = ref(null)
let floorArrowTimer = null
let _prevFloorNum = null

// Sprint 2C: A1 跨楼层 toast (transient 1.5s)
const ghostToast = ref(null)  // { floorLabel, x, y, color } | null
let _ghostToastTimer = null

// Sprint 2C: A2 跨楼层起点 pulse (transient 2 次 ~1.6s)
const _floorStartPulse = ref(null)  // { x, y, color } | null
let _startPulseTimer = null

// Sprint 2B Plan B + 2C: 楼层切换 → emit + 触发箭头 + A1 ghost toast + A2 起点 pulse
watch(() => currentFloor.value?.id, (id, oldId) => {
  if (!id) return
  emit('floor:change', id)
  const newNum = currentFloor.value?.floor_num
  if (_prevFloorNum != null && newNum != null && newNum !== _prevFloorNum) {
    const oldF = (currentArea.value?.floors || []).find(f => f.floor_num === _prevFloorNum)
    const main = trackedAll.value.find(t => t.device_id === props.activeId)
    floorArrow.value = {
      direction: newNum > _prevFloorNum ? 'up' : 'down',
      name: main?._device?.name || '主对象',
      fromLabel: oldF?.name || `${_prevFloorNum}F`,
      toLabel: currentFloor.value?.name || `${newNum}F`,
    }
    if (floorArrowTimer) clearTimeout(floorArrowTimer)
    floorArrowTimer = setTimeout(() => { floorArrow.value = null }, 1600)
  }
  // Sprint 2C: A1 ghost toast — 找任一 tracked target 在旧楼层的最后一个 indoor 点
  if (oldId) {
    const oldFloor = (currentArea.value?.floors || []).find(f => f.id === oldId)
    const oldFloorLabel = oldFloor?.name || (oldFloor?.floor_num != null ? `F${oldFloor.floor_num}` : `F${oldId}`)
    for (const t of trackedAll.value) {
      const points = t.points || []
      let lastOnOldFloor = null
      for (let i = points.length - 1; i >= 0; i--) {
        const p = points[i]
        if (p.mode === 'indoor' && p.indoor?.floor_id === oldId) {
          lastOnOldFloor = p
          break
        }
      }
      if (lastOnOldFloor) {
        ghostToast.value = {
          floorLabel: oldFloorLabel,
          x: lastOnOldFloor.indoor.x,
          y: lastOnOldFloor.indoor.y,
          color: t.color,
        }
        if (_ghostToastTimer) clearTimeout(_ghostToastTimer)
        _ghostToastTimer = setTimeout(() => { ghostToast.value = null }, 1500)
        break  // 只显第一个目标
      }
    }
  }
  // Sprint 2C: A2 新楼层起点 pulse (任一 tracked target 在新楼层最早 indoor 点)
  if (oldId) {
    for (const t of trackedAll.value) {
      const firstOnNewFloor = (t.points || []).find(p =>
        p.mode === 'indoor' && p.indoor?.floor_id === id)
      if (firstOnNewFloor) {
        _floorStartPulse.value = {
          x: firstOnNewFloor.indoor.x,
          y: firstOnNewFloor.indoor.y,
          color: t.color,
        }
        if (_startPulseTimer) clearTimeout(_startPulseTimer)
        _startPulseTimer = setTimeout(() => { _floorStartPulse.value = null }, 1600)
        break  // 只画第一个目标的起点
      }
    }
  }
  _prevFloorNum = newNum
})

// 2026-06-02: 非主对象楼层切换提示 (视图不跟随, 仅 toast); 主对象由上面的 banner 提示
const otherFloorMsgs = ref([])   // [{ key, name, floorLabel, dir, color }]
const _prevFloorByDevice = {}
let _ofmSeq = 0
function _floorById(fid) { return (currentArea.value?.floors || []).find(x => x.id === fid) || null }
watch(() => props.currentPlaybackTs, () => {
  for (const t of trackedAll.value) {
    const cur = currentFloorIdOf(t)
    const prev = _prevFloorByDevice[t.device_id]
    if (prev !== undefined && prev !== cur && cur != null && t.device_id !== props.activeId) {
      const pF = _floorById(prev), cF = _floorById(cur)
      const dir = (cF?.floor_num ?? 0) > (pF?.floor_num ?? 0) ? 'up' : 'down'
      const key = ++_ofmSeq
      otherFloorMsgs.value = [...otherFloorMsgs.value, {
        key,
        name: t._device?.name || `设备 ${t.device_id}`,
        floorLabel: cF?.name || (cF?.floor_num != null ? `${cF.floor_num}F` : `层${cur}`),
        dir, color: t.color,
      }]
      setTimeout(() => { otherFloorMsgs.value = otherFloorMsgs.value.filter(m => m.key !== key) }, 2400)
    }
    _prevFloorByDevice[t.device_id] = cur
  }
})
onMounted(() => {
  document.title = '历史轨迹 室内 — NETFLEX'
  document.addEventListener('mousemove', onMouseMoveGlobal)
  document.addEventListener('mouseup', onMouseUpGlobal)
  watchEffect(_bindWheel)
  loadProject()
  loadAreas()
  loadFloorBadges()
  _badgeTimer = setInterval(loadFloorBadges, 30000)
  window.addEventListener('keydown', onKey)
})
onUnmounted(() => {
  window.removeEventListener('keydown', onKey)
  if (_badgeTimer) clearInterval(_badgeTimer)
  document.removeEventListener('mousemove', onMouseMoveGlobal)
  document.removeEventListener('mouseup', onMouseUpGlobal)
  if (_wheelTarget) { _wheelTarget.removeEventListener('wheel', onWheel); _wheelTarget = null }
})
</script>

<style scoped>
/* P1_LAYOUT_REFLOW: 全屏布局 + 室外地图背景 */
.indoor-screen {
  /* Sprint 1.5 embed 改: 原 position:fixed inset:0 + 100vw/100vh 是全屏页设计 (跟 NETFLEX 主侧栏会覆盖);
     嵌入 RealtimePositioning 时改为相对父容器, 占满父容器 (flex:1 让 .realtime-positioning flex column 内填满高度) */
  position: relative;
  width: 100%;
  flex: 1;
  min-height: 0;  /* flex item with overflow 需要 min-height:0 否则可能撑大 */
  color: var(--lmg-text-primary);
  display: flex; flex-direction: column;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  overflow: hidden;
  background: #f0f4f8;
}
/* P1_FIX_LEFT_HEADER: 背景明亮化 - 模糊减轻, 亮度提高 */
.bg-map { display: none; }
.bg-overlay { display: none; }
@keyframes bg-map-in {
  from { opacity: 0; transform: scale(1.05); }
  to   { opacity: 1; transform: scale(1); }
}
/* T1.1: 入场动画 (不再需 indoor-topbar) */
.indoor-left { animation: left-slide 0.7s cubic-bezier(0.4, 0, 0.2, 1) 0.15s backwards; }
.indoor-right { animation: right-slide 0.7s cubic-bezier(0.4, 0, 0.2, 1) 0.15s backwards; }
.center-floor, .center-state { animation: floor-enter 0.9s cubic-bezier(0.4, 0, 0.2, 1) 0.3s backwards; }
@keyframes left-slide {
  from { opacity: 0; transform: translateX(-40px); }
  to   { opacity: 1; transform: translateX(0); }
}
@keyframes right-slide {
  from { opacity: 0; transform: translateX(40px); }
  to   { opacity: 1; transform: translateX(0); }
}
@keyframes floor-enter {
  from { opacity: 0; transform: scale(1.04); }
  to   { opacity: 1; transform: scale(1); }
}
/* P1_FIX_LEFT_HEADER: 左栏顶部搜索 + 退出 */
.left-header {
  display: flex; align-items: stretch; gap: 8px;
  margin-bottom: 18px;
  padding-bottom: 14px;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
}
.left-header .indoor-search { flex: 1; min-width: 0; }
/* P1_SEARCH_REBUILD: 完整搜索框 + 下拉样式 (从 T5 恢复, 适配左栏环境) */
.indoor-search {
  position: relative;
  display: flex; align-items: center; gap: 8px;
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 10px;
  padding: 0 12px;
  transition: border-color 0.18s, background 0.18s;
}
.indoor-search.active {
  border-color: rgba(6, 182, 212, 0.55);
  background: rgba(6, 182, 212, 0.08);
}
.search-icon { color: var(--lmg-text-muted); flex-shrink: 0; }
.indoor-search.active .search-icon { color: #67e8f9; }
.indoor-search input {
  flex: 1; min-width: 0;
  padding: 9px 0; font-size: 13px;
  background: transparent !important;
  border: none; outline: none;
  color: var(--lmg-text-primary);
  -webkit-appearance: none; appearance: none;
  box-shadow: none;
}
.indoor-search input::placeholder { color: var(--lmg-text-muted); }
.indoor-search input:focus { outline: none; }
.indoor-search input:-webkit-autofill,
.indoor-search input:-webkit-autofill:hover,
.indoor-search input:-webkit-autofill:focus {
  -webkit-text-fill-color: var(--lmg-text-primary);
  -webkit-box-shadow: 0 0 0 100px rgba(255, 255, 255, 0.72) inset;
  transition: background-color 9999s;
}
.search-clear {
  background: rgba(15, 23, 42, 0.05);
  border: none; padding: 4px;
  border-radius: 6px;
  color: var(--lmg-text-muted); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.search-clear:hover { background: rgba(239, 68, 68, 0.2); color: #fca5a5; }
/* SEARCH_SCROLLBAR_GLASS: 下拉滚动条同分类列表风格 */
.search-dropdown {
  position: absolute; top: calc(100% + 8px); left: 0; right: 0;
  max-height: 380px; overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: rgba(6, 182, 212, 0.35) transparent;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(24px) saturate(180%);
  -webkit-backdrop-filter: blur(24px) saturate(180%);
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 12px;
  box-shadow: 0 16px 48px rgba(8, 15, 40, 0.12);
  padding: 6px;
  z-index: 1000;
  animation: search-drop-in 0.18s cubic-bezier(0.4, 0, 0.2, 1);
}
.search-dropdown::-webkit-scrollbar { width: 4px; }
.search-dropdown::-webkit-scrollbar-track { background: transparent; }
.search-dropdown::-webkit-scrollbar-thumb {
  background: rgba(6, 182, 212, 0.32);
  border-radius: 2px;
}
.search-dropdown::-webkit-scrollbar-thumb:hover {
  background: rgba(6, 182, 212, 0.6);
}
@keyframes search-drop-in {
  from { opacity: 0; transform: translateY(-6px); }
  to   { opacity: 1; transform: translateY(0); }
}
.search-item {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 12px; cursor: pointer;
  border-radius: 8px;
  transition: background 0.15s, transform 0.15s;
}
.search-item:hover {
  background: rgba(6, 182, 212, 0.12);
  transform: translateX(3px);
}
.search-item-cap {
  width: 9px; height: 9px; border-radius: 50%;
  background: var(--mk-color);
  box-shadow: 0 0 8px var(--mk-color);
  flex-shrink: 0;
}
.search-item-main { flex: 1; min-width: 0; }
.search-item-name {
  font-size: 13px; color: var(--lmg-text-primary); font-weight: 500;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.search-item-meta {
  font-size: 11px; color: var(--lmg-text-muted); margin-top: 2px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.search-item-tag {
  font-size: 10px; padding: 3px 10px;
  border-radius: 999px;
  background: rgba(6, 182, 212, 0.12);
  border: 1px solid rgba(6, 182, 212, 0.3);
  color: #67e8f9; flex-shrink: 0;
}
.search-empty {
  padding: 24px; text-align: center;
  color: var(--lmg-text-muted); font-size: 12px;
}
.lh-exit {
  display: flex; align-items: center; justify-content: center;
  width: 38px; flex-shrink: 0;
  background: rgba(239, 68, 68, 0.12);
  border: 1px solid rgba(239, 68, 68, 0.3);
  border-radius: 10px; color: #fca5a5; cursor: pointer;
  transition: background 0.18s, border-color 0.18s;
}
.lh-exit:hover {
  background: rgba(239, 68, 68, 0.22);
  border-color: rgba(239, 68, 68, 0.5);
}
.indoor-body {
  flex: 1; display: flex; min-height: 0; gap: 14px; padding: 14px;
  position: relative;   /* spine 绝对定位锚点 */
}
/* T2 + P1_COLLAPSE_SCROLL: 玻璃栏, 左栏 flex column 内分滚, 右栏暂留整滚 */
.indoor-left, .indoor-right {
  width: calc(20% - 7px); min-width: 280px; padding: 18px;
  display: flex; flex-direction: column;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.72), rgba(255, 255, 255, 0.58));
  backdrop-filter: blur(22px) saturate(160%);
  -webkit-backdrop-filter: blur(22px) saturate(160%);
  border: 1px solid rgba(15, 23, 42, 0.06);
  border-radius: 16px;
  box-shadow:
    inset 0 1px 0 rgba(15, 23, 42, 0.06),
    0 12px 36px rgba(8, 15, 40, 0.10);
  transition: width 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
/* 5.13: 选中设备进详情态时, 右栏加宽 (20% -> 36%), 给堆叠时序图足够宽度 */
.indoor-right.with-detail {
  width: calc(36% - 7px);
  min-width: 460px;
}

/* 2026-06-02: 楼栋垂直 spine — 视口左下角浮窗 (clear 底部播放器), 只显涉及楼层, 右侧名称 tip */
.indoor-spine {
  /* 2026-06-02: bottom 随播放器实测高度 --ht-player-h 避让 (父级 HistoryTrajectory 注入) */
  position: absolute; left: 16px; bottom: calc(var(--ht-player-h, 184px) + 24px); z-index: 22;
  width: 168px; max-height: 48%;
  display: flex; flex-direction: column; gap: 8px; padding: 10px;
  background: linear-gradient(135deg, rgba(255,255,255,0.86), rgba(255,255,255,0.72));
  backdrop-filter: blur(22px) saturate(160%);
  -webkit-backdrop-filter: blur(22px) saturate(160%);
  border: 1px solid rgba(15,23,42,0.06);
  border-radius: 14px;
  box-shadow: inset 0 1px 0 rgba(15,23,42,0.06), 0 12px 36px rgba(8,15,40,0.10);
}
.spine-stack { position: relative; flex: 1; min-height: 0; display: flex; flex-direction: column; gap: 4px; overflow-y: auto; }
.spine-floor {
  flex: 1 1 auto; min-height: 30px; display: flex; align-items: center; justify-content: space-between; gap: 6px;
  padding: 4px 8px;
  border: 1px solid rgba(15,23,42,0.08); border-left: 3px solid var(--ut-color, rgba(148,163,184,0.5));
  border-radius: 5px; background: rgba(241,245,249,0.7);
  font-size: 12px; color: var(--lmg-text-secondary); cursor: pointer;
  transition: background 0.15s, border-color 0.15s, color 0.15s;
}
.spine-floor:hover { background: var(--lmg-hover-bg); }
.spine-floor.is-current {
  background: var(--lmg-accent-soft, rgba(6,182,212,0.14)); border-color: var(--lmg-accent, #06b6d4);
  color: var(--lmg-accent-strong, #0891b2); font-weight: 700;
}
.spine-floor-label { line-height: 1; flex-shrink: 0; font-weight: 600; }
.spine-floor-tgts { display: flex; flex-direction: column; align-items: flex-end; gap: 2px; overflow: hidden; }
.spine-tgt {
  font-size: 10px; font-weight: 600; line-height: 1.3; padding: 0 5px;
  border: 1px solid; border-radius: 8px; background: rgba(255,255,255,0.92);
  max-width: 110px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.spine-empty { color: var(--lmg-text-muted); font-size: 11px; text-align: center; padding: 12px 0; }

/* 2026-06-02: 室内静态层 (标识物/设备) */
.indoor-static-layer { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 4; }
.static-marker {
  position: absolute; transform: translate(-50%, -50%);
  display: flex; flex-direction: column; align-items: center; gap: 1px; pointer-events: auto;
}
.static-marker .sm-icon { font-size: 15px; line-height: 1; filter: drop-shadow(0 0 1px rgba(255,255,255,0.95)); }
.lm-marker-h .sm-icon { color: #8b5cf6; }
.dev-marker-h .sm-icon { font-size: 13px; }
.static-marker .sm-label {
  font-size: 10px; background: rgba(255,255,255,0.92); padding: 0 4px; border-radius: 3px;
  white-space: nowrap; color: var(--lmg-text-secondary); max-width: 90px; overflow: hidden; text-overflow: ellipsis;
}
.dev-marker-h .sm-label { display: none; }
/* 2026-06-02: 室内 marker — 照搬实时 IndoorViewEmbedded (3D 大头针 + 标识物 billboard + 悬浮气泡) */
.indoor-static-layer { transform-style: preserve-3d; }
.history-markers-layer { transform-style: preserve-3d; }
.dev-marker {
  position: absolute;
  width: 0; height: 0;
  pointer-events: auto;
  cursor: default;
  z-index: 1;
  transform: scale(var(--inv-zoom, 1));   /* 抵消 board scale, 固定屏幕尺寸; origin=针尖 */
  transform-origin: center bottom;
  transform-style: preserve-3d;
}
.dev-pin-stem {
  position: absolute;
  left: 50%; bottom: 0;
  width: 0; height: 0;
  transform-origin: center bottom;
}
.dev-pin-cap {
  position: absolute;
  left: 50%; bottom: 62px;
  width: 32px; height: 32px;
  display: flex; align-items: center; justify-content: center;
  background: rgba(255, 255, 255, 0.92);
  border: 2px solid var(--mk-color);
  border-radius: 8px;
  box-shadow: 0 6px 16px rgba(8, 15, 40, 0.12), 0 0 14px var(--mk-color);
  color: var(--mk-color);
  font-size: 13px; font-weight: 700;
  transform: translateX(-50%);
  transform-origin: center bottom;
  transition: box-shadow 0.15s;
  z-index: 3;
}
.dev-marker:hover .dev-pin-cap {
  box-shadow: 0 8px 20px rgba(0,0,0,.7), 0 0 22px var(--mk-color);
}
.dev-pin-line {
  position: absolute;
  left: 50%; bottom: 6px;
  width: 1.5px; height: 56px;
  transform: translateX(-50%);
  background: linear-gradient(to bottom, var(--mk-color) 0%, var(--mk-color) 70%, transparent 100%);
  border-radius: 1px;
  z-index: 2;
}
.dev-pin-glow {
  position: absolute;
  left: 50%; bottom: 0;
  width: 14px; height: 7px;
  transform: translateX(-50%);
  border-radius: 50%;
  background: radial-gradient(ellipse, var(--mk-color) 0%, transparent 70%);
  animation: dev-glow-pulse 1.8s ease-in-out infinite;
  z-index: 1;
}
@keyframes dev-glow-pulse {
  0%, 100% { transform: translateX(-50%) scale(1);   opacity: 0.9; }
  50%      { transform: translateX(-50%) scale(1.5); opacity: 0.4; }
}
.mk-online  { --mk-color: #06b6d4; }
.mk-offline { --mk-color: var(--lmg-text-muted, #94a3b8); }
.mk-alarm   { --mk-color: #ef4444; }
.mk-alarm .dev-pin-cap { animation: alarm-cap-blink 1s ease-in-out infinite; }
/* 2026-06-02: 主对象本层 进/出 点徽标 (复用 dev-marker/stem billboard) */
.ftrans { pointer-events: none; cursor: default; z-index: 4; }
.ftrans-dot {
  position: absolute; left: 50%; bottom: 0; transform: translateX(-50%);
  width: 11px; height: 11px; border-radius: 50%; border: 2px solid #fff;
  box-shadow: 0 1px 4px rgba(8,15,40,0.30);
}
.ftrans-badge {
  position: absolute; left: 50%; bottom: 14px; transform: translateX(-50%);
  display: inline-flex; align-items: center; gap: 4px; white-space: nowrap;
  padding: 3px 9px; border-radius: 999px;
  font-size: 11px; font-weight: 600; color: #fff;
  box-shadow: 0 3px 10px rgba(8,15,40,0.32);
}
.ftrans-badge .ftrans-arrow { font-size: 13px; font-weight: 800; line-height: 1; }
.ftrans-badge::after {
  content: ''; position: absolute; top: 100%; left: 50%; transform: translateX(-50%);
  border: 5px solid transparent; border-top-color: inherit;
}
.ftrans--entry { background: rgba(16,185,129,0.96); border-top-color: rgba(16,185,129,0.96); }
.ftrans--exit  { background: rgba(244,63,94,0.96);  border-top-color: rgba(244,63,94,0.96); }
@keyframes alarm-cap-blink {
  0%, 100% { box-shadow: 0 4px 12px rgba(0,0,0,.6), 0 0 14px #ef4444; }
  50%      { box-shadow: 0 4px 12px rgba(0,0,0,.6), 0 0 30px #ef4444, 0 0 10px #fca5a5; }
}
/* 标识物 marker — 0×0 锚点 + 居中 billboard 内层 */
.lm-marker {
  position: absolute;
  width: 0; height: 0;
  pointer-events: none;
  z-index: 1;
}
.lm-inner {
  position: absolute;
  left: 0; top: 0;
  display: flex; flex-direction: column; align-items: center;
  gap: 2px;
  pointer-events: auto;
  cursor: default;
}
.lm-label {
  font-size: 10px;
  color: #475569;
  background: rgba(255, 255, 255, 0.82);
  padding: 0 5px; border-radius: 6px;
  white-space: nowrap;
  box-shadow: 0 1px 3px rgba(8, 15, 40, 0.12);
  max-width: 96px; overflow: hidden; text-overflow: ellipsis;
}
.lm-fallback {
  width: 30px; height: 30px;
  display: flex; align-items: center; justify-content: center;
  border-radius: 50%;
  background: rgba(148, 163, 184, 0.85); color: #fff;
  font-size: 16px;
}
/* 查询对象大头针 label (在 stem 内, 随 billboard 面向相机) */
.hm-track-label {
  position: absolute;
  left: 50%; bottom: 96px;
  transform: translateX(-50%);
  white-space: nowrap;
  font-size: 11px; font-weight: 600;
  color: #0f172a;
  background: rgba(255,255,255,0.92);
  padding: 1px 6px; border-radius: 8px;
  box-shadow: 0 1px 3px rgba(8,15,40,0.2);
  z-index: 4;
}
/* 悬浮信息气泡 (Teleport 到 body; scoped 仍生效因 Teleport 保留 scope id) */
.indoor-hover-tip {
  position: fixed;
  z-index: 1200;
  pointer-events: none;
  transform: translate(14px, 14px);
  min-width: 110px; max-width: 240px;
  padding: 8px 11px;
  background: rgba(255, 255, 255, 0.97);
  backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(15, 23, 42, 0.10);
  border-radius: 9px;
  box-shadow: 0 8px 24px rgba(8, 15, 40, 0.18);
  font-size: 12px; color: #0f172a;
  line-height: 1.4;
}
.indoor-hover-tip .iht-title {
  font-weight: 600;
  display: flex; align-items: center; gap: 6px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.indoor-hover-tip .iht-line { font-size: 11px; color: #64748b; margin-top: 3px; }
.indoor-hover-tip .iht-dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }
.indoor-hover-tip .iht-dot.st-online   { background: #06b6d4; box-shadow: 0 0 5px rgba(6,182,212,0.7); }
.indoor-hover-tip .iht-dot.st-alarm    { background: #ef4444; box-shadow: 0 0 5px rgba(239,68,68,0.7); }
.indoor-hover-tip .iht-dot.st-offline  { background: #94a3b8; }
.indoor-hover-tip .iht-dot.st-landmark { background: #10b981; box-shadow: 0 0 5px rgba(16,185,129,0.7); }
/* 委托 hover 时光标 pointer */
.indoor-center.has-marker-hover .center-floor { cursor: pointer; }
.fc-toggle { display: inline-flex; align-items: center; gap: 4px; font-size: 11px; color: var(--lmg-text-secondary); cursor: pointer; user-select: none; }
.fc-toggle input { cursor: pointer; }

/* S7.C 室内集成 — 详情面板填满右栏 + 顶部返回按钮 */
.ddp-back-bar {
  margin-bottom: 10px;
  flex-shrink: 0;
}
.ddp-back-btn {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 10px;
  background: rgba(15, 23, 42, 0.04);
  border: 1px solid rgba(15, 23, 42, 0.08);
  color: var(--lmg-text-muted);
  font-size: 12px; cursor: pointer;
  border-radius: 6px;
  font-family: inherit;
  transition: all 0.15s;
}
.ddp-back-btn:hover {
  background: rgba(6,182,212,0.12);
  color: #06b6d4;
  border-color: rgba(6,182,212,0.3);
}
.ddp-in-right {
  flex: 1 1 auto;
  min-height: 0;
}
/* P1_COLLAPSE_SCROLL: section 标题折叠指示 + 内容区独立滚 */
.left-section {
  display: flex; flex-direction: column;
  flex-shrink: 0;
  margin-bottom: 14px;
  min-height: 0;
}
.left-section.floors-section {
  flex: 1; min-height: 120px;  /* 楼层占剩余空间 */
  margin-bottom: 0;
}
.left-section.collapsed { flex: 0 0 auto; }
.left-title {
  display: flex; align-items: center; justify-content: space-between;
  cursor: pointer;
  user-select: none;
  transition: color 0.18s;
}
.left-title:hover { color: #67e8f9; }
.sec-toggle {
  color: var(--lmg-text-muted);
  transition: transform 0.2s cubic-bezier(0.4, 0, 0.2, 1), color 0.18s;
}
.left-title:hover .sec-toggle { color: #67e8f9; }
.sec-toggle.rotated { transform: rotate(-90deg); }
.area-tree, .floor-list, .use-type-grid {
  overflow-y: auto; overflow-x: hidden;
  min-height: 0;
  padding-right: 4px;
  scrollbar-width: thin;
  scrollbar-color: rgba(6, 182, 212, 0.35) transparent;
}
.area-tree { max-height: 220px; }
.use-type-grid { max-height: 200px; }
.floor-list { flex: 1; }
.area-tree::-webkit-scrollbar,
.floor-list::-webkit-scrollbar,
.use-type-grid::-webkit-scrollbar { width: 4px; }
.area-tree::-webkit-scrollbar-track,
.floor-list::-webkit-scrollbar-track,
.use-type-grid::-webkit-scrollbar-track { background: transparent; }
.area-tree::-webkit-scrollbar-thumb,
.floor-list::-webkit-scrollbar-thumb,
.use-type-grid::-webkit-scrollbar-thumb {
  background: rgba(6, 182, 212, 0.32);
  border-radius: 2px;
}
.area-tree::-webkit-scrollbar-thumb:hover,
.floor-list::-webkit-scrollbar-thumb:hover,
.use-type-grid::-webkit-scrollbar-thumb:hover {
  background: rgba(6, 182, 212, 0.6);
}
.indoor-center {
  flex: 1; position: relative; overflow: hidden;
  border-radius: 16px;
  background: rgba(255, 255, 255, 0.55);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(15, 23, 42, 0.05);
  box-shadow: inset 0 1px 0 rgba(15, 23, 42, 0.04);
}

.left-section { margin-bottom: 24px; }
.left-title {
  font-size: 12px; font-weight: 600; color: #06b6d4; text-transform: uppercase;
  letter-spacing: 1px; margin-bottom: 10px;
  padding-bottom: 6px; border-bottom: 1px solid rgba(6,182,212,0.2);
}
.area-tree, .floor-list { display: flex; flex-direction: column; gap: 4px; }
.area-item, .floor-item {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 14px; font-size: 13px;
  background: rgba(255, 255, 255, 0.60);
  border: 1px solid rgba(15, 23, 42, 0.06); border-radius: 10px;
  cursor: pointer;
  transition: transform 0.18s cubic-bezier(0.4, 0, 0.2, 1),
              background 0.18s, border-color 0.18s, box-shadow 0.18s;
}
.area-item:hover, .floor-item:hover {
  background: rgba(6, 182, 212, 0.08);
  border-color: rgba(6, 182, 212, 0.3);
  transform: translateX(3px);
}
.area-item.active, .floor-item.active {
  background: linear-gradient(90deg, rgba(6, 182, 212, 0.28), rgba(6, 182, 212, 0.08));
  border-color: rgba(6, 182, 212, 0.6); color: #67e8f9;
  box-shadow:
    0 0 16px rgba(6, 182, 212, 0.25),
    inset 0 1px 0 rgba(15, 23, 42, 0.06);
}
.area-meta { font-size: 11px; color: var(--lmg-text-muted); }
.floor-num { font-weight: 600; }
.floor-badge {
  font-size: 10px; padding: 2px 6px; border-radius: 4px;
  background: rgba(6,182,212,0.2); color: #06b6d4;
}
.placeholder-hint, .placeholder { color: var(--lmg-text-muted); font-size: 12px; padding: 12px; }

/* === S6.A 楼栋迷你视图 (plan §8.3) — 中央左下角浮起版 ===
   普通建筑 (6~30 层): 100×400px 紧凑显示, 显示楼层号
   超高层 (>30 层): 拉满中央高度 (max 70vh), 不显示楼层号 */
.building-mini-floating {
  position: absolute;
  left: 18px;
  bottom: 18px;
  width: 96px;
  max-height: 70vh;
  display: flex; flex-direction: column;
  background: rgba(255, 255, 255, 0.88);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(6,182,212,0.20);
  border-radius: 10px;
  box-shadow: 0 8px 24px rgba(8, 15, 40, 0.12);
  z-index: 30;
  overflow: hidden;
  pointer-events: auto;
}
/* 5.13: 头部改两行 — 标题居中横排 ("楼栋视图" 4 字一行), 下方 "N 层" + 收起按钮 居中并排 */
.bm-head {
  display: flex; flex-direction: column; align-items: center;
  gap: 4px;
  padding: 8px 6px;
  background: rgba(6, 182, 212, 0.08);
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  font-size: 11px;
  flex-shrink: 0;
}
.bm-head-title {
  color: var(--lmg-text-primary); font-weight: 600; letter-spacing: 1px;
  font-size: 12px;
  white-space: nowrap;
  text-align: center;
}
.bm-head-bottom {
  display: flex; align-items: center; gap: 6px;
}
.bm-head-count {
  font-size: 10px; color: var(--lmg-text-muted);
  padding: 1px 5px;
  background: rgba(15, 23, 42, 0.06);
  border-radius: 3px;
}
.bm-head-toggle {
  background: none; border: none; color: var(--lmg-text-muted);
  cursor: pointer; padding: 0; line-height: 1;
  display: flex; align-items: center;
  transition: color 0.15s;
}
.bm-head-toggle:hover { color: #67e8f9; }
.bm-head-toggle .rotated { transform: rotate(-90deg); transition: transform 0.2s; }

.bm-stack {
  flex: 1 1 auto;
  display: flex; flex-direction: column;
  gap: 1px;
  padding: 6px 6px;
  min-height: 200px;
  overflow: hidden;
}
.bm-floor {
  position: relative;
  display: flex; align-items: center; justify-content: center;
  min-height: 6px;
  background: rgba(148,163,184,0.16);
  cursor: pointer;
  border-radius: 2px;
  transition: filter 0.15s, transform 0.15s;
  overflow: hidden;
}
.bm-floor:hover {
  filter: brightness(1.4);
  transform: scaleX(1.06);
  z-index: 2;
}
.bm-floor-num {
  font-size: 10px;
  color: rgba(255,255,255,0.92);
  font-weight: 600;
  text-shadow: 0 1px 2px rgba(8, 15, 40, 0.12);
  letter-spacing: 0.3px;
  pointer-events: none;
}
/* 5.13: 底色改用业态色 (inline :style 给出, 见 buildingMiniFloors._useTypeColor)
   alarm 仍用呼吸动画区分, 但不再覆盖底色; empty (无业态) 自动 fallback 中性灰 */
.bm-floor.bm-status-alarm {
  animation: bm-pulse 1.4s ease-in-out infinite;
  box-shadow: 0 0 8px rgba(239,68,68,0.55);
}
.bm-floor.bm-status-empty .bm-floor-num { color: rgba(203,213,225,0.85); text-shadow: none; }
.bm-floor.active {
  box-shadow: inset 0 0 0 1.5px #06b6d4, 0 0 10px rgba(6,182,212,0.55);
  z-index: 3;
}
.bm-floor.active::after {
  content: '';
  position: absolute;
  right: -8px;
  top: 50%;
  width: 0; height: 0;
  transform: translateY(-50%);
  border: 5px solid transparent;
  border-right-color: #06b6d4;
}
@keyframes bm-pulse {
  0%, 100% { opacity: 1; }
  50%      { opacity: 0.55; }
}

/* T3_USETYPE_GRID: 业态 chip 网格 */
.use-type-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 6px;
}
.use-chip {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 10px;
  background: rgba(255, 255, 255, 0.65);
  border: 1px solid rgba(15, 23, 42, 0.05);
  border-radius: 10px;
  cursor: pointer;
  transition: transform 0.18s, background 0.18s, border-color 0.18s, box-shadow 0.18s;
}
.use-chip:hover {
  background: rgba(15, 23, 42, 0.04);
  border-color: var(--ut-color);
  transform: translateY(-1px);
}
.use-chip.active {
  background: color-mix(in srgb, var(--ut-color) 22%, transparent);
  border-color: var(--ut-color);
  box-shadow: 0 0 14px color-mix(in srgb, var(--ut-color) 35%, transparent);
}
.use-chip-bar {
  width: 4px; height: 24px; border-radius: 2px;
  background: var(--ut-color);
  box-shadow: 0 0 8px var(--ut-color);
  flex-shrink: 0;
}
.use-chip-info { flex: 1; min-width: 0; }
.use-chip-name {
  font-size: 12px; font-weight: 500; color: var(--lmg-text-primary);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.use-chip-num { font-size: 10px; color: var(--lmg-text-muted); margin-top: 2px; }
/* 楼层项业态小标 */
.floor-ut {
  font-size: 10px; padding: 2px 7px; border-radius: 6px;
  color: var(--ut-color);
  background: color-mix(in srgb, var(--ut-color) 12%, transparent);
  border: 1px solid color-mix(in srgb, var(--ut-color) 35%, transparent);
  white-space: nowrap;
}
/* hover 业态 chip 联动楼层列表高亮 */
.floor-item.ut-highlight {
  background: rgba(6, 182, 212, 0.10);
  border-color: rgba(6, 182, 212, 0.35);
  transform: translateX(2px);
}
/* P2_FLOOR_GRID_ALIGN: 楼层列表 5 列 grid 对齐 */
.floor-item {
  display: grid;
  grid-template-columns: minmax(32px, 1fr) 36px 24px 38px 38px;
  align-items: center;
  column-gap: 5px;
  padding: 8px 10px;
}
.fl-num {
  font-size: 12px; font-weight: 700;
  text-align: left;
  font-variant-numeric: tabular-nums;
}
.fl-cell {
  display: flex; align-items: center; justify-content: flex-end;
  justify-self: end;
  font-size: 10px;
  white-space: nowrap;
  line-height: 1;
}
.fl-ghost {
  width: 100%; height: 1px; opacity: 0;
}
.fl-basis {
  padding: 2px 5px;
  border-radius: 5px;
  background: rgba(6, 182, 212, 0.18);
  color: #67e8f9;
  border: 1px solid rgba(6, 182, 212, 0.45);
  font-size: 10px;
}
.fl-ut {
  width: 22px; height: 18px;
  display: flex; align-items: center; justify-content: center;
  border-radius: 5px;
  font-size: 11px; font-weight: 600;
  color: var(--ut-color);
  background: color-mix(in srgb, var(--ut-color) 16%, transparent);
  border: 1px solid color-mix(in srgb, var(--ut-color) 40%, transparent);
}
.fl-stat {
  gap: 3px;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
}
.fl-stat svg { opacity: 0.7; flex-shrink: 0; }
.fl-dev    { color: #67e8f9; }
.fl-person { color: #fcd34d; }
.floor-item.active .fl-dev    { color: #a5f3fc; }
.floor-item.active .fl-person { color: #fde68a; }
.center-state {
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  color: var(--lmg-text-muted); gap: 12px;
}
.state-icon { opacity: 0.5; }
.center-floor { position: absolute; inset: 0; padding: 28px; }
/* T4_FLOORPLAN_3D + T4B_DEVICES_LAYER: 图纸舞台 + 3D + 设备 marker */
.floor-stage {
  position: absolute; inset: 28px 28px 70px 28px;
  display: flex; align-items: center; justify-content: center;
  perspective: 1800px;
  transform-style: preserve-3d;
}
/* P3D_MARKER_PIN: orbit (rotation) + board (pan/zoom), 全部 preserve-3d */
.floor-orbit {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  transform-origin: center center;
  transform-style: preserve-3d;
  transition: transform 0.5s cubic-bezier(0.4, 0, 0.2, 1);
  /* pointer-events: auto (5.13 修): 透视模式下 3D + preserve-3d hit-test 看到祖先 none 会跳过整个 subtree, 导致 marker / cf-badge click 失效 */
  pointer-events: auto;
}
.floor-orbit.interacting {
  transition: none;
  /* 矢量保真档 2: 仅交互态启用 will-change, 静态展示保留矢量重绘 */
  will-change: transform;
}
.floor-board {
  position: relative;
  max-width: 100%; max-height: 100%;
  display: inline-block;
  transform-origin: center center;
  transform-style: preserve-3d;
  transition: transform 0.5s cubic-bezier(0.4, 0, 0.2, 1);
  pointer-events: auto;
  /* 矢量保真档 1: 不加阴影, 楼层图与背景融合 (drop-shadow 跟内容形状贴合, box-shadow 是硬矩形, 视觉不和谐, 索性去除) */
}
.floor-board.interacting {
  transition: none;
  /* 矢量保真档 2: 仅交互态启用 will-change, 静态展示保留矢量重绘 */
  will-change: transform;
}
/* filter 移到 img: 叶节点, 不破坏 preserve-3d */
.markers-layer { transform-style: preserve-3d; }
.dev-marker { transform-style: preserve-3d; }
.center-floor { cursor: grab; user-select: none; }
.center-floor:active { cursor: grabbing; }
.floor-img {
  display: block;
  max-width: 100%; max-height: calc(100vh - 240px);
  object-fit: contain;
  user-select: none; pointer-events: none;
  /* 矢量保真档 1: 去 filter:drop-shadow, 阴影改到 .floor-board 的 box-shadow (矩形元素效果近似, 不触发栅格化) */
}
.markers-layer {
  position: absolute; inset: 0;
  pointer-events: none;
}
.dev-marker {
  position: absolute;
  width: 0; height: 0;
  pointer-events: auto;
  cursor: pointer;
  z-index: 1;
}

/* 5.13: 室内聚合 bubble (设备 cyan, 人员 amber) + 蛛网展开 */
.cluster-bubble {
  position: absolute;
  width: 0; height: 0;
  pointer-events: auto;
  cursor: pointer;
  z-index: 3;
}
.cluster-bubble .cluster-inner {
  position: absolute;
  /* 在父级 0×0 锚点处居中: 左上偏 50%, transform 走 inline clusterBillboard (含 translate(-50%, -50%)) */
  left: 0; top: 0;
  width: 48px; height: 48px;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 16px;
  color: #fff;
  border: 3px solid rgba(255,255,255,0.9);
  background: rgba(6,182,212,0.85);
  box-shadow: 0 4px 16px rgba(6,182,212,0.55), 0 0 8px rgba(255,255,255,0.18) inset;
  /* pointer-events 必须 auto 才能点 cluster (父级 .cluster-bubble 是 0×0 拿不到 hit), click 仍冒泡到父级 */
  pointer-events: auto;
}
.cluster-bubble.cluster-person .cluster-inner {
  background: rgba(245,158,11,0.92);
  box-shadow: 0 4px 16px rgba(245,158,11,0.55), 0 0 8px rgba(255,255,255,0.18) inset;
}
.cluster-bubble.cluster-expanded .cluster-inner {
  background: rgba(6,182,212,0.55);
  border-color: rgba(255,255,255,0.55);
  box-shadow: 0 0 22px rgba(6,182,212,0.55);
}
.cluster-bubble.cluster-pulse .cluster-inner {
  animation: cluster-pulse-indoor 0.5s ease-out 3;
}
/* 5.13: pulse 期间用 translate(-50%,-50%) 居中 (跟 clusterBillboard 一致), scale 是动画维度 */
@keyframes cluster-pulse-indoor {
  0%   { transform: translate(-50%, -50%) scale(1); box-shadow: 0 4px 16px rgba(6,182,212,0.55); }
  50%  { transform: translate(-50%, -50%) scale(1.45); box-shadow: 0 0 32px rgba(251,191,36,0.95); }
  100% { transform: translate(-50%, -50%) scale(1); box-shadow: 0 4px 16px rgba(6,182,212,0.55); }
}
.spider-lines-indoor {
  position: absolute; inset: 0;
  width: 100%; height: 100%;
  pointer-events: none;
  z-index: 2;
}
/* 5.13: 蛛网成员 — 圆形 badge, 视觉中心 = 父级 0×0 锚点 (跟 cluster-bubble 同构) */
.spider-member {
  position: absolute;
  width: 0; height: 0;
  pointer-events: auto;
  cursor: pointer;
  z-index: 5;
}
.spider-member .spider-inner {
  position: absolute;
  left: 0; top: 0;
  width: 38px; height: 38px;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 14px;
  color: #fff;
  border: 2px solid rgba(255,255,255,0.85);
  background: rgba(6,182,212,0.92);
  box-shadow: 0 3px 12px rgba(0,0,0,0.5), 0 0 6px rgba(6,182,212,0.45);
  pointer-events: auto;
  /* transform 走 inline clusterBillboard */
}
/* 设备成员按 status 染色 (沿用 dev-marker 配色) */
.spider-member.spider-dev.mk-alarm   .spider-inner { background: rgba(239,68,68,0.95);  box-shadow: 0 3px 12px rgba(0,0,0,0.5), 0 0 10px rgba(239,68,68,0.6); }
.spider-member.spider-dev.mk-offline .spider-inner { background: rgba(148,163,184,0.92); }
.spider-member.spider-dev.mk-online  .spider-inner { background: rgba(6,182,212,0.92); }
.spider-member.spider-person .spider-inner {
  background: rgba(245,158,11,0.95);
  box-shadow: 0 3px 12px rgba(0,0,0,0.5), 0 0 8px rgba(245,158,11,0.55);
}
.spider-member:hover .spider-inner {
  filter: brightness(1.15);
}
/* 5.13: spider 成员的 ↕N 跨层徽标 — spider-inner 圆 (38px, 居中锚点) 的右上角
   比例放大 + padding 加大, 让数字更醒目, hit 区更大方便鼠标点击 */
.spider-member .cf-badge-spider {
  position: absolute;
  top: -22px;        /* 圆顶 = anchor - 19px, 略往上压一点形成"挂在右上"的视觉 */
  left: 10px;        /* 圆心右偏 (anchor + 10), badge 整体在圆右上角 */
  min-width: 30px;
  height: 22px;
  padding: 0 10px;
  font-size: 13px;
  font-weight: 800;
  border-radius: 12px;
  border: 2px solid rgba(255,255,255,0.45);
  z-index: 6;
}
.spider-member .cf-badge-spider:hover {
  transform: scale(1.1);
}
/* P3D_MARKER_PIN: cap 悬空地图上方 + line 地面长线 + glow 贴地 */
.dev-pin-cap {
  position: absolute;
  left: 50%; bottom: 62px;
  width: 32px; height: 32px;
  display: flex; align-items: center; justify-content: center;
  background: rgba(255, 255, 255, 0.92);
  border: 2px solid var(--mk-color);
  border-radius: 8px;
  box-shadow:
    0 6px 16px rgba(8, 15, 40, 0.12),
    0 0 14px var(--mk-color);
  color: var(--mk-color);
  font-size: 13px; font-weight: 700;
  transform-origin: center bottom;
  transition: box-shadow 0.15s;
  z-index: 3;
}
.dev-marker:hover .dev-pin-cap {
  box-shadow: 0 8px 20px rgba(0,0,0,.7), 0 0 22px var(--mk-color);
}
.dev-pin-line {
  position: absolute;
  left: 50%; bottom: 6px;
  width: 1.5px; height: 56px;
  transform: translateX(-50%);
  background: linear-gradient(to bottom,
    var(--mk-color) 0%, var(--mk-color) 70%, transparent 100%);
  border-radius: 1px;
  z-index: 2;
}
.dev-pin-glow {
  position: absolute;
  left: 50%; bottom: 0;
  width: 14px; height: 7px;
  transform: translateX(-50%);
  border-radius: 50%;
  background: radial-gradient(ellipse, var(--mk-color) 0%, transparent 70%);
  animation: dev-glow-pulse 1.8s ease-in-out infinite;
  z-index: 1;
}
@keyframes dev-glow-pulse {
  0%, 100% { transform: translateX(-50%) scale(1);   opacity: 0.9; }
  50%      { transform: translateX(-50%) scale(1.5); opacity: 0.4; }
}
.mk-online  { --mk-color: #06b6d4; }
.mk-person  { --mk-color: #fcd34d; }
.mk-offline { --mk-color: var(--lmg-text-muted); }
.mk-alarm   { --mk-color: #ef4444; }
.mk-alarm .dev-pin-cap {
  animation: alarm-cap-blink 1s ease-in-out infinite;
}
/* T5: 搜索命中高亮 - 放大 + 金色边 + 跳动 */
.dev-marker.highlighted { z-index: 50; }
.dev-marker.highlighted .dev-pin-cap {
  transform: translateX(-50%) scale(1.5);
  border-color: #fbbf24;
  box-shadow:
    0 6px 16px rgba(0, 0, 0, 0.7),
    0 0 24px #fbbf24,
    0 0 48px rgba(251, 191, 36, 0.5);
  color: #fbbf24;
  animation: hl-bounce 0.6s cubic-bezier(0.34, 1.56, 0.64, 1) 2;
}
.dev-marker.highlighted .dev-pin-glow {
  background: radial-gradient(ellipse, #fbbf24 0%, transparent 70%);
}
@keyframes hl-bounce {
  0%, 100% { transform: translateX(-50%) scale(1.5) translateY(0); }
  50%      { transform: translateX(-50%) scale(1.5) translateY(-10px); }
}
@keyframes alarm-cap-blink {
  0%, 100% { box-shadow: 0 4px 12px rgba(0,0,0,.6), 0 0 14px #ef4444; }
  50%      { box-shadow: 0 4px 12px rgba(0,0,0,.6), 0 0 30px #ef4444,
                         0 0 10px #fca5a5; }
}
/* === S6.B 跨层关联 ↕N 角标 + popover (plan §8.5) ===
   cf-badge 是 dev-marker 直接子元素 (绕开 cap 的 3D billboard transform)
   marker 自身 0×0, cap 在 (-16, -94)..(16,-62) → cf-badge 落在 cap 右上方凸起 */
.cf-badge {
  position: absolute;
  /* marker (0,0) 为锚点; cap 顶 = bottom:94, 右边 = left:16; 角标 cap 右上方 */
  bottom: 86px;
  left: 12px;
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 22px;
  padding: 2px 7px;
  border-radius: 11px;
  background: linear-gradient(135deg, #06b6d4, #a855f7);
  color: #fff;
  font-size: 11px; font-weight: 800; line-height: 1.2;
  letter-spacing: 0.4px;
  cursor: pointer;
  pointer-events: auto;
  box-shadow: 0 3px 10px rgba(0,0,0,0.55), 0 0 12px rgba(168,85,247,0.5);
  z-index: 100;
  border: 1px solid rgba(255,255,255,0.22);
  font-family: inherit;
  outline: none;
  /* 永远面对相机 (与 capBillboard 同公式), 防 3D 旋转后变窄/反面 */
  transform-origin: center bottom;
}
.cf-badge:hover {
  filter: brightness(1.15);
  box-shadow: 0 4px 14px rgba(0,0,0,0.65), 0 0 18px rgba(168,85,247,0.75);
}
.cf-badge:active { filter: brightness(0.92); }
.cf-overlay {
  position: fixed; inset: 0;
  z-index: 999;
  background: rgba(15, 23, 42, 0.18);
  backdrop-filter: blur(2px);
  cursor: default;
}
.cf-popover {
  /* fixed 居中: 彻底绕开 .center-floor / .floor-stage 嵌套 + 3D transform 影响 */
  position: fixed;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  width: 320px;
  max-height: 60vh;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(18px);
  border: 1px solid rgba(168, 85, 247, 0.55);
  border-radius: 12px;
  box-shadow: 0 16px 60px rgba(8, 15, 40, 0.18), 0 0 32px rgba(168,85,247,0.28);
  z-index: 1000;
  pointer-events: auto;
  overflow: hidden;
}
.cf-pop-head {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 12px;
  background: linear-gradient(90deg, rgba(168,85,247,0.18), rgba(6,182,212,0.10));
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  font-size: 12px;
}
.cf-pop-title {
  flex: 1;
  color: var(--lmg-text-primary); font-weight: 600;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.cf-pop-count {
  padding: 1px 7px; border-radius: 9px;
  background: rgba(168,85,247,0.25);
  color: #c084fc;
  font-size: 11px; font-weight: 700;
}
.cf-pop-close {
  background: none; border: none; color: var(--lmg-text-muted);
  font-size: 20px; line-height: 1; cursor: pointer;
  padding: 0 2px;
  transition: color 0.15s;
}
.cf-pop-close:hover { color: var(--lmg-text-primary); }
.cf-pop-list {
  max-height: 280px; overflow-y: auto;
}
.cf-pop-item {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 12px;
  font-size: 12px; color: var(--lmg-text-primary);
  cursor: pointer;
  border-bottom: 1px solid rgba(15, 23, 42, 0.05);
  transition: background 0.15s, color 0.15s;
}
.cf-pop-item:last-child { border-bottom: none; }
.cf-pop-item:hover {
  background: rgba(6,182,212,0.12);
  color: var(--lmg-text-primary);
}
.cf-pop-arrow {
  font-size: 16px; min-width: 14px; text-align: center;
  font-weight: 700;
}
.cf-dir-up    .cf-pop-arrow { color: #22c55e; }
.cf-dir-down  .cf-pop-arrow { color: #f59e0b; }
.cf-dir-same  .cf-pop-arrow { color: var(--lmg-text-muted); }
.cf-pop-name { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cf-pop-floor {
  font-family: monospace;
  font-size: 11px; color: var(--lmg-text-muted);
}
.cf-pop-rel {
  font-size: 9px; padding: 1px 5px; border-radius: 3px;
}
.cf-pop-rel.rel-parent { background: rgba(168,85,247,0.18); color: #c084fc; }
.cf-pop-rel.rel-child  { background: rgba(6,182,212,0.18); color: #06b6d4; }
.cf-pop-enter-active, .cf-pop-leave-active { transition: opacity 0.18s, transform 0.18s; }
.cf-pop-enter-from, .cf-pop-leave-to {
  opacity: 0; transform: translateY(-50%) translateX(8px);
}

/* 图纸顶部 meta: 楼层名 + 尺寸 + 业态 */
.floor-meta {
  position: absolute; top: 18px; left: 50%; transform: translateX(-50%);
  display: flex; align-items: center; gap: 8px;
  padding: 6px 14px; font-size: 12px;
  background: rgba(255, 255, 255, 0.75);
  backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  border: 1px solid rgba(15, 23, 42, 0.06);
  border-radius: 999px;
  box-shadow: 0 4px 16px rgba(8, 15, 40, 0.10);
  color: var(--lmg-text-primary);
}
.floor-meta-name { color: #67e8f9; font-weight: 600; }
.floor-meta-sep { color: #475569; }
.floor-meta-info { font-family: monospace; color: var(--lmg-text-muted); font-size: 11px; }
.floor-meta {
  transition: opacity 0.2s ease-out, transform 0.2s ease-out;
}
.floor-meta.meta-faded {
  opacity: 0; transform: translateX(-50%) translateY(-12px);
  pointer-events: none;
}
.floor-meta-ut {
  padding: 1px 8px; border-radius: 999px;
  color: var(--ut-color);
  background: color-mix(in srgb, var(--ut-color) 14%, transparent);
  border: 1px solid color-mix(in srgb, var(--ut-color) 35%, transparent);
  font-size: 11px;
}
/* 2026-06-02: 控制条移到视口下方正中, bottom 随播放器实测高度 --ht-player-h 避让 */
.floor-controls {
  position: absolute; bottom: calc(var(--ht-player-h, 184px) + 24px); left: 50%; transform: translateX(-50%);
  display: flex; gap: 4px;
  padding: 5px;
  background: rgba(255, 255, 255, 0.80);
  backdrop-filter: blur(20px) saturate(160%);
  -webkit-backdrop-filter: blur(20px) saturate(160%);
  border: 1px solid rgba(15, 23, 42, 0.06);
  border-radius: 12px;
  box-shadow: 0 8px 28px rgba(8, 15, 40, 0.12);
}
.floor-controls button {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 14px; font-size: 12px;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 8px;
  color: var(--lmg-text-primary); cursor: pointer;
  transition: all 0.18s;
}
.floor-controls button:hover {
  background: rgba(6, 182, 212, 0.08);
  border-color: rgba(6, 182, 212, 0.22);
  color: var(--lmg-text-primary);
}
.floor-controls button.active {
  background: linear-gradient(90deg, rgba(6, 182, 212, 0.28), rgba(6, 182, 212, 0.1));
  border-color: rgba(6, 182, 212, 0.55);
  color: #67e8f9;
  box-shadow: 0 0 12px rgba(6, 182, 212, 0.25),
              inset 0 1px 0 rgba(15, 23, 42, 0.06);
}
/* P3_MAP_INTERACTION: 控制条分隔 + 缩放数值显示 */
.ctrl-divider {
  width: 1px; height: 22px;
  background: rgba(15, 23, 42, 0.08);
  margin: 0 4px;
}
.ctrl-icon-btn {
  padding: 8px 10px !important;
}
.ctrl-zoom {
  display: flex; align-items: center;
  padding: 0 10px;
  font-size: 11px; color: var(--lmg-text-muted);
  font-variant-numeric: tabular-nums;
  min-width: 48px; justify-content: center;
}
.state-sub { font-size: 11px; color: #475569; font-family: monospace; }

.right-section { margin-bottom: 20px; }
/* P4_RIGHT_TABS: Tabs + 表格列表 */
.right-tabs {
  display: flex; gap: 4px;
  margin-bottom: 12px;
  padding-bottom: 0;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  flex-shrink: 0;
}
.right-tab {
  display: flex; align-items: center; gap: 6px;
  padding: 9px 12px; font-size: 12px;
  background: transparent;
  border: none;
  color: var(--lmg-text-muted); cursor: pointer;
  position: relative;
  transition: color 0.18s;
}
.right-tab:hover { color: var(--lmg-text-primary); }
.right-tab.active { color: #67e8f9; }
.right-tab.active::after {
  content: ''; position: absolute;
  bottom: -1px; left: 8px; right: 8px;
  height: 2px;
  background: linear-gradient(90deg, transparent, #06b6d4, transparent);
}
.tab-count {
  font-size: 10px;
  padding: 1px 6px;
  background: rgba(6, 182, 212, 0.18);
  border-radius: 999px;
  color: #67e8f9;
  margin-left: 2px;
  font-variant-numeric: tabular-nums;
}
.right-tab.active .tab-count {
  background: rgba(6, 182, 212, 0.32);
  color: #a5f3fc;
}
.right-list-wrap {
  flex: 1; min-height: 0;
  overflow-y: auto; overflow-x: hidden;
  scrollbar-width: thin;
  scrollbar-color: rgba(6, 182, 212, 0.35) transparent;
}
.right-list-wrap::-webkit-scrollbar { width: 4px; }
.right-list-wrap::-webkit-scrollbar-track { background: transparent; }
.right-list-wrap::-webkit-scrollbar-thumb {
  background: rgba(6, 182, 212, 0.32); border-radius: 2px;
}
.right-list-wrap::-webkit-scrollbar-thumb:hover {
  background: rgba(6, 182, 212, 0.6);
}
.right-table {
  width: 100%; border-collapse: collapse;
  font-size: 11px;
}
.right-table th {
  text-align: left; font-weight: 500;
  color: var(--lmg-text-muted);
  padding: 7px 8px;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  background: rgba(255, 255, 255, 0.75);
  position: sticky; top: 0; z-index: 1;
  backdrop-filter: blur(8px);
}
.right-table th:first-child { width: 28px; text-align: center; }
.right-table td {
  padding: 8px;
  color: var(--lmg-text-primary);
  border-bottom: 1px solid rgba(15, 23, 42, 0.05);
  white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis;
  max-width: 80px;
}
.right-table td:first-child {
  text-align: center; color: var(--lmg-text-muted);
  font-variant-numeric: tabular-nums;
  max-width: 28px;
}
.right-table tbody tr {
  cursor: pointer;
  transition: background 0.15s;
}
.right-table tbody tr:hover td {
  background: rgba(6, 182, 212, 0.08);
}
.right-table tbody tr.active td {
  background: rgba(251, 191, 36, 0.18);
  color: #fde68a;
}
.row-alarm td:nth-child(4) { color: #fca5a5; font-weight: 600; }
.row-offline td:nth-child(4) { color: var(--lmg-text-muted); }
.empty-row {
  text-align: center; color: var(--lmg-text-muted);
  padding: 24px 8px !important;
  white-space: normal;
}
.status-dot {
  display: inline-block;
  width: 6px; height: 6px; border-radius: 50%;
  background: var(--mk-color);
  box-shadow: 0 0 4px var(--mk-color);
  margin-right: 5px;
  vertical-align: middle;
}
.right-title {
  font-size: 12px; font-weight: 600; color: #06b6d4; text-transform: uppercase;
  letter-spacing: 1px; margin-bottom: 10px;
  padding-bottom: 6px; border-bottom: 1px solid rgba(6,182,212,0.2);
}

/* Sprint 2B Plan B: 历史模式右栏 */
.history-right { display: flex; flex-direction: column; gap: 0; }
.hr-header {
  padding: 12px 14px 10px;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
}
.hr-title { font-size: 13px; color: var(--lmg-text-primary); font-weight: 600; }
.hr-time { font-size: 12px; color: var(--lmg-text-secondary); margin-top: 2px; font-family: 'JetBrains Mono', monospace; }
.hr-list { padding: 8px 0; overflow-y: auto; }
.hr-row {
  display: flex; align-items: center; gap: 10px;
  padding: 6px 14px;
  font-size: 12px;
  color: var(--lmg-text-primary);
}
.hr-on-floor { background: rgba(59,130,246,0.08); }
.hr-color-dot {
  width: 10px; height: 10px; border-radius: 50%;
  border: 1.5px solid rgba(15, 23, 42, 0.25);
  flex-shrink: 0;
}
.hr-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.hr-tag {
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 3px;
  white-space: nowrap;
}
.hr-tag-on { background: rgba(59,130,246,0.3); color: #93c5fd; }
.hr-tag-other { background: rgba(168,85,247,0.25); color: #c4b5fd; }
.hr-tag-out { background: rgba(245,158,11,0.25); color: #fcd34d; }
.hr-tag-none { background: rgba(107,114,128,0.25); color: #9ca3af; }
.hr-empty { padding: 16px 14px; color: var(--lmg-text-muted); font-size: 12px; }

/* Sprint 2B Plan B: 轨迹 SVG + 当前帧 markers */
.trajectory-overlay {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 5;
}
.history-markers-layer {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 6;
}
/* 2026-06-02: 楼层切换醒目 banner (居中, transient) */
.floor-change-banner {
  position: absolute;
  left: 50%; top: 38%;
  transform: translate(-50%, -50%);
  display: flex; align-items: center; gap: 12px;
  padding: 14px 26px;
  background: rgba(15, 23, 42, 0.86); color: #fff;
  border-radius: 14px; font-weight: 700;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.3);
  z-index: 30; pointer-events: none; white-space: nowrap;
}
.floor-change-banner .fcb-arrow { font-size: 30px; line-height: 1; }
.floor-change-banner.is-up .fcb-arrow { color: #fca5a5; }
.floor-change-banner.is-down .fcb-arrow { color: #93c5fd; }
.floor-change-banner .fcb-text { font-size: 16px; }
.floor-change-banner .fcb-floors { font-size: 15px; font-family: var(--font-mono, monospace); opacity: 0.95; }
.floor-arrow-enter-active, .floor-arrow-leave-active { transition: opacity 0.35s, transform 0.35s; }
.floor-arrow-enter-from { opacity: 0; transform: translate(-50%, -40%) scale(0.85); }
.floor-arrow-leave-to { opacity: 0; transform: translate(-50%, -60%) scale(1.05); }

/* 2026-06-02: 非主对象楼层切换提示 (顶部居中堆叠) */
.other-floor-msgs {
  position: absolute; top: 64px; left: 50%; transform: translateX(-50%);
  display: flex; flex-direction: column; gap: 6px; align-items: center;
  z-index: 28; pointer-events: none;
}
.ofm-item {
  display: flex; align-items: center; gap: 6px; padding: 5px 12px;
  background: rgba(255,255,255,0.95); border: 1px solid; border-left-width: 3px;
  border-radius: 8px; font-size: 12px; color: var(--lmg-text-primary);
  box-shadow: 0 4px 14px rgba(8,15,40,0.12); white-space: nowrap;
}
.ofm-dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.ofm-arrow { font-weight: 700; }
.ofm-enter-active, .ofm-leave-active { transition: opacity 0.3s, transform 0.3s; }
.ofm-enter-from, .ofm-leave-to { opacity: 0; transform: translateY(-8px); }

/* Sprint 2C: A1 跨楼层 ghost toast */
.indoor-ghost-toast {
  position: absolute;
  top: 18px;
  left: 18px;
  z-index: 25;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  background: rgba(255, 255, 255, 0.90);
  color: var(--lmg-text-primary);
  font-size: 12px;
  border-radius: 6px;
  pointer-events: none;
  box-shadow: 0 4px 12px rgba(8, 15, 40, 0.10);
}
.igt-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}
.ghost-fade-enter-active, .ghost-fade-leave-active {
  transition: opacity 0.3s, transform 0.3s;
}
.ghost-fade-enter-from { opacity: 0; transform: translateY(-6px); }
.ghost-fade-leave-to { opacity: 0; transform: translateX(-6px); }

/* Sprint 2C: A2 跨楼层起点 pulse */
@keyframes svg-start-pulse {
  0% {
    stroke-width: var(--pulse-stroke-w, 6);
    opacity: 1.0;
  }
  100% {
    stroke-width: 1;
    opacity: 0;
  }
}
.trajectory-start-pulse {
  animation: svg-start-pulse 0.75s ease-out 2 forwards;
  transform-origin: center;
  transform-box: fill-box;
}

/* Sprint 2C: A4 停留点时长 label */
.stop-label {
  font-size: 11px;
  color: #fff;
  background: var(--label-color, #3b82f6);
  padding: 2px 6px;
  border-radius: 3px;
  white-space: nowrap;
  pointer-events: none;
  box-shadow: 0 1px 4px rgba(8, 15, 40, 0.10);
  font-weight: 500;
}

/* ============================================================
 * HT-S3 (2026-05-28): 浮窗模式 — 仅在 .indoor-floating 时生效
 * 把原 indoor-body 三栏 (左/中/右) 重排为左右浮窗叠在中央楼层图之上
 * 历史轨迹入口设 floatingLayout=true; 大屏/实时定位的 IndoorViewEmbedded 不设, 保留原三栏
 * (跟 IndoorViewEmbedded.vue 的 .indoor-floating CSS 完全相同, 因为同源)
 * ============================================================ */
.indoor-screen.indoor-floating {
  display: block !important;
  position: relative;
}
.indoor-screen.indoor-floating .indoor-body {
  display: block !important;
  position: absolute;
  inset: 0;
}

/* 中央楼层图: 占满整个 overlay 视口 */
.indoor-screen.indoor-floating .indoor-center {
  position: absolute !important;
  inset: 0 !important;
  width: auto !important;
  height: auto !important;
}

/* 左栏 → 左侧浮窗 */
.indoor-screen.indoor-floating .indoor-left {
  position: absolute !important;
  top: 72px;                /* 避开 TitleCapsule (top:16 + h:40 + margin:16) */
  left: 16px;
  bottom: 16px;
  width: 280px !important;
  max-width: 280px !important;
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  z-index: 50;
  overflow-y: auto;
  padding: 16px;
  animation: none !important;
}

/* 右栏 → 右侧浮窗 */
.indoor-screen.indoor-floating .indoor-right {
  position: absolute !important;
  top: 72px;
  right: 16px;
  bottom: 16px;
  width: 320px !important;
  max-width: 320px !important;
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  z-index: 60;
  overflow-y: auto;
  padding: 0;
  animation: none !important;
}

/* 左栏 header (search + exit) 在浮窗内适配 */
.indoor-screen.indoor-floating .left-header {
  margin-bottom: 12px;
}

/* 退出按钮: 移到右上角 (避免跟左侧浮窗的 search 挤) */
.indoor-screen.indoor-floating .lh-exit {
  position: absolute;
  top: 72px;
  right: 348px;    /* 320 (right-panel width) + 16 gap + 12 button */
  z-index: 70;
  background: var(--lmg-panel-bg-strong);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: 8px;
  padding: 8px 10px;
  color: var(--lmg-text-primary);
  box-shadow: var(--lmg-panel-shadow);
}
.indoor-screen.indoor-floating .lh-exit:hover {
  background: var(--lmg-hover-bg);
}

/* center-floor 入场动画关掉 (跟 cinematic transition 一致, 别两套同时跑) */
.indoor-screen.indoor-floating .center-floor,
.indoor-screen.indoor-floating .center-state {
  animation: none !important;
}

/* 楼栋迷你视图 z-index 不被左右栏盖住 */
.indoor-screen.indoor-floating .building-mini-floating {
  z-index: 55;
}

/* 跨层关联 popover */
.indoor-screen.indoor-floating .cf-popover {
  z-index: 100;
}
</style>
