# Sprint 2C (阶段 1 收尾) Implementation Plan — 历史轨迹 indoor 视觉打磨

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 补齐 Sprint 2B Plan B 明确简化掉的 5 项 (A1-A5) 历史轨迹 indoor 视觉打磨, 阶段 1 收尾。

**Architecture:**
- 不动 Sprint 2B 已交付架构 (大屏/实时定位/历史轨迹三份独立 indoor view).
- A1 跨楼层 toast + A2 起点 pulse: HistoryIndoorView 内 transient `ref` + `setTimeout` (跟 Sprint 2B `floorArrow` 同款 pattern).
- A3 marker 光圈: 通过 prop `playing` 注入 CSS class, `@keyframes marker-glow infinite`.
- A4 停留点 label: HTML 层叠加在 SVG circle 上方 (SVG `<text>` 会被 boardTransform 扭曲), `dwellLabelVisible` 通过 prop 从 HistoryTrajectory 顶部 toolbar toggle 传入.
- A5 mode flip transition: `.mode-flip-leave-active` 单行 CSS 改 0.3s → 1.5s.

**Tech Stack:**
- Vue 3.5 Composition API + scoped CSS
- 复用 Sprint 2B 已有 ref pattern (`floorArrow`, `_floorStartPulse` 同款 transient ref)
- 不引入新依赖, 不抽新工具文件
- 部署: scp → `docker run node:20-slim` build → docker cp dist → 用户验证 → `make deploy` 烘 image

**Spec 参考:** `docs/superpowers/specs/2026-05-27-location-map-stage1-sprint2c-polish-spec.md`

---

## 文件地图

**新建:** 无

**修改:**
- `frontend/src/views/location-map/HistoryTrajectory.vue` — 顶部 toolbar 加 toggle + 传 `:playing` / `:dwell-label-visible` props + transition CSS 改 leave-active 1.5s
- `frontend/src/views/location-map/HistoryIndoorView.vue` — 接 props + A1 toast ref + A2 起点 pulse ref + A3 marker.playing class + A4 stop-label HTML 层 + 配套 keyframes/CSS

**删除:** 无

---

## 执行前必读 (memory 警示)

1. **`feedback_host_source_vs_container` (★★)**: 服务器 vite build 跑在宿主 `/root/Netflex_claude/Netflex/frontend/`. 流程: 本地改 → `scp` 到宿主 → `docker run node:20-slim` build → `docker cp dist netflex-app:/app/frontend/dist`.
2. **`feedback_no_auto_commit` (★★)**: 改完 + build + deploy 后**停下**等用户验证 + 显式给出 commit 指令 — Task 8 不自动执行.
3. **`feedback_no_playwright_global_audit` (★★)**: 部署后让用户截图反馈, 不主动开 Playwright.
4. **`feedback_ui_class_with_css` (★)**: 加新 class 必须当场 grep 确认有 CSS 或当场补.
5. **`feedback_plan_field_name_trust` (★★)**: indoor trajectory points 字段 `indoor.x` / `indoor.y` (不带 `_m` 后缀), Sprint 2B Round 3 hotfix 已统一. 本 plan 内的代码片段已对齐.
6. **`feedback_props_pass_through_not_enough` (★)**: 子组件想响应父 props 变化, 必须 `watch(() => props.xxx)`. 本 plan T3 加的 props (playing / dwellLabelVisible) 都是用在 template :class 和 v-if 上, Vue 自动响应, 不需要 watch.

---

## Task 1: HistoryTrajectory.vue 顶部 toolbar 加 toggle + 传 props

**Files:**
- Modify: `frontend/src/views/location-map/HistoryTrajectory.vue`

> **目标**: 在 TrajectoryQueryBar 之后加 "显示停留时长" toggle, state lift 到 HistoryTrajectory 顶层; 同时把 `playing` 和 `dwellLabelVisible` 传给 HistoryIndoorView (现 HistoryIndoorView 没收到 playing).

- [ ] **Step 1: 加 dwellLabelVisible ref**

在 HistoryTrajectory.vue script 内, 找 `const currentMode = ref('outdoor')` 那行 (Sprint 2B Task 8 加的), 在它**之前**追加:

```js
// Sprint 2C: A4 停留时长 label 显示开关 (state lift 自子组件, prop 传给 HistoryIndoorView)
const dwellLabelVisible = ref(true)
```

- [ ] **Step 2: template 加 toolbar 区域**

搜索 `<TrajectoryQueryBar` 找到查询条标签. 在 `</TrajectoryQueryBar>` 之后, `<div class="history__body">` 之前, 插入:

```html
    <!-- Sprint 2C: 历史轨迹工具栏 - 当前仅停留时长 toggle -->
    <div class="history-toolbar">
      <label class="toolbar-toggle">
        <input type="checkbox" v-model="dwellLabelVisible" />
        <span>显示停留时长</span>
      </label>
    </div>
```

- [ ] **Step 3: HistoryIndoorView 标签上加 :playing 和 :dwell-label-visible props**

搜索 `<HistoryIndoorView` 找到 Sprint 2B Task 8 加的 indoor view 标签. 当前 props 列表:

```html
<HistoryIndoorView v-else
                   key="indoor"
                   :project-id="projectId"
                   :initial-area-id="currentIndoorAreaId"
                   :initial-floor-id="currentIndoorFloorId"
                   :trajectories-map="trajectoriesMap"
                   :current-playback-ts="currentTs"
                   @floor:change="onIndoorFloorChange"
                   @exit="onIndoorExit" />
```

加 2 个 props:

```html
<HistoryIndoorView v-else
                   key="indoor"
                   :project-id="projectId"
                   :initial-area-id="currentIndoorAreaId"
                   :initial-floor-id="currentIndoorFloorId"
                   :trajectories-map="trajectoriesMap"
                   :current-playback-ts="currentTs"
                   :playing="playing"
                   :dwell-label-visible="dwellLabelVisible"
                   @floor:change="onIndoorFloorChange"
                   @exit="onIndoorExit" />
```

- [ ] **Step 4: 加 toolbar CSS**

在 `<style scoped>` 末尾追加:

```css
/* Sprint 2C: 工具栏 */
.history-toolbar {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding: 4px 16px;
  background: #fafbfc;
  border-bottom: 1px solid #e5e7eb;
  font-size: 12px;
}
.toolbar-toggle {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  color: #4b5563;
  user-select: none;
}
.toolbar-toggle input { cursor: pointer; }
.toolbar-toggle:hover { color: #1f2937; }
```

- [ ] **Step 5: 本地 grep 验证**

```bash
node -e "const s=require('fs').readFileSync('d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue','utf-8');
['dwellLabelVisible','history-toolbar','toolbar-toggle',':playing=','dwell-label-visible'].forEach(k=>console.log(k,'命中:', (s.match(new RegExp(k.replace(/[\\-\\/\\:\\=]/g,'\\\\$&'),'g'))||[]).length))"
```

期望每项 `命中: ≥1`.

---

## Task 2: HistoryTrajectory.vue mode-flip leave-active 拉到 1.5s (A5)

**Files:**
- Modify: `frontend/src/views/location-map/HistoryTrajectory.vue` (style 块, Sprint 2B Task 8 加的 mode-flip CSS)

- [ ] **Step 1: 改 leave-active 时长**

搜索 `.mode-flip-enter-active` 找到 Sprint 2B 加的 transition CSS:

```css
/* Sprint 2B Plan B: mode flip transition */
.mode-flip-enter-active, .mode-flip-leave-active {
  transition: opacity 0.3s ease;
}
.mode-flip-enter-from, .mode-flip-leave-to { opacity: 0; }
```

替换为:

```css
/* Sprint 2C: A5 mode flip transition — leave-active 拉到 1.5s 实现幽灵渐隐感, enter-active 保持 0.3s 快速进入 */
.mode-flip-enter-active {
  transition: opacity 0.3s ease;
}
.mode-flip-leave-active {
  transition: opacity 1.5s ease;
}
.mode-flip-enter-from, .mode-flip-leave-to { opacity: 0; }
```

- [ ] **Step 2: grep 验证**

```bash
node -e "const s=require('fs').readFileSync('d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue','utf-8');
console.log('leave-active 1.5s 命中:', /\.mode-flip-leave-active\s*{\s*transition:\s*opacity\s+1\.5s/m.test(s) ? 'YES' : 'NO');
console.log('enter-active 0.3s 命中:', /\.mode-flip-enter-active\s*{\s*transition:\s*opacity\s+0\.3s/m.test(s) ? 'YES' : 'NO');"
```

期望两项均 `YES`.

---

## Task 3: HistoryIndoorView.vue 接 props + A3 marker 光圈

**Files:**
- Modify: `frontend/src/views/location-map/HistoryIndoorView.vue`

> **目标**: HistoryIndoorView 加 2 个新 props (playing / dwellLabelVisible) + .hm-dot 加 playing class CSS animation.

- [ ] **Step 1: 加 props 定义**

找到 Sprint 2B Task 2 加的 defineProps 块:

```js
const props = defineProps({
  projectId: { type: Number, default: null },
  initialAreaId: { type: Number, default: null },
  initialFloorId: { type: Number, default: null },
  // History mode 专属
  trajectoriesMap: { type: globalThis.Map, default: () => new globalThis.Map() },
  currentPlaybackTs: { type: Number, default: 0 },
})
```

加 2 个 props:

```js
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
})
```

- [ ] **Step 2: template 修改 .history-marker, 加 :class="{ playing }"**

搜索 `class="history-marker"` 找到 marker 渲染 (Sprint 2B Task 6 加的):

```html
<template v-for="t in trackedAll" :key="`mk-${t.device_id}`">
  <div v-if="currentMarkerOf(t)"
       class="history-marker"
       :style="historyMarkerStyle(t)">
    <div class="hm-dot"></div>
    <div class="hm-label">{{ t._device?.name || `设备 ${t.device_id}` }}</div>
  </div>
</template>
```

改为:

```html
<template v-for="t in trackedAll" :key="`mk-${t.device_id}`">
  <div v-if="currentMarkerOf(t)"
       class="history-marker"
       :class="{ playing: props.playing }"
       :style="historyMarkerStyle(t)">
    <div class="hm-dot"></div>
    <div class="hm-label">{{ t._device?.name || `设备 ${t.device_id}` }}</div>
  </div>
</template>
```

- [ ] **Step 3: CSS 加 .history-marker.playing .hm-dot + @keyframes marker-glow**

搜索 `.hm-dot {` 找到 Sprint 2B Task 6 加的 .hm-dot 块. 在它**之后** (不替换原 .hm-dot) 追加:

```css
/* Sprint 2C: A3 当前帧 marker 光圈 (仅 playing=true 时呼吸) */
.history-marker.playing .hm-dot {
  animation: marker-glow 1.4s ease-in-out infinite;
}
@keyframes marker-glow {
  0%, 100% {
    box-shadow: 0 0 8px var(--marker-color, #3b82f6),
                0 1px 4px rgba(0, 0, 0, 0.4);
  }
  50% {
    box-shadow: 0 0 18px var(--marker-color, #3b82f6),
                0 0 28px var(--marker-color, #3b82f6),
                0 1px 4px rgba(0, 0, 0, 0.4);
  }
}
```

- [ ] **Step 4: grep 验证**

```bash
node -e "const s=require('fs').readFileSync('d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue','utf-8');
['playing:','dwellLabelVisible:','history-marker.playing','@keyframes marker-glow',':class=\"{ playing'].forEach(k=>console.log(k,'命中:', (s.match(new RegExp(k.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&'),'g'))||[]).length))"
```

期望每项 `命中: ≥1`.

---

## Task 4: HistoryIndoorView.vue A1 跨楼层 toast

**Files:**
- Modify: `frontend/src/views/location-map/HistoryIndoorView.vue`

> **目标**: 跨楼层切换时, indoor view 左上角浮起 toast 1.5s 提示"从 XX 楼层 [x,y] 切来", 跟 Sprint 2B floorArrow 同款 transient ref pattern.

- [ ] **Step 1: 加 ref + timer**

搜索 Sprint 2B Task 7 加的 `const floorArrow = ref(null)` 找到楼层箭头状态. 在它**之后**追加:

```js
// Sprint 2C: A1 跨楼层 toast (transient 1.5s)
const ghostToast = ref(null)  // { floorLabel, x, y, color } | null
let _ghostToastTimer = null
```

- [ ] **Step 2: 改写 watch(() => currentFloor.value?.id) — 在箭头之前加 ghostToast 触发**

找到 Sprint 2B Task 7 改写的 watcher:

```js
// Sprint 2B Plan B: 楼层切换 → emit + 触发箭头
watch(() => currentFloor.value?.id, (id) => {
  if (!id) return
  emit('floor:change', id)
  const newNum = currentFloor.value?.floor_num
  if (_prevFloorNum != null && newNum != null && newNum !== _prevFloorNum) {
    floorArrow.value = { direction: newNum > _prevFloorNum ? 'up' : 'down' }
    if (floorArrowTimer) clearTimeout(floorArrowTimer)
    floorArrowTimer = setTimeout(() => { floorArrow.value = null }, 1500)
  }
  _prevFloorNum = newNum
})
```

整体替换为 (含 oldId 第二参 + ghost toast 触发):

```js
// Sprint 2B Plan B + 2C: 楼层切换 → emit + 触发箭头 + A1 ghost toast
watch(() => currentFloor.value?.id, (id, oldId) => {
  if (!id) return
  emit('floor:change', id)
  const newNum = currentFloor.value?.floor_num
  if (_prevFloorNum != null && newNum != null && newNum !== _prevFloorNum) {
    floorArrow.value = { direction: newNum > _prevFloorNum ? 'up' : 'down' }
    if (floorArrowTimer) clearTimeout(floorArrowTimer)
    floorArrowTimer = setTimeout(() => { floorArrow.value = null }, 1500)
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
  _prevFloorNum = newNum
})
```

- [ ] **Step 3: template 加 ghost toast DOM**

搜索 Sprint 2B Task 7 加的 floor-arrow transition. 在 `<transition name="floor-arrow">...</transition>` 块**之前** (同级位置, 都在 .center-floor 内) 加 ghost toast:

```html
<!-- Sprint 2C: A1 跨楼层 ghost toast (左上角, 1.5s 渐隐) -->
<transition name="ghost-fade">
  <div v-if="ghostToast" class="indoor-ghost-toast">
    <div class="igt-dot" :style="{ background: ghostToast.color }"></div>
    <span>从 {{ ghostToast.floorLabel }} (x={{ ghostToast.x.toFixed(0) }}, y={{ ghostToast.y.toFixed(0) }}) 切来</span>
  </div>
</transition>
```

- [ ] **Step 4: CSS 加 ghost toast 样式**

在 `<style scoped>` 末尾 (Sprint 2B 已加的 floor-arrow CSS 之后), 追加:

```css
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
  background: rgba(0, 0, 0, 0.78);
  color: #fff;
  font-size: 12px;
  border-radius: 6px;
  pointer-events: none;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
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
```

- [ ] **Step 5: grep 验证**

```bash
node -e "const s=require('fs').readFileSync('d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue','utf-8');
['ghostToast','indoor-ghost-toast','ghost-fade','_ghostToastTimer','切来'].forEach(k=>console.log(k,'命中:', (s.match(new RegExp(k.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&'),'g'))||[]).length))"
```

期望每项 `命中: ≥1`.

---

## Task 5: HistoryIndoorView.vue A2 跨楼层起点 pulse

**Files:**
- Modify: `frontend/src/views/location-map/HistoryIndoorView.vue`

> **目标**: 跨楼层切换瞬间, 在新楼层最早 indoor 点位置画一个 SVG `<circle>` CSS pulse 2 次 (~1.5s 总时长) 引导视线.

- [ ] **Step 1: 加 ref + timer**

在 Task 4 的 `ghostToast` ref 之后 (或同一个 Sprint 2C 块内) 追加:

```js
// Sprint 2C: A2 跨楼层起点 pulse (transient 2 次 ~1.6s)
const _floorStartPulse = ref(null)  // { x, y, color } | null
let _startPulseTimer = null
```

- [ ] **Step 2: 改写 watch 在 ghost toast 之后加起点 pulse 触发**

找到 Task 4 改写的 watcher, 在 `_prevFloorNum = newNum` 之前追加:

```js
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
```

注意: 这块要在 `_prevFloorNum = newNum` 之前 (因为后者是结束语), 跟 ghostToast 同级 if (oldId) 块。

- [ ] **Step 3: SVG 内追加起点 pulse circle**

搜索 `<svg v-if="currentFloor"` 找到 Sprint 2B Task 6 加的 trajectory-overlay. 在最后一个 `<circle v-for="(s, si) in floorStops"` 块**之后**, `</svg>` **之前**, 追加:

```html
        <!-- Sprint 2C: A2 跨楼层起点 pulse circle (CSS animation 2 次) -->
        <circle v-if="_floorStartPulse"
                class="trajectory-start-pulse"
                :cx="_floorStartPulse.x * (currentFloor.scale || 1)"
                :cy="_floorStartPulse.y * (currentFloor.scale || 1)"
                :r="trajectoryStrokeWidth * 2"
                :stroke="_floorStartPulse.color"
                fill="none"
                :style="{ '--pulse-r-base': (trajectoryStrokeWidth * 2) + 'px', '--pulse-stroke-w': trajectoryStrokeWidth }" />
```

- [ ] **Step 4: CSS 加 keyframes**

在 `<style scoped>` 末尾 (Task 4 ghost toast CSS 之后) 追加:

```css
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
```

> **注意 (跟 spec §8 一致)**: SVG `<circle>` 的 `r` 属性 CSS animation 在 Chrome 支持但 Safari/老 Edge 可能不渲染 — 当前用户主要 Chrome, 不做 SMIL fallback. 仅 stroke-width + opacity 变化跨浏览器 OK.

- [ ] **Step 5: grep 验证**

```bash
node -e "const s=require('fs').readFileSync('d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue','utf-8');
['_floorStartPulse','trajectory-start-pulse','@keyframes svg-start-pulse','_startPulseTimer'].forEach(k=>console.log(k,'命中:', (s.match(new RegExp(k.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&'),'g'))||[]).length))"
```

期望每项 `命中: ≥1`.

---

## Task 6: HistoryIndoorView.vue A4 停留点 label HTML 层

**Files:**
- Modify: `frontend/src/views/location-map/HistoryIndoorView.vue`

> **目标**: 在 .history-markers-layer 内, floorStops 数据驱动一组 HTML stop-label, 受 props.dwellLabelVisible 控制. SVG `<text>` 不用 (会被 boardTransform 扭曲).

- [ ] **Step 1: 加 stopLabelStyle + formatDwellShort 两个 helper**

搜索 Sprint 2B Task 6 加的 `const floorStops = computed(` 找到 floorStops. 在它**之后**追加 2 个 helper:

```js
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
```

- [ ] **Step 2: 跑 helper 自测**

写临时文件 `d:/tmp/test_dwell_short.mjs`:

```js
function formatDwellShort(seconds) {
  const sec = Math.round(seconds || 0)
  if (sec < 60) return `${sec}秒`
  if (sec < 3600) return `${Math.floor(sec / 60)}min`
  return `${Math.floor(sec / 3600)}h${Math.floor((sec % 3600) / 60)}min`
}
console.log('30s (expect "30秒"):', formatDwellShort(30))
console.log('720s (expect "12min"):', formatDwellShort(720))
console.log('3900s (expect "1h5min"):', formatDwellShort(3900))
console.log('0s (expect "0秒"):', formatDwellShort(0))
console.log('59.4s (expect "59秒"):', formatDwellShort(59.4))
console.log('60s (expect "1min"):', formatDwellShort(60))
```

```bash
node d:/tmp/test_dwell_short.mjs
```

期望输出:
```
30s (expect "30秒"): 30秒
720s (expect "12min"): 12min
3900s (expect "1h5min"): 1h5min
0s (expect "0秒"): 0秒
59.4s (expect "59秒"): 59秒
60s (expect "1min"): 1min
```

- [ ] **Step 3: template 在 .history-markers-layer 内追加 stop-label 块**

搜索 `class="history-markers-layer"` 找到 Sprint 2B Task 6 加的 marker 层. 当前结构 (示意):

```html
<div class="history-markers-layer">
  <template v-for="t in trackedAll" :key="`mk-${t.device_id}`">
    <div v-if="currentMarkerOf(t)" ... class="history-marker" ...>
      ...
    </div>
  </template>
</div>
```

在 marker template 之后, `</div>` (markers-layer 关闭) **之前** 追加:

```html
    <!-- Sprint 2C: A4 停留点时长 label (HTML 层, 受 dwellLabelVisible 控制) -->
    <template v-if="dwellLabelVisible" v-for="(s, si) in floorStops" :key="`stoplabel-${si}`">
      <div class="stop-label" :style="stopLabelStyle(s)">
        {{ formatDwellShort(s.duration_s) }}
      </div>
    </template>
```

- [ ] **Step 4: CSS 加 .stop-label**

在 `<style scoped>` 末尾 (Task 5 svg-start-pulse 之后) 追加:

```css
/* Sprint 2C: A4 停留点时长 label */
.stop-label {
  font-size: 11px;
  color: #fff;
  background: var(--label-color, #3b82f6);
  padding: 2px 6px;
  border-radius: 3px;
  white-space: nowrap;
  pointer-events: none;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.4);
  font-weight: 500;
}
```

- [ ] **Step 5: grep 验证**

```bash
node -e "const s=require('fs').readFileSync('d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue','utf-8');
['stopLabelStyle','formatDwellShort','class=\"stop-label\"','dwellLabelVisible','stoplabel-'].forEach(k=>console.log(k,'命中:', (s.match(new RegExp(k.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&'),'g'))||[]).length))"
```

期望每项 `命中: ≥1`.

---

## Task 7: scp + 服务器 build + docker cp + 部署验证

**Files:**
- 2 个 vue 改动文件 → 服务器 `/root/Netflex_claude/Netflex/frontend/src/views/location-map/`

- [ ] **Step 1: scp 改动到服务器**

```bash
SERVER=100.73.245.109
BASE=/root/Netflex_claude/Netflex/frontend/src/views/location-map

scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryTrajectory.vue \
    root@$SERVER:$BASE/HistoryTrajectory.vue
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/HistoryIndoorView.vue \
    root@$SERVER:$BASE/HistoryIndoorView.vue
```

期望: 2 个 scp 都无报错.

- [ ] **Step 2: 服务器 docker build**

```bash
ssh root@100.73.245.109 "cd /root/Netflex_claude/Netflex && docker run --rm -v \$(pwd)/frontend:/app -w /app node:20-slim sh -c 'npm run build 2>&1 | tail -10'"
```

期望: `✓ built in X.XXs` + 看到 `HistoryTrajectory-<hash>.js` chunk (含 HistoryIndoorView 静态 import 合并). 无 error.

- [ ] **Step 3: docker cp dist + 切换**

```bash
ssh root@100.73.245.109 "docker cp /root/Netflex_claude/Netflex/frontend/dist netflex-app:/app/frontend/dist_new && docker exec netflex-app bash -c 'rm -rf /app/frontend/dist.bak; mv /app/frontend/dist /app/frontend/dist.bak && mv /app/frontend/dist_new /app/frontend/dist' && echo '✓ swapped'"
```

期望: `✓ swapped`.

- [ ] **Step 4: curl :5003 md5 vs 磁盘 dist md5 验证**

```bash
ssh root@100.73.245.109 "curl -s http://localhost:5003/ | md5sum; md5sum /root/Netflex_claude/Netflex/frontend/dist/index.html"
```

期望: 两个 md5 一致 (容器 nginx serve === 磁盘 dist/index.html).

- [ ] **Step 5: 请用户操作 (说明文本, 不自执行)**

```
请在浏览器 Ctrl+F5 强刷后, 走完 V1-V5 验证清单:

V1: device 102 (Mock 对讲机-A-02, out-in-out) 8x 播放
   → 看跨边界时 view 整体 fade 1.5s 是否更柔和 (相对 Sprint 2B 的 300ms)

V2: device 103 (Mock 对讲机-B-01, indoor-cross-floor) 8x 播放
   → 看 Default1→Default2 切换瞬间:
   - 左上角 toast "从 Default1 (x=..., y=...) 切来" 1.5s 渐隐
   - 新楼层起点位置 CSS pulse 圆圈 2 次 (~1.5s)
   - 右侧 ↑ 箭头 (Sprint 2B 已有)

V3: 任一 device indoor 段, 点 ▶ 播放
   → marker 圆点带呼吸光圈 (1.4s 周期 box-shadow scale)

V4: 任一 device indoor 段, ❚❚ 暂停
   → marker 光圈消失 (静态), 但 stop-label "12min"/"30秒" 保持

V5: 顶部 "显示停留时长" toggle 关
   → 所有 stop-label 隐藏, 停留点圆圈保留

任何视觉问题请截图反馈.
```

---

## Task 8: 用户验证通过后 commit + SERVER_CHANGELOG + make deploy (不自执行)

**等用户**:
- V1-V5 截图验证通过
- 显式说 "commit" 或类似

**届时:**
1. 写 `SERVER_CHANGELOG(3).md` 追加 Sprint 2C 条目 (列出 6 task + V1-V5 结果)
2. 服务器 `git add` + commit (commit message 含 Sprint 2C / 5 项 A1-A5 / spec + plan 引用)
3. 服务器 `make deploy` 烘 image (固化进 image, 避免容器重启回滚)
4. 更新 memory `project_location_engine_planning` 标记阶段 1 ✅ 完整 (Sprint 0/1/1.5/2A/2B/2C 全部 close)
5. 准备进阶段 2 后端引擎 brainstorming

> 此 Task **不要**直接执行, 等用户指令.

---

## Self-Review

### Spec 覆盖检查 (spec § → plan task 对应)

| spec § | 内容 | 对应 task |
|---|---|---|
| §1.1 A1 | 跨楼层 toast 1.5s | Task 4 |
| §1.1 A2 | 起点 pulse 2 次 | Task 5 |
| §1.1 A3 | marker 光圈 (playing 时) | Task 3 |
| §1.1 A4 | 停留 label + toggle | Task 1 (toggle state lift) + Task 6 (label 实现) |
| §1.1 A5 | mode flip leave-active 1.5s | Task 2 |
| §5.1 | formatDwellShort 自测 | Task 6 Step 2 (含 6 case) |
| §5.2 | V1-V5 用户验证 | Task 7 Step 5 |
| §6 部署 | scp + docker build + docker cp + curl 验证 | Task 7 |
| §7 完成准则 | commit + make deploy + memory 更新 | Task 8 (等指令) |

### Placeholder 扫描

- [x] 无 "TBD" / "TODO" / "implement later"
- [x] 所有 step 都给完整代码片段 + 完整命令 + 期望输出
- [x] grep 验证脚本可直接 copy/paste

### 类型 + 命名一致性

- `ghostToast` ref payload `{ floorLabel, x, y, color }` — Task 4 定义, Task 4 template/CSS 一致使用 ✓
- `_floorStartPulse` ref payload `{ x, y, color }` — Task 5 定义并使用 ✓
- `playing` (Boolean) prop — Task 3 props 定义, Task 3 template `:class="{ playing: props.playing }"`, Task 1 父组件 `:playing="playing"` ✓
- `dwellLabelVisible` (Boolean) prop — Task 3 props 定义, Task 6 template `v-if="dwellLabelVisible"`, Task 1 父组件 state lift + `:dwell-label-visible="dwellLabelVisible"` ✓
- `formatDwellShort(seconds)` — Task 6 定义, Task 6 template 调用 ✓
- `stopLabelStyle(s)` — Task 6 定义, Task 6 template 调用; 接受 `floorStops` 数组元素 `{ x, y, duration_s, color }` (Sprint 2B Task 6 定义的, 字段对齐 ✓)
- `trajectoryStrokeWidth` (computed) — Sprint 2B Plan B Round 4 已有, Task 5 复用 ✓
- watch `(id, oldId) =>` 第二参 oldId — Vue 3 标准, Task 4 和 Task 5 同一个 watcher 内都用 ✓

### 已知风险点 / 边界

1. **A2 SVG circle CSS animation 兼容性** — Chrome OK, Safari/老 Edge 可能仅 stroke-width+opacity 生效 r 属性不动. 当前用户 Chrome, 不做 SMIL fallback (spec §8 已注明)
2. **A1 toast 坐标 toFixed(0)** — device 104 (long-dwell ±1m 抖动) 始终显示同一数字; 视觉上接受 (这是 toast 不是定位数据)
3. **A5 折中-1 非 spec 严格** — 若用户 V1 验证觉得"还不像幽灵, 像整体黑屏", 后续可加 A5-折中-2 (角落 toast) 单独补丁, 当前不预先做
4. **device 104 mock 抖动** — 停留圆圈位置基本重叠, label 也重叠; 验证 A4 用 device 102/103 看效果, spec §8 已注明

---

## 执行 Handoff

Plan 已保存到 `docs/superpowers/plans/2026-05-27-location-map-stage1-sprint2c-polish-plan.md`.

两种执行方式:

**1. Subagent-Driven (推荐)** — 每 task 派 fresh subagent (Sonnet 已够), 完工 review diff, 减少主 session context

**2. Inline 执行** — 在当前 session 跑 executing-plans, 跟 Sprint 2B 同款节奏

请选择.
