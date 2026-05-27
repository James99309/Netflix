# 定位地图阶段 1 — Sprint 2C (收尾) 设计 spec: 历史轨迹视觉打磨

**日期**: 2026-05-27
**状态**: brainstorming 完成, 待用户复审签字
**作者**: Claude (Opus 4.7 1M) + 用户对话沉淀

**项目位置**: 定位引擎三阶段路线 → 阶段 1 (业务呈现) → **Sprint 2C 阶段 1 收尾**

**前驱**:
- Sprint 2A (commit `f32d2a2`): HistoryTrajectory outdoor 完整可用
- Sprint 2B Plan B (commit `5738b09`, image `6fa145be`): HistoryIndoorView 复制路线 + 5 hotfix
- spec §4.3 决策 12 B "幽灵延续 + 跨楼层 pulse" — Plan B 简化了 5 项, 本 Sprint 收尾补齐

**Memory**:
- `project_location_engine_planning` — 三阶段路线骨架, Sprint 2C 范围
- `feedback_vue_watch_raf_skip` — RAF 同步调 helper 模式 (本 sprint 部分场景复用)
- `feedback_svg_viewbox_stroke_width` — SVG 单位换算原则
- `feedback_props_pass_through_not_enough` — 子组件 watch props 同步

---

## 1. 范围

### 1.1 本 Sprint 产出

Sprint 2B Plan B 因"故障域隔离 + 路径冲突"明确简化掉的 5 项视觉打磨, 本 sprint 补齐:

| ID | spec § | 描述 |
|---|---|---|
| A1 | §4.3 | 跨楼层切换时, 左上角 toast 显示"从 Default1 [x=80, y=50] 切来", 1.5s 渐隐 |
| A2 | §4.3 | 跨楼层切换时, 新楼层轨迹起点 CSS pulse 2 次 (~1.5s) 引导视线 |
| A3 | §4.3 | indoor 当前帧 marker, 仅 `playing=true` 时呼吸光圈 (CSS infinite pulse) |
| A4 | §4.3 | indoor 停留点圆圈加时长 label ("12min"), 默认显示 + 顶部 toggle 可关 |
| A5 | §4.3 | outdoor↔indoor 切换 transition `leave-active` 从 300ms 拉到 1500ms, 视觉更柔和 (折中-1 路线, 非 spec 严格"末点保留") |

### 1.2 本 Sprint **不**做

- 不动 Sprint 2A outdoor 渲染 (现状已签字)
- 不动 trajectoryRenderer.js / douglasPeucker.js / trajectoryStats.js / trajectoryInterp.js
- 不动 LocationMapBase.vue / IndoorView.vue / IndoorViewEmbedded.vue (Plan B 故障域隔离原则)
- 不动 mock.js (现 4 模板足够)
- 不实现 spec §4.3 决策 12 B 严格版"主视图 zoom in 进建筑 ~500ms 动画 + 末点保留" — 跟当前 view flip 路径冲突, 留阶段 2 重做

### 1.3 阶段 1 收尾标识

Sprint 2C 交付后, memory `project_location_engine_planning` 阶段 1 标记 ✅ 完整, 准备进阶段 2 后端引擎 brainstorming。

---

## 2. 4 个核心设计决策 (用户签字)

| # | 决策点 | 选择 |
|---|---|---|
| D1 | A1+A5 幽灵延续实现路径 | A1 走"角落 toast 卡片"(文本提示型 ghost) / A5 走"transition leave-active 拉到 1500ms" (跟现状基础上微调) |
| D2 | A3 marker 光圈触发条件 | 仅 `playing=true` 时 pulse, 区分"静态查看 vs 播放中" |
| D3 | A4 停留 label 显示策略 | 默认显示 + 顶部 toggle 可关 |
| D4 | A2 起点 pulse 触发时机 | 仅跨楼层切换时 (同 area 内 floor 变化), 跟 A1 同机触发 |

---

## 3. 文件改动

### 新建
无 — A1 toast 用 `ref` + `setTimeout` 局部处理 (Sprint 2B `floorArrow` 同款 transient ref 模式), 不需要抽通用 ghostManager。

### 修改

```
frontend/src/views/location-map/HistoryTrajectory.vue
  + 顶部 toolbar 加 "显示停留时长" toggle (state: dwellLabelVisible)
  + 传 :playing + :dwell-label-visible props 给 HistoryIndoorView
  + <style scoped> .mode-flip-leave-active transition 0.3s → 1.5s (A5)

frontend/src/views/location-map/HistoryIndoorView.vue
  + props: playing (Boolean) / dwellLabelVisible (Boolean)
  + ghostToast ref + watch(currentFloor) 注入 A1 toast 状态 + 1500ms setTimeout 清
  + _floorStartPulse ref + watch(currentFloor) 注入 A2 起点 pulse 数据 + 1600ms setTimeout 清
  + template: SVG 内 <circle class="trajectory-start-pulse"> (A2)
  + template: .history-markers-layer 加停留点 label HTML 层 (A4)
  + template: indoor view 内左上角 toast 卡片 (A1)
  + template: .history-marker 加 :class="{ playing }" (A3)
  + script: formatDwellShort(s) helper
  + script: stopLabelStyle(s) helper
  + style: @keyframes start-pulse (A2)
  + style: @keyframes marker-glow (A3)
  + style: .stop-label / .indoor-ghost-toast (A1+A4)
```

### 删除
无

---

## 4. 详细设计

### 4.1 A1 — 跨楼层 toast 卡片

**状态**: `const ghostToast = ref(null)`, 形如 `{ floorLabel, x, y, color, expiresAt }`

**触发**: `watch(() => currentFloor.value?.id, (newId, oldId) => {...})` 内 — Sprint 2B Task 7 已有此 watcher (楼层箭头逻辑). 增量:

```js
// 旧楼层切前: 找任一 tracked target 在旧楼层的最后一个 indoor 点
if (oldId) {
  const oldFloorLabel = (currentArea.value?.floors || []).find(f => f.id === oldId)?.name
                      || (currentArea.value?.floors || []).find(f => f.id === oldId)?.floor_num
  for (const t of trackedAll.value) {
    const lastOnOldFloor = [...((t.points) || [])]
      .reverse()
      .find(p => p.mode === 'indoor' && p.indoor?.floor_id === oldId)
    if (lastOnOldFloor) {
      ghostToast.value = {
        floorLabel: oldFloorLabel || `F${oldId}`,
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
```

**template** (新增, 放 .indoor-center 内):

```html
<transition name="ghost-fade">
  <div v-if="ghostToast" class="indoor-ghost-toast">
    <div class="igt-dot" :style="{ background: ghostToast.color }"></div>
    <span>从 {{ ghostToast.floorLabel }} (x={{ ghostToast.x.toFixed(0) }}, y={{ ghostToast.y.toFixed(0) }}) 切来</span>
  </div>
</transition>
```

**CSS**:

```css
.indoor-ghost-toast {
  position: absolute;
  top: 18px; left: 18px;
  z-index: 20;
  display: flex; align-items: center; gap: 8px;
  padding: 8px 14px;
  background: rgba(0, 0, 0, 0.78);
  color: #fff;
  font-size: 12px;
  border-radius: 6px;
  pointer-events: none;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
}
.igt-dot { width: 10px; height: 10px; border-radius: 50%; }
.ghost-fade-enter-active, .ghost-fade-leave-active { transition: opacity 0.3s, transform 0.3s; }
.ghost-fade-enter-from { opacity: 0; transform: translateY(-6px); }
.ghost-fade-leave-to { opacity: 0; transform: translateX(-6px); }
```

### 4.2 A2 — 跨楼层起点 pulse 2 次

**状态**: `const _floorStartPulse = ref(null)`, 形如 `{ x, y, color }`

**触发**: 跟 A1 同一个 `watch(() => currentFloor.value?.id)` 内, 追加块:

```js
// 新楼层起点: 找新楼层最早 indoor 点
for (const t of trackedAll.value) {
  const firstOnNewFloor = (t.points || []).find(p =>
    p.mode === 'indoor' && p.indoor?.floor_id === newId)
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
```

**template** (在 SVG `.trajectory-overlay` 内追加, stop circle 之后):

```html
<circle v-if="_floorStartPulse"
        class="trajectory-start-pulse"
        :cx="_floorStartPulse.x * (currentFloor.scale || 1)"
        :cy="_floorStartPulse.y * (currentFloor.scale || 1)"
        :r="trajectoryStrokeWidth * 2"
        :stroke="_floorStartPulse.color"
        fill="none"
        :style="{ '--pulse-stroke-w': trajectoryStrokeWidth }" />
```

**CSS** (SVG attribute animation, 不能用 box-shadow):

```css
@keyframes svg-start-pulse {
  0%   { stroke-width: var(--pulse-stroke-w, 6); opacity: 1.0; r: var(--pulse-r-base, 8); }
  100% { stroke-width: 2; opacity: 0; r: calc(var(--pulse-r-base, 8) * 4); }
}
.trajectory-start-pulse {
  animation: svg-start-pulse 0.75s ease-out 2 forwards;
}
```

> **注意**: SVG `<circle>` 的 `r` 属性在 Chrome 通过 CSS animation 支持; Safari/老 Edge 可能需 `<animate>` SMIL fallback. mock 测试环境 Chrome 优先, 不做 fallback (留 backlog if 兼容性投诉).

### 4.3 A3 — marker 光圈 (playing 时)

**props 新增**: HistoryTrajectory → HistoryIndoorView 传 `:playing="playing"`.

**template 改**:

```html
<div v-if="currentMarkerOf(t)"
     class="history-marker"
     :class="{ playing: playing }"
     :style="historyMarkerStyle(t)">
  <div class="hm-dot"></div>
  <div class="hm-label">{{ t._device?.name || `设备 ${t.device_id}` }}</div>
</div>
```

**CSS**:

```css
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

### 4.4 A4 — 停留点时长 label + toggle

**state 归属**: HistoryTrajectory 顶部 toolbar 内 `const dwellLabelVisible = ref(true)`, 通过 prop 传给 HistoryIndoorView。Toolbar 用现有 `TrajectoryQueryBar` 旁边的 slot 或独立 div。

**HistoryTrajectory template 增**:

```html
<!-- 在 TrajectoryQueryBar 之后, history__body 之前 -->
<div class="history-toolbar-right">
  <label class="toolbar-toggle">
    <input type="checkbox" v-model="dwellLabelVisible" />
    <span>显示停留时长</span>
  </label>
</div>
```

> 实际位置: 加在 TrajectoryQueryBar `</TrajectoryQueryBar>` 标签后面的同一行 (横向布局) 或单独一行; CSS 调整 `display: flex; justify-content: flex-end`. 实施时按视觉决定。

**HistoryIndoorView 增** (.history-markers-layer 内, 追加在 marker 循环之后):

```html
<template v-if="dwellLabelVisible" v-for="(s, si) in floorStops" :key="`stoplabel-${si}`">
  <div class="stop-label" :style="stopLabelStyle(s)">
    {{ formatDwellShort(s.duration_s) }}
  </div>
</template>
```

**helper**:

```js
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
  const s = Math.round(seconds || 0)
  if (s < 60) return `${s}秒`
  if (s < 3600) return `${Math.floor(s / 60)}min`
  return `${Math.floor(s / 3600)}h${Math.floor((s % 3600) / 60)}min`
}
```

**CSS**:

```css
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

### 4.5 A5 — mode flip transition leave-active 拉到 1500ms

**改动唯一一行 CSS** (HistoryTrajectory.vue):

```css
/* 前: 0.3s, 后: 1.5s */
.mode-flip-leave-active { transition: opacity 1.5s ease; }
.mode-flip-enter-active { transition: opacity 0.3s ease; }  /* 新 view 快速进入, 不延迟 */
```

> **设计意图**: leave-active 拉长 = 旧 view 慢慢淡出, 用户能看到外景轨迹"慢慢隐去"; enter-active 保持 300ms = 新 view 快速进入避免空白期太长。非 spec 严格"末点保留半透明 1-2s 后渐隐", 是工程折中, 视觉上是"整体 fade 而不是单独末点"。

---

## 5. 测试策略

### 5.1 单元自测

`formatDwellShort` 写一个最小 node 自测 (~5 行):

```js
import { /* TODO: 不导出, inline 在 .vue 内 */ } from '...'
console.log(formatDwellShort(30))     // '30秒'
console.log(formatDwellShort(720))    // '12min'
console.log(formatDwellShort(3900))   // '1h5min'
```

> 备选: 把 `formatDwellShort` 提到 `frontend/src/views/location-map/history/formatTime.js` 作纯 util 文件方便测. 实施时按 plan 决定。

### 5.2 集成验证 (不主动 Playwright, 用户验)

| 验证项 | 操作 | 期望 |
|---|---|---|
| V1 | device 102 (out-in-out) 8x 播放, 跨边界 | view 整体 fade 1.5s (相对 Sprint 2B 现状 300ms 更柔和) |
| V2 | device 103 (跨楼层) 8x 播放, 跨 Default1→2 | 左上角 toast "从 Default1 [x=140, y=100] 切来" 1.5s 渐隐 + 新楼层起点 pulse 圆圈 2 次 + 右侧 ↑ 箭头 (Sprint 2B 已有) |
| V3 | 任一 device indoor 段, 点 ▶ 播放 | marker 圆点带呼吸光圈 (1.4s 周期, box-shadow scale) |
| V4 | 任一 device indoor 段, ❚❚ 暂停 | marker 光圈消失 (静态), 但 stop-label "12min" 保持显示 |
| V5 | 顶部 "显示停留时长" toggle 关 | 所有 stop-label 隐藏, 圆圈保留 |

---

## 6. 部署

跟 Sprint 2B 同款:
1. scp 改动文件到 host `/root/Netflex_claude/Netflex/frontend/src/...`
2. `docker run --rm -v $(pwd)/frontend:/app -w /app node:20-slim sh -c 'npm run build'` (host node 太老)
3. docker cp dist → netflex-app
4. curl :5003 md5 vs dist md5 验证
5. 用户截图 / 录屏验证 V1-V5
6. 用户显式 `commit` 后: git add + commit + make deploy 烘 image + 写 SERVER_CHANGELOG(3).md

---

## 7. 完成准则

- A1-A5 五项交付并通过用户 V1-V5 验证
- 服务器 commit + `make deploy` 固化进 image (避免容器重启回滚)
- SERVER_CHANGELOG(3).md 追加 Sprint 2C 条目
- memory `project_location_engine_planning` 阶段 1 标记 ✅ 完整 (Sprint 0/1/1.5/2A/2B/2C 全部 close), 切换到阶段 2 brainstorming 状态

---

## 8. 已知风险与限制

1. **A2 SVG circle r 属性 CSS animation 兼容性**: Chrome 支持, Safari/老 Edge 可能不渲染. 当前用户主要用 Chrome (Tailscale 连服务器场景), 不做 SMIL fallback, 出问题再补。
2. **A1 toast 文本中坐标显示精度**: `x.toFixed(0)` 直接 round 到米, 移动小的场景 (如 device 104 long-dwell ±1m) 显示永远是同一数字. 视觉上接受 (这是 toast 不是定位数据).
3. **A5 折中-1 视觉非 spec 严格**: 用户 V1 验证时若觉得"还不像幽灵, 像整体黑屏", 后续可追加 A5-折中-2 (角落 toast) 作为补丁. 当前不预先做。
4. **mock 数据 device 104 (long-dwell) ±1m 抖动**: 停留点圆圈位置基本重叠, label 也会重叠. 验证 A4 用 device 102/103 看效果。

---

## 9. 关联

- spec 前驱: `docs/superpowers/specs/2026-05-26-location-map-stage1-presentation-spec.md` §4.3 (决策 12 B)
- spec 前驱: `docs/superpowers/specs/2026-05-26-location-map-stage1-sprint2-design.md` (Sprint 2B 原 spec, Self-Review §限制 接受了 5 项简化)
- 上游 commits: Sprint 2B `5738b09` / Sprint 2A `f32d2a2` / Sprint 1.5 `74bb2d0`
- 下一步: 阶段 1 close 后, brainstorming 阶段 2 后端引擎设计 (memory `project_location_engine_planning` 阶段 2 决策点)
