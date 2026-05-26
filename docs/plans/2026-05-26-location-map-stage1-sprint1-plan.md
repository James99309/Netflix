# 定位地图阶段 1 — Sprint 1: 实时定位完整功能 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 Sprint 0 交付的 `RealtimePositioning.vue` shell (仅占位 banner + LocationMapBase) 扩成 spec §3 的完整业务页 — 顶部模式 tab、左侧设备列表 + chip filter、右侧详情抽屉、右上室外统计浮卡、右下楼层立面图、marker icon + 状态环 + cluster、多目标跟踪 ≤5 + primary + 拖尾、智能跟随、Mock SSE 1Hz 推流接入.

**Architecture:**
- 沿 Sprint 0 既定边界: **LocationMapBase 不管业务态**, 只暴露 AMap 实例 + indoor marker 容器 DOM + indoor 像素坐标转换. RealtimePositioning 通过 `ref` + `map:ready` 拿到这些底层引用, 自行管理 markers / cluster / tracking.
- Outdoor markers = `AMap.Marker(content: DOM)` + `AMap.MarkerCluster`. Indoor markers = DOM 绝对定位在 `getMarkerLayer()` div 内, 像素坐标由 LocationMapBase 新暴露的 `floorWorldToPixel(x, y)` 算.
- 实时数据全部走 Sprint 0 的 `positionsService` (`VITE_USE_POSITIONS_MOCK=1` 默认 Mock). 阶段 2 后端 Mock 推流器落地后切 `VITE_USE_POSITIONS_MOCK=0` 零代码改动.
- 跟踪态用 Pinia store (`useTrackingStore`), 跨子组件共享 (DeviceListPanel checkbox / Drawer 按钮 / marker 单击 / "群体视图" 按钮 — 4 个入口写一份状态).
- 视觉规范: 黄色 banner 删除, 整页全屏 grid (左 280 / 中 flex / 右 360 抽屉抽出时占据 + 右下立面图浮在中区).

**Tech Stack:**
- 前端: Vue 3.5 + Pinia + vue-router 4 + Vite (现有 stack)
- 地图: AMap JS API 2.0 (`AMap.Marker`, `AMap.MarkerCluster`, `AMap.LngLat`)
- 图标: 沿用 `frontend/src/utils/deviceIcons.js` 等现有 SVG icon 库 (Sprint 0 LocationMapBase 区域 marker 已用)
- UI: 现有 `NfDrawer`, `NfButton`, `NfBadge`, `NfChip` (alarm-center 用过)
- 部署: docker cp dist + curl md5 验证 (memory `feedback_deploy_verify_port`)

**Sprint context:**
- 本 Sprint = 阶段 1 实施 Sprint 1 (实时定位完整功能). Sprint 2 (历史轨迹完整功能) + 旧 `Trajectory.vue` 删除 留后续 plan.
- 阶段 2 (后端引擎) + 阶段 3 (真实数据对接) 不在本 Sprint 范围.
- 本 Sprint 完成后 Sprint 0 的 `RealtimePositioning.vue` 占位 banner 删除, 整页变成功能页.

**Spec 引用:** [docs/superpowers/specs/2026-05-26-location-map-stage1-presentation-spec.md](../specs/2026-05-26-location-map-stage1-presentation-spec.md) §3 (实时定位)

**Sprint 0 已交付 (依赖前提):**
- `LocationMapBase.vue` (~710 行) — props `projectId/readOnly`, emit `area:dblclick/indoor:enter/indoor:exit/floor:change/map:ready`, expose `enterIndoor/exitIndoor/switchFloor/getMarkerLayer`
- `services/positions/` — `mock.js`(`getPosition/getSnapshot/streamPositions/getTrajectory/getProjectStats`) + `http.js` + `index.js` factory (env 切换)
- 权限码 `location:view` 已 seed, engineer/operator/viewer 均有
- 路由 `/location-map/realtime` 已配 `requiresPermission: location:view`

**关键 Memory 约束:**
- `feedback_frontend_build_first` — 大块前端改动必须 build 再 commit; host node 不合适, 用 `node:20-slim` docker run
- `feedback_deploy_verify_port` — curl 验 `:5003`, 不是 `:80`
- `feedback_no_playwright_global_audit` — 视觉验证全部让用户截图, 不主动 Playwright
- `feedback_no_auto_commit` — build + deploy 后停下等用户验证, 显式指令再 commit
- `feedback_silent_class_hotpatch` — docker cp 后立即本地 git status / 回拷确认
- `feedback_windows_tmp_edit_path` — Win `bash /tmp/x ≠ Edit tool /tmp/x` (Edit 落 `D:\tmp\`)
- `feedback_lucide_map_shadow` — lucide `Map` icon 别遮蔽 `globalThis.Map`; **本 Sprint 多处用 Map() 构造器, 谨慎**
- `feedback_loca_hasside_quirk` — AMap loca `hasSide` 进 setStyle (本 Sprint 不用 loca, 但 cluster 视觉可能踩 AMap API quirk, 谨记参数有时进 constructor 有时进 setOptions)
- `ui_table_pagination_sticky` — 列表/抽屉里的分页器都用 `NfPagination` sticky bottom
- `feedback_business_layering_principle` — 实时定位属"业务应用"层, **默认隐藏 suppressed/affects_health=false 设备**, 抽屉里再显示完整告警 (本 Sprint 影响过滤逻辑)

---

## File Structure (Sprint 1 改动清单)

### 新增 (12 文件)

```
frontend/src/views/location-map/
  ├── RealtimePositioning.vue              ← Sprint 0 已建, Sprint 1 完整重写 (banner 删 + 整合所有子组件)
  └── components/
      ├── ModeSwitcher.vue                 (新) §3.2 顶部 tab + selector
      ├── DeviceListPanel.vue              (新) §3.9 左侧列表 + chip filter + 搜索
      ├── DeviceDetailDrawer.vue           (新) §3.5 右侧详情抽屉
      ├── DeviceMarkerTooltip.vue          (新) §3.5 hover marker 简略 tooltip (DOM 浮层)
      ├── OutdoorStatsPanel.vue            (新) §3.6 右上室外浮卡
      ├── FloorElevation.vue               (新) §3.8 右下楼层立面图
      └── LocationMapBase.vue              ← Sprint 0 已建, Sprint 1 扩展 (暴露 map 实例 + floorWorldToPixel + outdoor marker 容器)

frontend/src/views/location-map/realtime/    ← Sprint 1 新子目录, 跟 components/ 区分: components/ 放 view 内的 UI 子组件, realtime/ 放 pure JS 业务模块
  ├── markerRenderer.js                    (新) §3.3 marker icon + 状态环 HTML 模板 + DOM 工厂
  ├── markerCluster.js                     (新) §3.7 AMap.MarkerCluster 接入 + 阈值
  ├── smartFollow.js                       (新) §3.3 智能跟随逻辑 (mode 切换时聚焦目标)
  └── trailRenderer.js                     (新) §3.4 跟踪拖尾点连线

frontend/src/stores/
  └── tracking.js                          (新) §3.4 Pinia: 多目标 ≤5, primary, 选中入口统一
```

### 修改 (1 文件)

- **修改** `frontend/src/views/location-map/components/LocationMapBase.vue`:
  - Sprint 0 已 expose `enterIndoor/exitIndoor/switchFloor/getMarkerLayer`. Sprint 1 新增 expose:
    - `getMapInstance()` — 直接返回 AMap.Map 实例, RealtimePositioning 用于 add outdoor markers/cluster
    - `floorWorldToPixel(x, y)` — 当前 indoor floor 的米坐标 → marker 容器内像素坐标
    - `getCurrentFloor()` — 当前 indoor 楼层 (含 floor_id, label, 图纸宽高 px)
  - Sprint 0 emit `map:ready(mapInst)` 已经够, Sprint 1 不动 emit 表
  - 新增 emit `floor:resize` (window resize / 进出 indoor 触发, 让 RealtimePositioning 重算 indoor marker 像素)

### 删除 / 废弃 (0 文件)

- 旧 `LocationMap.vue` 仍标 deprecated 不删 (Sprint 0 已处理)
- 旧 `Trajectory.vue` 仍标 deprecated 不删 (Sprint 2 落地后删)

---

## 总览 Tasks 顺序与依赖

| # | Task | 依赖 | 估时 |
|---|---|---|---|
| 1 | LocationMapBase 扩展 (3 个新 expose + 1 个新 emit) | Sprint 0 | 2-3h |
| 2 | markerRenderer.js + markerCluster.js (纯 JS) | T1 | 3-4h |
| 3 | tracking.js Pinia store | — (独立) | 2h |
| 4 | trailRenderer.js + smartFollow.js | T1, T3 | 3h |
| 5 | ModeSwitcher.vue | T1 (要 map 实例) | 2h |
| 6 | DeviceListPanel.vue | T3 (tracking store) | 3-4h |
| 7 | DeviceDetailDrawer.vue + DeviceMarkerTooltip.vue | T3 | 4h |
| 8 | OutdoorStatsPanel.vue | — (独立) | 2-3h |
| 9 | FloorElevation.vue | T1 (要 getCurrentFloor) | 2-3h |
| 10 | RealtimePositioning.vue 主整合 + SSE 接入 | T1-T9 | 4-5h |
| 11 | Build + deploy + 用户视觉验证 | T10 | 2h |

**总估时**: 4-5 天 (单人), 派 subagent 并行 T2/T3/T5/T6/T7/T8/T9 可压到 2.5-3 天 (但 T10 必须等所有前置).

---

## Task 1: LocationMapBase 扩展 (暴露 map 实例 + indoor 坐标转换)

**Files:**
- Modify: `frontend/src/views/location-map/components/LocationMapBase.vue` (defineExpose 块 + indoor 进入 handler + 新增 emit `floor:resize`)

**Why this is first**: Sprint 1 所有 marker/cluster 渲染都需要拿 AMap.Map 实例和 indoor 像素坐标. 这是底层依赖, 不先做后面所有组件都没法测.

- [ ] **Step 1.1: 拉本地查 Sprint 0 LocationMapBase 当前 expose 块**

```bash
ssh root@192.168.2.69 'docker cp netflex-app:/app/frontend/src/views/location-map/components/LocationMapBase.vue /tmp/LocationMapBase.vue'
scp root@192.168.2.69:/tmp/LocationMapBase.vue "D:/tmp/LocationMapBase.vue"
```

Open in editor, locate:
- Line ~59: `const emit = defineEmits([...])`
- Line ~579: `async function enterIndoor(building)` — 注意当前 indoor 加载完图纸后已经有图纸宽高变量 (查 `floorPlanImg.width` / `floorPlanImg.height` 之类), Step 1.4 复用
- Line ~706: `defineExpose({ ... })`

- [ ] **Step 1.2: Edit — 在 defineEmits 加 `floor:resize` 事件**

文件: `frontend/src/views/location-map/components/LocationMapBase.vue`

old_string:
```js
const emit = defineEmits(['area:dblclick', 'indoor:enter', 'indoor:exit', 'floor:change', 'map:ready'])
```

new_string:
```js
const emit = defineEmits(['area:dblclick', 'indoor:enter', 'indoor:exit', 'floor:change', 'floor:resize', 'map:ready'])
```

- [ ] **Step 1.3: Edit — 在 enterIndoor 完成图纸加载后新增 emit `floor:resize`**

定位 enterIndoor 函数 (~Line 579). 图纸加载完毕后 (找到 `floorPlanOverlayEl.value` style 设置完, 或 `floorPlanImg.onload` 之后) 加 emit:

old_string (示例 — 实际位置以 sprint 0 文件为准, 找到 `emit('indoor:enter'` 那行):
```js
  emit('indoor:enter', building)
}
```

new_string:
```js
  emit('indoor:enter', building)
  // Sprint 1: 通知 RealtimePositioning 重算 indoor marker 像素 (依赖 floorWorldToPixel)
  await nextTick()
  emit('floor:resize')
}
```

确认 `nextTick` 已 import. 如果没有, 在 script setup 顶部 imports 加:

```js
import { nextTick } from 'vue'
```

(若 `import { ref, ... } from 'vue'` 已有, 在已有 import 块加 `nextTick` 即可.)

- [ ] **Step 1.4: Edit — exitIndoor 同样 emit `floor:resize` (清掉 indoor marker)**

定位 `function exitIndoor()` (~Line 625):

old_string:
```js
  emit('indoor:exit')
}
```

new_string:
```js
  emit('indoor:exit')
  emit('floor:resize')  // Sprint 1: 通知业务层 indoor markers 已失效
}
```

- [ ] **Step 1.5: Edit — 在 window resize listener 也加 emit `floor:resize`**

定位 `onMounted` 或现有 `window.addEventListener('resize', ...)` 调用. 如果没有 resize listener, 在 onMounted 内加:

old_string (示例 — 实际找 onMounted 末尾):
```js
  emit('map:ready', map)
})
```

new_string:
```js
  emit('map:ready', map)

  const resizeHandler = () => emit('floor:resize')
  window.addEventListener('resize', resizeHandler)
  onUnmounted(() => window.removeEventListener('resize', resizeHandler))
})
```

注意: `onUnmounted` 嵌在 `onMounted` 内合法 (Vue 3.5 ok), 也可单独提到 setup 顶层 — 风格统一即可.

确认 `onUnmounted` 已 import. 若无, 在 imports 加.

- [ ] **Step 1.6: Edit — 新增 3 个 expose 函数 (放在 script setup 末尾, defineExpose 之前)**

定位 `defineExpose({` (~Line 706). 在它之前加 3 个新函数:

old_string:
```js
defineExpose({
  enterIndoor: enterIndoorViaPolygon,
  exitIndoor: exitIndoorManual,
  switchFloor,
  getMarkerLayer() { return indoorMarkerLayerEl.value },
})
```

new_string:
```js
// ===== Sprint 1: 业务层访问底层资源 =====
function getMapInstance() {
  return map
}

/**
 * 当前 indoor 楼层米坐标 → marker 容器内像素坐标.
 * 依赖: floorPlanOverlayEl 当前 indoor 图纸的实际渲染 width/height (CSS px), 以及图纸的米尺度.
 * 简化模型 (本 Sprint 阶段): 假设图纸 (px) 与图纸 (m) 等比例线性映射, 原点在图纸左上角.
 *   pixelX = x * (overlayWidthPx / floorWidthMeters)
 *   pixelY = y * (overlayHeightPx / floorHeightMeters)
 * 楼层 meta (米尺度) 从 building.floors[i] 拿: floor.width_m / floor.height_m.
 * 如果 meta 缺失, 退化为以图纸像素直接作为米坐标 (1m=1px), 视觉会偏但不崩.
 */
function floorWorldToPixel(x, y) {
  const overlay = floorPlanOverlayEl.value
  if (!overlay || !currentFloor.value) return { px: 0, py: 0 }
  const rect = overlay.getBoundingClientRect()
  const layerRect = indoorMarkerLayerEl.value?.getBoundingClientRect()
  if (!layerRect) return { px: 0, py: 0 }
  const widthM = Number(currentFloor.value.width_m) || rect.width
  const heightM = Number(currentFloor.value.height_m) || rect.height
  // 图纸在 marker layer 内的偏移
  const offsetX = rect.left - layerRect.left
  const offsetY = rect.top - layerRect.top
  return {
    px: offsetX + (x / widthM) * rect.width,
    py: offsetY + (y / heightM) * rect.height,
  }
}

function getCurrentFloor() {
  // currentFloor 是 Sprint 0 内部用的 ref, 存当前进入的 floor 对象 (含 id/label/width_m/height_m).
  // 若 Sprint 0 未保留此 ref 而是用别的变量, 此处适配真实变量名.
  return currentFloor.value
}

defineExpose({
  enterIndoor: enterIndoorViaPolygon,
  exitIndoor: exitIndoorManual,
  switchFloor,
  getMarkerLayer() { return indoorMarkerLayerEl.value },
  getMapInstance,
  floorWorldToPixel,
  getCurrentFloor,
})
```

**关键依赖检查**:
- Sprint 0 代码内必须有一个保存当前 indoor 楼层的 ref (大概率叫 `currentFloor` 或 `activeFloor` 或在 `enterIndoor` 内 set 到某 ref). 用 `grep -n "currentFloor\|activeFloor" /tmp/LocationMapBase.vue` 找到正确变量名, 若不叫 `currentFloor`, 替换上面 `currentFloor.value` 为实际变量名.
- 若 Sprint 0 代码内**完全没保留**当前 floor 对象 (仅传给 emit 没存 ref), 需要先加一个 ref:
  ```js
  const currentFloor = ref(null)
  ```
  并在 `enterIndoor` 内 `currentFloor.value = building.floors?.[0] || null` (假设默认选首层).

- [ ] **Step 1.7: scp + docker cp 回服务器**

```bash
scp "D:/tmp/LocationMapBase.vue" root@192.168.2.69:/tmp/LocationMapBase.vue
ssh root@192.168.2.69 'docker cp /tmp/LocationMapBase.vue netflex-app:/app/frontend/src/views/location-map/components/LocationMapBase.vue'
```

- [ ] **Step 1.8: 同步回本地 mirror**

```bash
cp "D:/tmp/LocationMapBase.vue" "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/LocationMapBase.vue"
```

(等所有 task 完成后用户授权 git commit, 不要本 Task 单独 commit.)

- [ ] **Step 1.9: 静态验证 Sprint 0 page 没退化 (没引入语法错)**

```bash
ssh root@192.168.2.69 'docker exec netflex-app node -e "const fs=require(\"fs\");const c=fs.readFileSync(\"/app/frontend/src/views/location-map/components/LocationMapBase.vue\",\"utf8\");console.log(\"size:\",c.length,\"lines:\",c.split(\"\\n\").length);console.log(\"expose hit:\",c.includes(\"getMapInstance\")&&c.includes(\"floorWorldToPixel\")&&c.includes(\"getCurrentFloor\"));"'
```

Expected: `size: ~30000` (sprint 0 是 28222), lines: ~750. `expose hit: true`.

(本 task 暂不 build, 留 Task 11 一并 build.)

---

## Task 2: markerRenderer.js — 设备 icon + 状态环 HTML 生成

**Files:**
- Create: `frontend/src/views/location-map/realtime/markerRenderer.js`

**Goal:** 纯 JS 模块, 输入设备 + 状态 → 输出 DOM 节点 (或 HTML 字符串), 用于:
- Outdoor: `AMap.Marker({ content: dom })`
- Indoor: 直接 appendChild 到 marker 容器 div

规范来自 spec §3.3:
- 本体: 设备类型 SVG icon
- status 环: 在线绿 / 告警红 + pulse / 离线灰 + opacity 0.4
- 跟踪高亮环: 蓝色 3px (仅选中)
- primary 标识: 白色内描边 (仅 primary)

- [ ] **Step 2.1: 新建文件 `frontend/src/views/location-map/realtime/markerRenderer.js`**

```js
/**
 * markerRenderer.js — 实时定位 marker DOM 工厂.
 *
 * 输入: device 元数据 + 实时位置 + 选中态. 输出: DOM 节点 (caller 决定如何挂载).
 * 视觉规范: spec §3.3 (icon + 状态环 + 跟踪环 + primary 内描边).
 *
 * 不做的事:
 *   - 不接触 AMap (caller 包成 AMap.Marker 或自行定位)
 *   - 不管定位逻辑 (caller 给好 x/y 或 lnglat)
 *   - 不持有跟踪态 (caller 传 selected/isPrimary boolean)
 */

import { getDeviceIconSvg } from '../../../utils/deviceIcons'

/**
 * @param {Object} opts
 * @param {Object} opts.device              - { device_id, name, product_type_id, ... }
 * @param {'online'|'alarm'|'offline'} opts.status
 * @param {boolean} opts.selected           - 是否处于跟踪状态
 * @param {boolean} opts.isPrimary          - 是否 primary follow
 * @param {boolean} opts.stale              - 是否 stale (心跳超时)
 * @returns {HTMLDivElement}
 */
export function createMarkerEl({ device, status, selected, isPrimary, stale }) {
  const root = document.createElement('div')
  root.className = 'rt-marker'
  root.dataset.deviceId = String(device.device_id)
  root.dataset.status = status
  if (selected) root.classList.add('rt-marker--selected')
  if (isPrimary) root.classList.add('rt-marker--primary')
  if (stale) root.classList.add('rt-marker--stale')

  // 嵌套结构: 跟踪环 (外) → status 环 (中) → icon (内)
  // CSS 在 RealtimePositioning.vue 内统一定义 (style not scoped 部分, 见 Task 10)
  root.innerHTML = `
    <div class="rt-marker__track-ring"></div>
    <div class="rt-marker__status-ring rt-marker__status-ring--${status}"></div>
    <div class="rt-marker__icon">${getDeviceIconSvg(device.product_type_id, 18)}</div>
  `
  return root
}

/**
 * 增量更新已有 marker 的状态 (避免重建 DOM).
 */
export function updateMarkerEl(el, { status, selected, isPrimary, stale }) {
  if (!el) return
  el.dataset.status = status
  el.classList.toggle('rt-marker--selected', !!selected)
  el.classList.toggle('rt-marker--primary', !!isPrimary)
  el.classList.toggle('rt-marker--stale', !!stale)
  const ring = el.querySelector('.rt-marker__status-ring')
  if (ring) {
    ring.className = `rt-marker__status-ring rt-marker__status-ring--${status}`
  }
}

/**
 * 派生 status 从 device 数据 + 告警状态.
 * 规则 (spec §3.3 + memory feedback_business_layering_principle):
 *   - device.alarm_active (含 affects_health 的非 suppressed 告警) → 'alarm'
 *   - device.is_alive === false → 'offline'
 *   - 否则 'online'
 *
 * 注意: 静态设备 (信标点) 不进 RealtimePositioning markers (spec §5.4), caller 应先过滤.
 */
export function deriveStatus(device) {
  if (device.alarm_active) return 'alarm'
  if (device.is_alive === false) return 'offline'
  return 'online'
}
```

- [ ] **Step 2.2: 验证 deviceIcons utility 存在 + 签名一致**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "export.*getDeviceIconSvg\|^export" /app/frontend/src/utils/deviceIcons.js | head -10'
```

Expected: 看到 `getDeviceIconSvg` 已 export.

若签名不是 `(productTypeId, size)`, 调整 Task 2.1 内 `getDeviceIconSvg(device.product_type_id, 18)` 调用. 若该 util 不存在或 alarm-center 用的是别的 helper, 改用现有 helper (grep `deviceIcons\|getDeviceIcon\|productTypeIcon` 找).

- [ ] **Step 2.3: scp 到服务器, 准备 mkdir**

```bash
ssh root@192.168.2.69 'docker exec netflex-app mkdir -p /app/frontend/src/views/location-map/realtime'
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/markerRenderer.js" root@192.168.2.69:/tmp/markerRenderer.js
ssh root@192.168.2.69 'docker cp /tmp/markerRenderer.js netflex-app:/app/frontend/src/views/location-map/realtime/markerRenderer.js'
```

(注意路径里 Windows 文件夹: 先在本地 `D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/` 下创 `realtime/` 子目录后再 Write 文件.)

- [ ] **Step 2.4: 静态验证 markerRenderer 导出齐**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "^export" /app/frontend/src/views/location-map/realtime/markerRenderer.js'
```

Expected: 3 行 — `export function createMarkerEl`, `export function updateMarkerEl`, `export function deriveStatus`.

---

## Task 3: tracking.js Pinia store — 多目标跟踪态

**Files:**
- Create: `frontend/src/stores/tracking.js`

**Why独立**: §3.4 多目标跟踪态被 4 个入口共享 (列表 checkbox / marker 单击 / 抽屉按钮 / 群体视图按钮) — 必须中央化, 不能在 RealtimePositioning 本地 ref.

- [ ] **Step 3.1: 查现有 stores 命名风格**

```bash
ssh root@192.168.2.69 'docker exec netflex-app ls /app/frontend/src/stores/ | head -20'
```

确认风格 (大概率 `defineStore('xxx', () => {...})` 组合式 API, alarm-center / project 等 store 都用这风格).

- [ ] **Step 3.2: 新建文件 `frontend/src/stores/tracking.js`**

```js
/**
 * tracking.js — 实时定位多目标跟踪 store.
 *
 * spec §3.4:
 *   - 多目标 ≤ 5
 *   - primary = 1 个 (默认最新选中, 可手动切)
 *   - 跟踪入口 4 个: 列表 checkbox / marker 单击 (Ctrl 多选) / 抽屉按钮 / 群体视图
 *   - viewport follow primary
 *
 * 拖尾数据由 trailRenderer.js 单独管 (这里不存历史轨迹点, 只存当前跟踪 ID 集).
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const MAX_TRACKED = 5

export const useTrackingStore = defineStore('tracking', () => {
  /** @type {import('vue').Ref<Set<number>>} */
  const trackedIds = ref(new Set())
  /** @type {import('vue').Ref<number|null>} */
  const primaryId = ref(null)
  /** 最近一次满载的错误提示, 给 UI 弹 toast 用 */
  const lastFullError = ref(0)

  const tracked = computed(() => Array.from(trackedIds.value))
  const isTracked = computed(() => (id) => trackedIds.value.has(id))
  const isPrimary = computed(() => (id) => primaryId.value === id)
  const isFull = computed(() => trackedIds.value.size >= MAX_TRACKED)

  function track(id) {
    id = Number(id)
    if (!Number.isFinite(id)) return false
    if (trackedIds.value.has(id)) {
      primaryId.value = id  // 重复点击就切 primary
      return true
    }
    if (trackedIds.value.size >= MAX_TRACKED) {
      lastFullError.value = Date.now()
      return false
    }
    // Set 重新赋值触发 reactivity
    const next = new Set(trackedIds.value)
    next.add(id)
    trackedIds.value = next
    primaryId.value = id
    return true
  }

  function untrack(id) {
    id = Number(id)
    if (!trackedIds.value.has(id)) return false
    const next = new Set(trackedIds.value)
    next.delete(id)
    trackedIds.value = next
    if (primaryId.value === id) {
      primaryId.value = next.size > 0 ? Array.from(next).pop() : null
    }
    return true
  }

  function toggle(id) {
    if (trackedIds.value.has(Number(id))) return untrack(id)
    return track(id)
  }

  function setPrimary(id) {
    id = Number(id)
    if (!trackedIds.value.has(id)) return false
    primaryId.value = id
    return true
  }

  function clear() {
    trackedIds.value = new Set()
    primaryId.value = null
  }

  return {
    trackedIds, primaryId, lastFullError,
    tracked, isTracked, isPrimary, isFull,
    track, untrack, toggle, setPrimary, clear,
    MAX_TRACKED,
  }
})
```

- [ ] **Step 3.3: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/stores/tracking.js" root@192.168.2.69:/tmp/tracking.js
ssh root@192.168.2.69 'docker cp /tmp/tracking.js netflex-app:/app/frontend/src/stores/tracking.js'
```

- [ ] **Step 3.4: 静态验证导出 + 关键 API 名称**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "useTrackingStore\|MAX_TRACKED\|track\|untrack\|setPrimary" /app/frontend/src/stores/tracking.js'
```

Expected: 命中 `useTrackingStore`, `MAX_TRACKED`, 以及 `track/untrack/setPrimary/toggle/clear/isTracked/isPrimary/isFull` 全部.

---

## Task 4: trailRenderer.js + smartFollow.js — 拖尾 + 智能跟随

**Files:**
- Create: `frontend/src/views/location-map/realtime/trailRenderer.js`
- Create: `frontend/src/views/location-map/realtime/smartFollow.js`

- [ ] **Step 4.1: 新建 `trailRenderer.js`**

文件: `frontend/src/views/location-map/realtime/trailRenderer.js`

```js
/**
 * trailRenderer.js — 跟踪拖尾点连线管理.
 *
 * spec §3.4: 仅跟踪目标显示, 默认时长 5s, 5-10 个点连线 (alpha 渐变).
 *
 * 数据结构:
 *   trails = { [deviceId]: [{ ts, lng, lat, mode, x, y, floor_id }, ...] }
 *   头部 = 最旧, 尾部 = 最新.
 *
 * Outdoor 拖尾用 AMap.Polyline (色彩渐变近似: 多段 polyline 不同 opacity).
 * Indoor 拖尾用 SVG <polyline> overlay 在 marker layer 内.
 *
 * Sprint 1 阶段: 只实现 outdoor 拖尾 (AMap.Polyline). Indoor 拖尾留 TODO,
 * 但 buffer 数据结构通用 — Sprint 2 历史轨迹一并解决室内段渲染.
 */

const TRAIL_DURATION_MS = 5000
const MAX_POINTS = 10

export function createTrailManager({ map }) {
  /** @type {Map<number, Array<{ts:number, lng:number, lat:number, mode:string, x?:number, y?:number, floor_id?:number}>>} */
  const trails = new globalThis.Map()
  /** @type {Map<number, Array<any>>} AMap.Polyline 实例 (每段一条, 用于 alpha 渐变) */
  const polylines = new globalThis.Map()

  function appendPoint(deviceId, point) {
    deviceId = Number(deviceId)
    let buf = trails.get(deviceId)
    if (!buf) { buf = []; trails.set(deviceId, buf) }
    buf.push({ ...point, ts: point.ts || Date.now() })
    // 时间窗 + 点数双重裁剪
    const cutoff = Date.now() - TRAIL_DURATION_MS
    while (buf.length > 0 && buf[0].ts < cutoff) buf.shift()
    while (buf.length > MAX_POINTS) buf.shift()
    _redraw(deviceId, buf)
  }

  function removeDevice(deviceId) {
    deviceId = Number(deviceId)
    trails.delete(deviceId)
    const olds = polylines.get(deviceId) || []
    olds.forEach(l => map.remove(l))
    polylines.delete(deviceId)
  }

  function clear() {
    for (const id of Array.from(polylines.keys())) removeDevice(id)
  }

  function _redraw(deviceId, buf) {
    // 清旧 polyline
    const olds = polylines.get(deviceId) || []
    olds.forEach(l => map.remove(l))
    const newSegs = []

    // 只对 outdoor 段画线 (本 Sprint)
    const outdoorPoints = buf.filter(p => p.mode === 'outdoor' && Number.isFinite(p.lng))
    if (outdoorPoints.length < 2) {
      polylines.set(deviceId, newSegs)
      return
    }

    // 分段画, 每段 opacity = i / total (越新越亮)
    for (let i = 0; i < outdoorPoints.length - 1; i++) {
      const opacity = (i + 1) / outdoorPoints.length
      const seg = new window.AMap.Polyline({
        path: [
          [outdoorPoints[i].lng, outdoorPoints[i].lat],
          [outdoorPoints[i + 1].lng, outdoorPoints[i + 1].lat],
        ],
        strokeColor: '#3b82f6',
        strokeWeight: 3,
        strokeOpacity: opacity,
        zIndex: 50,
      })
      map.add(seg)
      newSegs.push(seg)
    }
    polylines.set(deviceId, newSegs)
  }

  function destroy() {
    clear()
  }

  return { appendPoint, removeDevice, clear, destroy }
}
```

- [ ] **Step 4.2: 新建 `smartFollow.js`**

文件: `frontend/src/views/location-map/realtime/smartFollow.js`

```js
/**
 * smartFollow.js — spec §3.3 切换状态智能跟随.
 *
 * 输入: ModeSwitcher 切换事件 (outdoor ⇆ indoor), 当前 primary 跟踪目标, primary 当前位置.
 * 输出: 调用 map / LocationMapBase 命令式 API (panTo / enterIndoor / exitIndoor / switchFloor).
 *
 * 决策表 (spec §3.3):
 *   切到 indoor + primary 是 indoor 设备  → enterIndoor + switchFloor + panTo(x,y)
 *   切到 indoor + primary 是 outdoor 设备 → 清 primary + 提示 "目标在室外, 已取消跟踪"
 *   切到 outdoor + primary 是 indoor 设备 → exitIndoor + panTo(area center)
 *   切到 outdoor + primary 是 outdoor 设备 → 留 indoor 出去 + panTo(primary lng/lat)
 *   primary === null → 仅切模式, 不动 viewport
 */

export function makeSmartFollow({ baseRef, trackingStore, toast }) {
  /**
   * @param {'outdoor'|'indoor'} targetMode
   * @param {Object|null} primaryPosition  - { device_id, mode, outdoor?, indoor?, area_id? }
   * @param {Array} areas                  - 用于查 area center (indoor → outdoor 回退用)
   */
  async function switchTo(targetMode, primaryPosition, areas) {
    const base = baseRef.value
    if (!base) return

    if (!primaryPosition) {
      // 无跟踪目标, 仅切模式
      if (targetMode === 'outdoor') base.exitIndoor()
      return
    }

    if (targetMode === 'indoor') {
      if (primaryPosition.mode === 'indoor') {
        const area = areas.find(a => a.id === primaryPosition.indoor?.area_id)
        if (area) {
          base.enterIndoor(area)
          // 等图纸加载完再 panTo (LocationMapBase enterIndoor 内部 emit floor:resize 时 indoor 已就绪)
          if (primaryPosition.indoor?.floor_id) {
            base.switchFloor(primaryPosition.indoor.floor_id)
          }
          // panTo 用 indoor 坐标转 px → 由调用方在 RealtimePositioning 内做 (smartFollow 不直接动 DOM)
        }
      } else {
        // primary 在室外, 切 indoor 时清选中
        trackingStore.clear()
        toast?.('目标在室外, 已取消跟踪')
      }
      return
    }

    if (targetMode === 'outdoor') {
      base.exitIndoor()
      if (primaryPosition.mode === 'outdoor' && primaryPosition.outdoor) {
        const map = base.getMapInstance?.()
        map?.panTo([primaryPosition.outdoor.lng, primaryPosition.outdoor.lat])
      } else if (primaryPosition.mode === 'indoor') {
        // 飞到 primary 所属区域 center
        const area = areas.find(a => a.id === primaryPosition.indoor?.area_id)
        const center = area && (area.center_lnglat || [area.center_lng, area.center_lat])
        if (center && Number.isFinite(center[0])) {
          const map = base.getMapInstance?.()
          map?.panTo(center)
        }
      }
    }
  }

  return { switchTo }
}
```

**API 边界注意**:
- `baseRef` 是父组件传入的 `ref(null)` (即 `<LocationMapBase ref="baseRef" />`), 不是 props
- 没拿到 base.getMapInstance? 这是 Task 1 加的 expose. 若 Task 1 漏加, smartFollow 会静默 fallback 不 panTo, **后果只是少了智能跟随的一半视觉行为不会崩**

- [ ] **Step 4.3: scp 两个文件**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/trailRenderer.js" root@192.168.2.69:/tmp/trailRenderer.js
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/smartFollow.js" root@192.168.2.69:/tmp/smartFollow.js
ssh root@192.168.2.69 'docker cp /tmp/trailRenderer.js netflex-app:/app/frontend/src/views/location-map/realtime/trailRenderer.js && docker cp /tmp/smartFollow.js netflex-app:/app/frontend/src/views/location-map/realtime/smartFollow.js'
```

- [ ] **Step 4.4: 静态验证**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "^export" /app/frontend/src/views/location-map/realtime/trailRenderer.js /app/frontend/src/views/location-map/realtime/smartFollow.js'
```

Expected: 2 个文件各 1 个 named export (`createTrailManager`, `makeSmartFollow`).

---

## Task 5: ModeSwitcher.vue — 顶部模式 tab + 区域 selector

**Files:**
- Create: `frontend/src/views/location-map/components/ModeSwitcher.vue`

参考 spec §3.2.

- [ ] **Step 5.1: 新建 `ModeSwitcher.vue`**

文件: `frontend/src/views/location-map/components/ModeSwitcher.vue`

```vue
<!--
  ModeSwitcher.vue — 实时定位顶部模式切换栏.
  spec §3.2: [室外][室内] 大 tab + 区域 selector + live 指示 + 群体视图按钮.

  Props:
    modelValue: 'outdoor' | 'indoor'    — 当前模式 (受控)
    areas: Array<{id, name}>            — 区域列表 (indoor 下拉)
    selectedAreaId: number | null       — 当前选中区域 ID (indoor 下拉受控)
    live: boolean                       — 是否正在接收 SSE (默认 true)
    trackedCount: number                — 当前跟踪人数 (用于"全部框选"按钮 disabled)

  Emits:
    update:modelValue (mode)
    update:selectedAreaId (areaId)
    fit-all                             — 群体视图 (右上"⊞ 全部框选" 按钮)
-->
<template>
  <div class="mode-switcher">
    <div class="mode-switcher__tabs">
      <button
        class="mode-switcher__tab"
        :class="{ active: modelValue === 'outdoor' }"
        @click="$emit('update:modelValue', 'outdoor')"
      >室外</button>
      <button
        class="mode-switcher__tab"
        :class="{ active: modelValue === 'indoor' }"
        @click="$emit('update:modelValue', 'indoor')"
      >室内</button>
    </div>

    <div v-if="modelValue === 'indoor'" class="mode-switcher__area">
      <label class="mode-switcher__area-label">区域:</label>
      <select
        class="mode-switcher__area-select"
        :value="selectedAreaId ?? ''"
        @change="onAreaChange"
      >
        <option value="" disabled>选择区域</option>
        <option v-for="a in areas" :key="a.id" :value="a.id">{{ a.name }}</option>
      </select>
    </div>

    <div class="mode-switcher__live" :class="{ 'is-live': live }">
      <span class="mode-switcher__live-dot"></span>
      <span class="mode-switcher__live-text">{{ live ? '1Hz live' : '已断开' }}</span>
    </div>

    <div class="mode-switcher__actions">
      <button
        class="mode-switcher__fit-all"
        :disabled="trackedCount < 2"
        @click="$emit('fit-all')"
        title="全部跟踪目标 bounding box auto-fit"
      >⊞ 全部框选 ({{ trackedCount }})</button>
    </div>
  </div>
</template>

<script setup>
defineProps({
  modelValue: { type: String, default: 'outdoor' },
  areas: { type: Array, default: () => [] },
  selectedAreaId: { type: Number, default: null },
  live: { type: Boolean, default: true },
  trackedCount: { type: Number, default: 0 },
})

const emit = defineEmits(['update:modelValue', 'update:selectedAreaId', 'fit-all'])

function onAreaChange(e) {
  const v = e.target.value
  emit('update:selectedAreaId', v === '' ? null : Number(v))
}
</script>

<style scoped>
.mode-switcher {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 8px 16px;
  background: #fff;
  border-bottom: 1px solid #e5e7eb;
  font-size: 13px;
}
.mode-switcher__tabs {
  display: inline-flex;
  background: #f3f4f6;
  border-radius: 6px;
  padding: 2px;
}
.mode-switcher__tab {
  padding: 6px 16px;
  border: 0;
  background: transparent;
  border-radius: 4px;
  cursor: pointer;
  color: #4b5563;
  font-weight: 500;
}
.mode-switcher__tab.active {
  background: #fff;
  color: #111827;
  box-shadow: 0 1px 2px rgba(0,0,0,0.06);
}

.mode-switcher__area { display: inline-flex; align-items: center; gap: 6px; }
.mode-switcher__area-label { color: #6b7280; }
.mode-switcher__area-select {
  padding: 4px 10px;
  border: 1px solid #d1d5db;
  border-radius: 4px;
  background: #fff;
  min-width: 120px;
}

.mode-switcher__live {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
  color: #9ca3af;
}
.mode-switcher__live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #9ca3af;
}
.mode-switcher__live.is-live .mode-switcher__live-dot {
  background: #10b981;
  box-shadow: 0 0 0 0 rgba(16,185,129,0.5);
  animation: live-pulse 1.5s infinite;
}
.mode-switcher__live.is-live .mode-switcher__live-text { color: #10b981; }

@keyframes live-pulse {
  0%   { box-shadow: 0 0 0 0   rgba(16,185,129,0.5); }
  100% { box-shadow: 0 0 0 8px rgba(16,185,129,0);   }
}

.mode-switcher__fit-all {
  padding: 6px 12px;
  border: 1px solid #d1d5db;
  background: #fff;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
}
.mode-switcher__fit-all:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
</style>
```

- [ ] **Step 5.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/ModeSwitcher.vue" root@192.168.2.69:/tmp/ModeSwitcher.vue
ssh root@192.168.2.69 'docker cp /tmp/ModeSwitcher.vue netflex-app:/app/frontend/src/views/location-map/components/ModeSwitcher.vue'
```

- [ ] **Step 5.3: 静态验证**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "mode-switcher__tab\|update:modelValue\|fit-all" /app/frontend/src/views/location-map/components/ModeSwitcher.vue'
```

Expected: 3 个 emit 都命中.

---

## Task 6: DeviceListPanel.vue — 左侧设备列表 + chip filter + 搜索

**Files:**
- Create: `frontend/src/views/location-map/components/DeviceListPanel.vue`

spec §3.9 参考.

- [ ] **Step 6.1: 新建 DeviceListPanel.vue**

文件: `frontend/src/views/location-map/components/DeviceListPanel.vue`

```vue
<!--
  DeviceListPanel.vue — 实时定位左侧设备列表 + chip filters + 搜索 + 多选跟踪.
  spec §3.9.

  Props:
    devices: Array<Device>              — 全量设备 (含 position / status)
    mode: 'outdoor' | 'indoor'          — 当前模式 (影响默认折叠 + 列表项 floor 标签显示)
    productTypes: Array<{id,name}>
    systems: Array<{id,name}>
    areas: Array<{id,name}>
    collapsed: boolean                  — 受控折叠态

  Emits:
    update:collapsed (bool)
    hover-device (deviceId | null)
    click-device (deviceId)             — 单击列表项: viewport 飞 + 开抽屉 (父组件做)
-->
<template>
  <aside
    class="device-list-panel"
    :class="{ collapsed }"
  >
    <button class="device-list-panel__toggle" @click="$emit('update:collapsed', !collapsed)">
      <span v-if="collapsed">▶</span>
      <span v-else>◀</span>
    </button>

    <div v-if="!collapsed" class="device-list-panel__body">
      <div class="device-list-panel__head">
        <input
          v-model="search"
          class="device-list-panel__search"
          placeholder="搜索设备名/编号..."
        />
      </div>

      <div class="device-list-panel__filters">
        <details open class="filter-group">
          <summary>类型 ({{ filterTypes.size || '全部' }})</summary>
          <div class="filter-chips">
            <button
              v-for="pt in productTypes"
              :key="pt.id"
              class="chip"
              :class="{ active: filterTypes.has(pt.id) }"
              @click="toggleFilter('types', pt.id)"
            >{{ pt.name }}</button>
          </div>
        </details>

        <details class="filter-group">
          <summary>状态 ({{ filterStatuses.size || '全部' }})</summary>
          <div class="filter-chips">
            <button
              v-for="s in STATUSES"
              :key="s.value"
              class="chip chip--status"
              :class="[`chip--${s.value}`, { active: filterStatuses.has(s.value) }]"
              @click="toggleFilter('statuses', s.value)"
            >{{ s.label }}</button>
          </div>
        </details>

        <details class="filter-group">
          <summary>系统 ({{ filterSystems.size || '全部' }})</summary>
          <div class="filter-chips">
            <button
              v-for="s in systems"
              :key="s.id"
              class="chip"
              :class="{ active: filterSystems.has(s.id) }"
              @click="toggleFilter('systems', s.id)"
            >{{ s.name }}</button>
          </div>
        </details>

        <details class="filter-group">
          <summary>区域 ({{ filterAreas.size || '全部' }})</summary>
          <div class="filter-chips">
            <button
              v-for="a in areas"
              :key="a.id"
              class="chip"
              :class="{ active: filterAreas.has(a.id) }"
              @click="toggleFilter('areas', a.id)"
            >{{ a.name }}</button>
          </div>
        </details>
      </div>

      <div class="device-list-panel__counter">{{ filtered.length }} / {{ devices.length }}</div>

      <ul class="device-list">
        <li
          v-for="d in filtered"
          :key="d.device_id"
          class="device-list__item"
          :class="{ tracked: tracking.isTracked(d.device_id), primary: tracking.isPrimary(d.device_id) }"
          @mouseenter="$emit('hover-device', d.device_id)"
          @mouseleave="$emit('hover-device', null)"
        >
          <input
            type="checkbox"
            class="device-list__checkbox"
            :checked="tracking.isTracked(d.device_id)"
            :disabled="!tracking.isTracked(d.device_id) && tracking.isFull"
            @change="toggleTrack(d)"
            @click.stop
          />
          <span class="device-list__icon" v-html="getIcon(d)"></span>
          <span class="device-list__name" @click.stop="$emit('click-device', d.device_id)">{{ d.name }}</span>
          <span :class="['device-list__status-dot', `is-${d._status}`]"></span>
          <span v-if="mode === 'indoor' && d._floorLabel" class="device-list__floor">{{ d._floorLabel }}</span>
        </li>
        <li v-if="filtered.length === 0" class="device-list__empty">无匹配设备</li>
      </ul>
    </div>
  </aside>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useTrackingStore } from '../../../stores/tracking'
import { getDeviceIconSvg } from '../../../utils/deviceIcons'

const props = defineProps({
  devices: { type: Array, default: () => [] },
  mode: { type: String, default: 'outdoor' },
  productTypes: { type: Array, default: () => [] },
  systems: { type: Array, default: () => [] },
  areas: { type: Array, default: () => [] },
  collapsed: { type: Boolean, default: false },
})

const emit = defineEmits(['update:collapsed', 'hover-device', 'click-device'])

const tracking = useTrackingStore()
const search = ref('')
const filterTypes = ref(new Set())
const filterStatuses = ref(new Set())
const filterSystems = ref(new Set())
const filterAreas = ref(new Set())

const STATUSES = [
  { value: 'online', label: '在线' },
  { value: 'alarm', label: '告警' },
  { value: 'offline', label: '离线' },
]

function toggleFilter(kind, value) {
  const ref_ = {
    types: filterTypes,
    statuses: filterStatuses,
    systems: filterSystems,
    areas: filterAreas,
  }[kind]
  const next = new Set(ref_.value)
  if (next.has(value)) next.delete(value); else next.add(value)
  ref_.value = next
}

function toggleTrack(d) {
  if (tracking.isTracked(d.device_id)) {
    tracking.untrack(d.device_id)
  } else {
    const ok = tracking.track(d.device_id)
    if (!ok) {
      // 满了, 让父组件 toast (这里仅做 store 标记)
    }
  }
}

function getIcon(d) {
  return getDeviceIconSvg(d.product_type_id, 16)
}

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return props.devices.filter(d => {
    if (q && !(`${d.name || ''} ${d.device_code || ''}`).toLowerCase().includes(q)) return false
    if (filterTypes.value.size && !filterTypes.value.has(d.product_type_id)) return false
    if (filterStatuses.value.size && !filterStatuses.value.has(d._status)) return false
    if (filterSystems.value.size && !filterSystems.value.has(d.system_id)) return false
    if (filterAreas.value.size && !filterAreas.value.has(d.area_id)) return false
    return true
  })
})

// 默认折叠规则 (spec §3.9): outdoor 折叠 / indoor 展开
watch(() => props.mode, (m) => {
  emit('update:collapsed', m === 'outdoor')
}, { immediate: false })
</script>

<style scoped>
.device-list-panel {
  position: relative;
  width: 280px;
  background: #fff;
  border-right: 1px solid #e5e7eb;
  display: flex;
  flex-direction: column;
  transition: width 0.15s ease;
}
.device-list-panel.collapsed { width: 28px; }

.device-list-panel__toggle {
  position: absolute;
  top: 8px;
  right: -14px;
  width: 14px;
  height: 28px;
  background: #fff;
  border: 1px solid #e5e7eb;
  border-left: 0;
  border-radius: 0 4px 4px 0;
  cursor: pointer;
  font-size: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2;
}

.device-list-panel__body {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}

.device-list-panel__head { padding: 8px; border-bottom: 1px solid #f3f4f6; }
.device-list-panel__search {
  width: 100%;
  padding: 6px 10px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
  font-size: 13px;
}

.device-list-panel__filters {
  padding: 8px;
  border-bottom: 1px solid #f3f4f6;
  max-height: 35%;
  overflow-y: auto;
}
.filter-group + .filter-group { margin-top: 6px; }
.filter-group summary {
  cursor: pointer;
  font-size: 12px;
  color: #6b7280;
  padding: 4px 0;
}
.filter-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  margin-top: 4px;
}
.chip {
  padding: 3px 8px;
  border: 1px solid #d1d5db;
  background: #fff;
  border-radius: 12px;
  font-size: 11px;
  cursor: pointer;
}
.chip.active { background: #2563eb; color: #fff; border-color: #2563eb; }
.chip--status.chip--online.active { background: #10b981; border-color: #10b981; }
.chip--status.chip--alarm.active { background: #ef4444; border-color: #ef4444; }
.chip--status.chip--offline.active { background: #6b7280; border-color: #6b7280; }

.device-list-panel__counter {
  padding: 4px 12px;
  font-size: 11px;
  color: #9ca3af;
  border-bottom: 1px solid #f3f4f6;
}

.device-list {
  flex: 1;
  overflow-y: auto;
  margin: 0;
  padding: 0;
  list-style: none;
}
.device-list__item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 13px;
  cursor: pointer;
  border-bottom: 1px solid #f9fafb;
}
.device-list__item:hover { background: #f9fafb; }
.device-list__item.tracked { background: #eff6ff; }
.device-list__item.primary { background: #dbeafe; font-weight: 600; }
.device-list__checkbox { margin: 0; cursor: pointer; }
.device-list__icon { display: inline-flex; width: 16px; height: 16px; }
.device-list__name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.device-list__status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
}
.device-list__status-dot.is-online { background: #10b981; }
.device-list__status-dot.is-alarm { background: #ef4444; animation: pulse 1.5s infinite; }
.device-list__status-dot.is-offline { background: #9ca3af; opacity: 0.5; }
.device-list__floor {
  font-size: 11px;
  color: #6b7280;
  padding: 1px 6px;
  background: #f3f4f6;
  border-radius: 3px;
}
.device-list__empty {
  padding: 32px 12px;
  text-align: center;
  color: #9ca3af;
  font-size: 12px;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50%      { opacity: 0.6; transform: scale(1.2); }
}
</style>
```

- [ ] **Step 6.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/DeviceListPanel.vue" root@192.168.2.69:/tmp/DeviceListPanel.vue
ssh root@192.168.2.69 'docker cp /tmp/DeviceListPanel.vue netflex-app:/app/frontend/src/views/location-map/components/DeviceListPanel.vue'
```

- [ ] **Step 6.3: 静态验证**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "useTrackingStore\|toggleFilter\|filterTypes\|filterStatuses\|filterSystems\|filterAreas" /app/frontend/src/views/location-map/components/DeviceListPanel.vue'
```

Expected: tracking store 接入 + 4 个 filter ref + toggleFilter 都命中.

---

## Task 7: DeviceDetailDrawer.vue + DeviceMarkerTooltip.vue — 详情抽屉 + hover

**Files:**
- Create: `frontend/src/views/location-map/components/DeviceDetailDrawer.vue`
- Create: `frontend/src/views/location-map/components/DeviceMarkerTooltip.vue`

spec §3.5 参考.

- [ ] **Step 7.1: 新建 DeviceMarkerTooltip.vue**

文件: `frontend/src/views/location-map/components/DeviceMarkerTooltip.vue`

```vue
<!--
  DeviceMarkerTooltip.vue — hover marker 简略 tooltip.
  spec §3.5: 设备名 + 状态 两行, ~150ms 延迟.

  Props:
    device: Object | null    — null 时不显示
    position: {x:number, y:number}  — 屏幕像素 (相对 viewport), null 时跟随鼠标
-->
<template>
  <transition name="tooltip-fade">
    <div
      v-if="device"
      class="marker-tooltip"
      :style="style"
    >
      <div class="marker-tooltip__name">{{ device.name }}</div>
      <div class="marker-tooltip__status" :class="`is-${status}`">{{ statusLabel }}</div>
    </div>
  </transition>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  device: { type: Object, default: null },
  position: { type: Object, default: null },
  status: { type: String, default: 'online' },
})

const STATUS_LABEL = { online: '在线', alarm: '告警', offline: '离线' }
const statusLabel = computed(() => STATUS_LABEL[props.status] || props.status)

const style = computed(() => {
  if (!props.position) return {}
  return {
    left: `${props.position.x + 12}px`,
    top: `${props.position.y - 28}px`,
  }
})
</script>

<style scoped>
.marker-tooltip {
  position: fixed;
  z-index: 1100;
  background: rgba(17,24,39,0.92);
  color: #fff;
  padding: 6px 10px;
  border-radius: 6px;
  font-size: 12px;
  pointer-events: none;
  box-shadow: 0 4px 12px rgba(0,0,0,0.15);
  max-width: 200px;
}
.marker-tooltip__name { font-weight: 600; }
.marker-tooltip__status { margin-top: 2px; opacity: 0.85; }
.marker-tooltip__status.is-alarm { color: #fca5a5; }
.marker-tooltip__status.is-offline { color: #9ca3af; }

.tooltip-fade-enter-active, .tooltip-fade-leave-active {
  transition: opacity 0.12s;
}
.tooltip-fade-enter-from, .tooltip-fade-leave-to { opacity: 0; }
</style>
```

- [ ] **Step 7.2: 新建 DeviceDetailDrawer.vue**

文件: `frontend/src/views/location-map/components/DeviceDetailDrawer.vue`

```vue
<!--
  DeviceDetailDrawer.vue — 右侧详情抽屉.
  spec §3.5: 360px 抽屉, 字段列表, 多目标 tabs, 5 个快捷按钮.

  Props:
    open: boolean
    devices: Array<DeviceWithPosition>     — 当前选中跟踪目标 (≤5), 抽屉 tabs 切换
    activeId: number | null                — 当前 tab 高亮 (primary)
    mode: 'outdoor' | 'indoor'

  Emits:
    update:open (bool)
    update:activeId (id)
    switch-primary (id)
    track (id)                              — 开始跟踪 (若未在 tracking)
    untrack (id)
    jump-history (id)                       — 跳历史轨迹
    jump-floor (id)                         — outdoor 选中室内设备时 [跳到该楼层]
    open-device (id)                        — [设备详情]: 跳设备中心抽屉
-->
<template>
  <transition name="drawer-slide">
    <aside v-if="open" class="device-detail-drawer">
      <div class="drawer__head">
        <div class="drawer__tabs">
          <button
            v-for="d in devices"
            :key="d.device_id"
            class="drawer__tab"
            :class="{ active: d.device_id === activeId }"
            @click="$emit('update:activeId', d.device_id)"
          >
            <span :class="['drawer__tab-dot', `is-${d._status}`]"></span>
            <span class="drawer__tab-name">{{ d.name }}</span>
          </button>
        </div>
        <button class="drawer__close" @click="$emit('update:open', false)">×</button>
      </div>

      <div v-if="activeDevice" class="drawer__body">
        <!-- 设备名 + ID -->
        <div class="row">
          <div class="row__label">设备</div>
          <div class="row__value">
            <strong>{{ activeDevice.name }}</strong>
            <small class="copy" @click="copy(activeDevice.device_code)">{{ activeDevice.device_code }} ⎘</small>
          </div>
        </div>

        <!-- 类型 -->
        <div class="row">
          <div class="row__label">类型</div>
          <div class="row__value">
            <span class="row__icon" v-html="getIcon(activeDevice)"></span>
            {{ activeDevice.product_type_name || '-' }}
          </div>
        </div>

        <!-- 状态 -->
        <div class="row">
          <div class="row__label">状态</div>
          <div class="row__value">
            <span :class="['status-badge', `is-${activeDevice._status}`]">{{ statusLabel(activeDevice._status) }}</span>
            <small v-if="activeDevice.last_heartbeat_at" class="muted">最后心跳 {{ relativeTime(activeDevice.last_heartbeat_at) }}</small>
          </div>
        </div>

        <!-- 位置 -->
        <div class="row">
          <div class="row__label">位置</div>
          <div class="row__value">
            <template v-if="activeDevice._position?.mode === 'outdoor'">
              <code>{{ fmtLngLat(activeDevice._position.outdoor) }}</code>
              <small v-if="activeDevice.location_desc" class="muted">{{ activeDevice.location_desc }}</small>
            </template>
            <template v-else-if="activeDevice._position?.mode === 'indoor'">
              <span>{{ activeDevice._position.indoor.area_name }} → {{ activeDevice._position.indoor.floor_label }}</span>
              <small class="muted">({{ activeDevice._position.indoor.x.toFixed(1) }}, {{ activeDevice._position.indoor.y.toFixed(1) }}) m</small>
              <small v-if="activeDevice._position.indoor.nearest_beacon_name" class="muted">
                近 {{ activeDevice._position.indoor.nearest_beacon_name }} ({{ activeDevice._position.indoor.distance_to_beacon_m?.toFixed(1) }}m)
              </small>
            </template>
            <template v-else>
              <small class="muted">未定位</small>
            </template>
          </div>
        </div>

        <!-- 电量 -->
        <div v-if="activeDevice.battery_percent != null" class="row">
          <div class="row__label">电量</div>
          <div class="row__value">
            <div class="bar">
              <div class="bar__fill" :style="{ width: activeDevice.battery_percent + '%' }"
                   :class="batteryColor(activeDevice.battery_percent)"></div>
            </div>
            <small>{{ activeDevice.battery_percent }}%</small>
          </div>
        </div>

        <!-- 信号 -->
        <div v-if="activeDevice.signal_strength != null" class="row">
          <div class="row__label">信号</div>
          <div class="row__value">
            <div class="bar">
              <div class="bar__fill is-info" :style="{ width: (activeDevice.signal_strength * 100) + '%' }"></div>
            </div>
            <small>{{ Math.round(activeDevice.signal_strength * 100) }}</small>
          </div>
        </div>

        <!-- 所属系统 / 网关 -->
        <div class="row">
          <div class="row__label">所属</div>
          <div class="row__value">
            <small class="muted">{{ activeDevice.system_name || '-' }} / 网关 {{ activeDevice.gateway_id || '-' }}</small>
          </div>
        </div>

        <!-- 操作区 -->
        <div class="drawer__actions">
          <button v-if="!isTracked" class="action-btn primary" @click="$emit('track', activeDevice.device_id)">开始跟踪</button>
          <button v-else class="action-btn" @click="$emit('untrack', activeDevice.device_id)">停止跟踪</button>

          <button class="action-btn" @click="$emit('jump-history', activeDevice.device_id)">查看历史轨迹</button>

          <button
            v-if="mode === 'outdoor' && activeDevice._position?.mode === 'indoor'"
            class="action-btn"
            @click="$emit('jump-floor', activeDevice.device_id)"
          >跳到该楼层</button>

          <button class="action-btn ghost" @click="$emit('open-device', activeDevice.device_id)">设备详情</button>
        </div>
      </div>
    </aside>
  </transition>
</template>

<script setup>
import { computed } from 'vue'
import { useTrackingStore } from '../../../stores/tracking'
import { getDeviceIconSvg } from '../../../utils/deviceIcons'

const props = defineProps({
  open: { type: Boolean, default: false },
  devices: { type: Array, default: () => [] },
  activeId: { type: Number, default: null },
  mode: { type: String, default: 'outdoor' },
})

defineEmits(['update:open', 'update:activeId', 'track', 'untrack', 'jump-history', 'jump-floor', 'open-device', 'switch-primary'])

const tracking = useTrackingStore()
const STATUS_LABEL = { online: '在线', alarm: '告警', offline: '离线' }

const activeDevice = computed(() => props.devices.find(d => d.device_id === props.activeId))
const isTracked = computed(() => activeDevice.value && tracking.isTracked(activeDevice.value.device_id))

function statusLabel(s) { return STATUS_LABEL[s] || s }
function getIcon(d) { return getDeviceIconSvg(d.product_type_id, 16) }
function fmtLngLat(o) { return o ? `${o.lng.toFixed(5)}, ${o.lat.toFixed(5)}` : '-' }

function relativeTime(iso) {
  if (!iso) return '-'
  const ms = Date.now() - new Date(iso).getTime()
  if (ms < 60_000) return '刚刚'
  if (ms < 3_600_000) return `${Math.floor(ms / 60_000)} 分钟前`
  return `${Math.floor(ms / 3_600_000)} 小时前`
}

function batteryColor(p) {
  if (p < 20) return 'is-danger'
  if (p < 50) return 'is-warning'
  return 'is-ok'
}

function copy(text) {
  if (!text) return
  navigator.clipboard?.writeText(text)
}
</script>

<style scoped>
.device-detail-drawer {
  position: absolute;
  top: 0;
  right: 0;
  bottom: 0;
  width: 360px;
  background: #fff;
  border-left: 1px solid #e5e7eb;
  box-shadow: -4px 0 12px rgba(0,0,0,0.06);
  display: flex;
  flex-direction: column;
  z-index: 50;
}

.drawer__head {
  display: flex;
  align-items: center;
  border-bottom: 1px solid #e5e7eb;
  padding: 8px;
  gap: 4px;
}
.drawer__tabs {
  flex: 1;
  display: flex;
  gap: 4px;
  overflow-x: auto;
}
.drawer__tab {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 1px solid #e5e7eb;
  background: #f9fafb;
  border-radius: 4px;
  font-size: 12px;
  cursor: pointer;
  white-space: nowrap;
}
.drawer__tab.active { background: #2563eb; color: #fff; border-color: #2563eb; }
.drawer__tab-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
.drawer__tab-dot.is-online { background: #10b981; }
.drawer__tab-dot.is-alarm { background: #ef4444; }
.drawer__tab-dot.is-offline { background: #9ca3af; }
.drawer__close {
  width: 28px;
  height: 28px;
  border: 0;
  background: transparent;
  font-size: 20px;
  cursor: pointer;
  color: #9ca3af;
}

.drawer__body {
  flex: 1;
  overflow-y: auto;
  padding: 12px 16px;
}
.row { display: flex; padding: 8px 0; border-bottom: 1px solid #f3f4f6; }
.row__label { width: 64px; flex-shrink: 0; color: #6b7280; font-size: 12px; padding-top: 2px; }
.row__value { flex: 1; display: flex; flex-direction: column; gap: 2px; font-size: 13px; }
.row__icon { display: inline-flex; width: 16px; height: 16px; vertical-align: middle; margin-right: 4px; }

.copy { color: #9ca3af; cursor: pointer; font-size: 11px; }
.copy:hover { color: #2563eb; }

.status-badge {
  display: inline-block;
  padding: 2px 10px;
  border-radius: 12px;
  font-size: 12px;
  color: #fff;
  background: #10b981;
  align-self: flex-start;
}
.status-badge.is-alarm { background: #ef4444; }
.status-badge.is-offline { background: #9ca3af; }
.muted { color: #9ca3af; font-size: 11px; }

.bar {
  width: 100%;
  height: 6px;
  background: #f3f4f6;
  border-radius: 3px;
  overflow: hidden;
}
.bar__fill {
  height: 100%;
  background: #10b981;
  transition: width 0.2s;
}
.bar__fill.is-warning { background: #f59e0b; }
.bar__fill.is-danger { background: #ef4444; }
.bar__fill.is-info { background: #3b82f6; }

.drawer__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  padding: 16px 0 8px;
  border-top: 1px solid #f3f4f6;
  margin-top: 8px;
}
.action-btn {
  flex: 1;
  min-width: 110px;
  padding: 8px 12px;
  border: 1px solid #d1d5db;
  background: #fff;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
}
.action-btn.primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.action-btn.ghost { background: transparent; color: #6b7280; }
.action-btn:hover { filter: brightness(0.95); }

.drawer-slide-enter-active, .drawer-slide-leave-active {
  transition: transform 0.2s, opacity 0.2s;
}
.drawer-slide-enter-from, .drawer-slide-leave-to {
  transform: translateX(20px);
  opacity: 0;
}
</style>
```

- [ ] **Step 7.3: scp 两个文件**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/DeviceMarkerTooltip.vue" root@192.168.2.69:/tmp/DeviceMarkerTooltip.vue
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/DeviceDetailDrawer.vue" root@192.168.2.69:/tmp/DeviceDetailDrawer.vue
ssh root@192.168.2.69 'docker cp /tmp/DeviceMarkerTooltip.vue netflex-app:/app/frontend/src/views/location-map/components/DeviceMarkerTooltip.vue && docker cp /tmp/DeviceDetailDrawer.vue netflex-app:/app/frontend/src/views/location-map/components/DeviceDetailDrawer.vue'
```

- [ ] **Step 7.4: 静态验证**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "jump-history\|jump-floor\|switch-primary\|tracking\.isTracked" /app/frontend/src/views/location-map/components/DeviceDetailDrawer.vue'
```

Expected: 全部 emit 都在, tracking store 接入.

---

## Task 8: OutdoorStatsPanel.vue — 右上室外浮卡

**Files:**
- Create: `frontend/src/views/location-map/components/OutdoorStatsPanel.vue`

spec §3.6.

- [ ] **Step 8.1: 新建 OutdoorStatsPanel.vue**

文件: `frontend/src/views/location-map/components/OutdoorStatsPanel.vue`

```vue
<!--
  OutdoorStatsPanel.vue — 实时定位右上室外浮卡.
  spec §3.6: 概览 (在线/离线/告警) + 区域分布 + 1h sparkline (可选).

  Props:
    stats: {
      overview: { online, offline, alarm },
      areas: Array<{ area_id, area_name, device_count, alarm_count, online_rate, alarm_severity }>,
      timeseries_1h: Array<{ ts, online, alarm }>
    }
    collapsed: boolean (受控)

  Emits:
    update:collapsed
    fly-to-area (area_id)
-->
<template>
  <div class="outdoor-stats-panel" :class="{ collapsed }">
    <header class="head" @click="$emit('update:collapsed', !collapsed)">
      <span class="head__title">室外概览</span>
      <span class="head__chevron">{{ collapsed ? '▼' : '▲' }}</span>
    </header>

    <div v-if="!collapsed" class="body">
      <div class="overview">
        <div class="overview__item is-online">
          <div class="overview__num">{{ stats?.overview?.online ?? '-' }}</div>
          <div class="overview__label">在线</div>
        </div>
        <div class="overview__item is-offline">
          <div class="overview__num">{{ stats?.overview?.offline ?? '-' }}</div>
          <div class="overview__label">离线</div>
        </div>
        <div class="overview__item is-alarm">
          <div class="overview__num">{{ stats?.overview?.alarm ?? '-' }}</div>
          <div class="overview__label">告警</div>
        </div>
      </div>

      <details v-if="stats?.areas?.length" open class="areas">
        <summary>区域分布 ({{ stats.areas.length }})</summary>
        <ul class="areas__list">
          <li
            v-for="a in stats.areas"
            :key="a.area_id"
            class="areas__item"
            @click="$emit('fly-to-area', a.area_id)"
          >
            <span class="areas__name">{{ a.area_name }}</span>
            <span class="areas__count">{{ a.device_count }}</span>
            <span v-if="a.alarm_count" class="areas__alarm">{{ a.alarm_count }} 告警</span>
            <span class="areas__rate">{{ Math.round((a.online_rate ?? 0) * 100) }}%</span>
          </li>
        </ul>
      </details>

      <div v-if="stats?.timeseries_1h?.length" class="sparkline">
        <svg viewBox="0 0 100 30" preserveAspectRatio="none">
          <polyline :points="onlinePts" fill="none" stroke="#10b981" stroke-width="1.2" />
          <polyline :points="alarmPts" fill="none" stroke="#ef4444" stroke-width="1.2" />
        </svg>
        <small class="sparkline__caption">最近 1h</small>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  stats: { type: Object, default: null },
  collapsed: { type: Boolean, default: false },
})

defineEmits(['update:collapsed', 'fly-to-area'])

function buildPolyPoints(series, key) {
  if (!series || !series.length) return ''
  const max = Math.max(...series.map(p => Number(p[key]) || 0), 1)
  return series.map((p, i) => {
    const x = (i / (series.length - 1 || 1)) * 100
    const y = 30 - ((Number(p[key]) || 0) / max) * 28
    return `${x.toFixed(1)},${y.toFixed(1)}`
  }).join(' ')
}

const onlinePts = computed(() => buildPolyPoints(props.stats?.timeseries_1h, 'online'))
const alarmPts = computed(() => buildPolyPoints(props.stats?.timeseries_1h, 'alarm'))
</script>

<style scoped>
.outdoor-stats-panel {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 260px;
  background: rgba(255,255,255,0.95);
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.08);
  font-size: 12px;
  z-index: 30;
  overflow: hidden;
}
.outdoor-stats-panel.collapsed { width: 140px; }

.head {
  display: flex;
  justify-content: space-between;
  padding: 8px 12px;
  cursor: pointer;
  border-bottom: 1px solid #f3f4f6;
  user-select: none;
}
.head__title { font-weight: 600; }

.body { padding: 12px; }

.overview {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-bottom: 12px;
}
.overview__item {
  text-align: center;
  padding: 6px 4px;
  border-radius: 6px;
}
.overview__item.is-online { background: rgba(16,185,129,0.08); color: #047857; }
.overview__item.is-offline { background: rgba(107,114,128,0.08); color: #4b5563; }
.overview__item.is-alarm { background: rgba(239,68,68,0.08); color: #b91c1c; }
.overview__num { font-size: 20px; font-weight: 700; }
.overview__label { font-size: 11px; opacity: 0.7; }

.areas summary { cursor: pointer; padding: 4px 0; color: #6b7280; }
.areas__list { list-style: none; margin: 4px 0 0; padding: 0; max-height: 180px; overflow-y: auto; }
.areas__item {
  display: grid;
  grid-template-columns: 1fr auto auto auto;
  gap: 6px;
  padding: 4px 6px;
  align-items: center;
  cursor: pointer;
  border-radius: 4px;
  font-size: 11px;
}
.areas__item:hover { background: #f9fafb; }
.areas__name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.areas__count { color: #6b7280; }
.areas__alarm { color: #ef4444; }
.areas__rate { color: #10b981; }

.sparkline { margin-top: 12px; height: 36px; }
.sparkline svg { width: 100%; height: 30px; }
.sparkline__caption { display: block; text-align: right; color: #9ca3af; margin-top: 2px; }
</style>
```

- [ ] **Step 8.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/OutdoorStatsPanel.vue" root@192.168.2.69:/tmp/OutdoorStatsPanel.vue
ssh root@192.168.2.69 'docker cp /tmp/OutdoorStatsPanel.vue netflex-app:/app/frontend/src/views/location-map/components/OutdoorStatsPanel.vue'
```

- [ ] **Step 8.3: 静态验证**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "overview\|areas__item\|sparkline\|fly-to-area" /app/frontend/src/views/location-map/components/OutdoorStatsPanel.vue | head -10'
```

Expected: 概览/区域/sparkline 三部分 + emit `fly-to-area` 命中.

---

## Task 9: FloorElevation.vue — 右下楼层立面图

**Files:**
- Create: `frontend/src/views/location-map/components/FloorElevation.vue`

spec §3.8.

- [ ] **Step 9.1: 新建 FloorElevation.vue**

文件: `frontend/src/views/location-map/components/FloorElevation.vue`

```vue
<!--
  FloorElevation.vue — 实时定位右下楼层立面图.
  spec §3.8: vertical stack 小立面图, 每层一色块, 含人数 badge / 告警边 / 当前层高亮 / 选中目标层闪烁 + 跨层"目标在 F3 [点击跳转]" 提示.

  Props:
    floors: Array<{id, label, person_count, alarm_count}>   — 由当前 indoor 区域的所有楼层
    currentFloorId: number | null         — 当前展示的楼层
    targetFloorIds: Array<number>         — 选中跟踪目标所在层 (≥0 个)
    show: boolean                          — 仅 indoor 模式显示

  Emits:
    switch-floor (floorId)
-->
<template>
  <div v-if="show && floors.length" class="floor-elevation" :class="{ 'has-drawer-open': drawerOpen }">
    <div
      v-for="f in sortedFloors"
      :key="f.id"
      class="floor"
      :class="{
        current: f.id === currentFloorId,
        target: targetFloorIds.includes(f.id),
        alarm: f.alarm_count > 0,
      }"
      :title="`${f.label} · ${f.person_count || 0} 人${f.alarm_count ? ` · ${f.alarm_count} 告警` : ''}`"
      @click="$emit('switch-floor', f.id)"
    >
      <span class="floor__label">{{ f.label }}</span>
      <span v-if="f.person_count" class="floor__badge">{{ f.person_count }}</span>
    </div>

    <div
      v-if="crossFloorTarget"
      class="cross-hint"
      @click="$emit('switch-floor', crossFloorTarget)"
    >已选目标在 {{ floorLabel(crossFloorTarget) }} [点击跳转]</div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  floors: { type: Array, default: () => [] },
  currentFloorId: { type: Number, default: null },
  targetFloorIds: { type: Array, default: () => [] },
  show: { type: Boolean, default: false },
  drawerOpen: { type: Boolean, default: false },
})

defineEmits(['switch-floor'])

// 倒序: F-N (地下) 在最下, FN (高楼层) 在最上
const sortedFloors = computed(() => {
  return [...props.floors].sort((a, b) => parseFloorOrder(b.label) - parseFloorOrder(a.label))
})

function parseFloorOrder(label) {
  if (!label) return 0
  // F1, F2 → 1, 2; B1, -1 → -1
  const m1 = String(label).match(/F(-?\d+)/i)
  if (m1) return Number(m1[1])
  const m2 = String(label).match(/B(\d+)/i)
  if (m2) return -Number(m2[1])
  const m3 = String(label).match(/^(-?\d+)$/)
  if (m3) return Number(m3[1])
  return 0
}

function floorLabel(id) {
  return props.floors.find(f => f.id === id)?.label || ''
}

const crossFloorTarget = computed(() => {
  if (!props.targetFloorIds.length) return null
  // 任何一个目标 floor 不是当前 floor → 提示跳转到第一个不同的
  const off = props.targetFloorIds.find(id => id !== props.currentFloorId)
  return off ?? null
})
</script>

<style scoped>
.floor-elevation {
  position: absolute;
  bottom: 16px;
  right: 16px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  z-index: 25;
  user-select: none;
}
.floor-elevation.has-drawer-open {
  right: auto;
  left: 16px;  /* spec §3.8: 抽屉开了挪到左下 */
  bottom: 16px;
}

.floor {
  width: 56px;
  height: 28px;
  background: rgba(255,255,255,0.85);
  border: 1px solid #d1d5db;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  cursor: pointer;
  position: relative;
}
.floor.current {
  background: #2563eb;
  color: #fff;
  border-color: #2563eb;
}
.floor.target:not(.current) {
  background: #93c5fd;
  color: #1e3a8a;
  animation: floor-target-pulse 1s infinite;
}
.floor.alarm {
  border-color: #ef4444;
  box-shadow: 0 0 0 2px rgba(239,68,68,0.2);
}
.floor__badge {
  position: absolute;
  right: -6px;
  bottom: -6px;
  background: #f59e0b;
  color: #fff;
  font-size: 10px;
  padding: 0 4px;
  border-radius: 8px;
  min-width: 16px;
  text-align: center;
}

.cross-hint {
  position: absolute;
  right: 64px;
  bottom: 0;
  background: rgba(37,99,235,0.95);
  color: #fff;
  padding: 6px 12px;
  border-radius: 6px;
  font-size: 12px;
  white-space: nowrap;
  cursor: pointer;
}

@keyframes floor-target-pulse {
  0%, 100% { opacity: 1; }
  50%      { opacity: 0.4; }
}
</style>
```

- [ ] **Step 9.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/FloorElevation.vue" root@192.168.2.69:/tmp/FloorElevation.vue
ssh root@192.168.2.69 'docker cp /tmp/FloorElevation.vue netflex-app:/app/frontend/src/views/location-map/components/FloorElevation.vue'
```

- [ ] **Step 9.3: 静态验证**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "floor-elevation\|cross-hint\|switch-floor\|sortedFloors" /app/frontend/src/views/location-map/components/FloorElevation.vue'
```

Expected: 4 个命中.

---

## Task 10: markerCluster.js — AMap.MarkerCluster 接入

**Files:**
- Create: `frontend/src/views/location-map/realtime/markerCluster.js`

spec §3.7: zoom < 14 聚合, zoom ≥ 14 散开, cluster 数字徽章, 色环按最严重状态.

- [ ] **Step 10.1: 新建 markerCluster.js**

文件: `frontend/src/views/location-map/realtime/markerCluster.js`

```js
/**
 * markerCluster.js — AMap.MarkerCluster 接入.
 * spec §3.7: zoom 自动 cluster. 阈值 14.
 *
 * 重要: AMap.MarkerCluster 是个 plugin, 需 AMap.plugin(['AMap.MarkerCluster'], cb) 加载.
 * caller 必须保证 plugin 已加载 (LocationMapBase 在 onMounted 内可 plugin 一次, 或本模块内部 plugin).
 */

const CLUSTER_ZOOM_THRESHOLD = 14

/**
 * @param {AMap.Map} map
 * @param {Array<AMap.Marker>} markers     — outdoor markers
 * @returns { setMarkers, destroy }
 */
export function createCluster(map) {
  let cluster = null
  let markers = []

  function _ensurePlugin(cb) {
    if (window.AMap.MarkerCluster) return cb()
    window.AMap.plugin(['AMap.MarkerCluster'], cb)
  }

  function setMarkers(nextMarkers) {
    markers = nextMarkers || []
    _ensurePlugin(() => {
      if (cluster) {
        cluster.setMarkers(markers)
      } else {
        cluster = new window.AMap.MarkerCluster(map, markers, {
          gridSize: 60,
          maxZoom: CLUSTER_ZOOM_THRESHOLD - 1,
          renderClusterMarker: _renderCluster,
        })
      }
    })
  }

  function _renderCluster(context) {
    const count = context.count
    const clusterData = context.clusterData || []
    // 找最严重的 status
    let worst = 'online'
    for (const m of clusterData) {
      const s = m?._extData?.status
      if (s === 'alarm') { worst = 'alarm'; break }
      if (s === 'offline' && worst !== 'alarm') worst = 'offline'
    }
    const colorMap = { alarm: '#ef4444', offline: '#9ca3af', online: '#10b981' }
    const div = document.createElement('div')
    div.className = 'rt-cluster'
    div.style.cssText = `
      width: 36px; height: 36px; border-radius: 50%;
      background: rgba(255,255,255,0.95);
      border: 3px solid ${colorMap[worst]};
      display: flex; align-items: center; justify-content: center;
      font-weight: 700; color: #111; font-size: 13px;
      box-shadow: 0 2px 6px rgba(0,0,0,0.2);
    `
    div.textContent = String(count)
    context.marker.setContent(div)
    context.marker.setOffset(new window.AMap.Pixel(-18, -18))
  }

  function destroy() {
    if (cluster) {
      cluster.setMap?.(null)
      cluster = null
    }
    markers = []
  }

  return { setMarkers, destroy, CLUSTER_ZOOM_THRESHOLD }
}
```

- [ ] **Step 10.2: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/markerCluster.js" root@192.168.2.69:/tmp/markerCluster.js
ssh root@192.168.2.69 'docker cp /tmp/markerCluster.js netflex-app:/app/frontend/src/views/location-map/realtime/markerCluster.js'
```

- [ ] **Step 10.3: 静态验证**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "AMap.MarkerCluster\|CLUSTER_ZOOM_THRESHOLD\|renderClusterMarker" /app/frontend/src/views/location-map/realtime/markerCluster.js'
```

Expected: AMap.MarkerCluster + 阈值常量 + 自定义渲染函数 都命中.

---

## Task 11: RealtimePositioning.vue — 主整合 + Mock SSE + 智能跟随

**Files:**
- Modify (重写): `frontend/src/views/location-map/RealtimePositioning.vue`

这是 Sprint 1 最大的 Task — Sprint 0 的占位 shell 完全重写为功能整合页. 把前 10 个 task 的子组件 / store / JS 模块串起来.

- [ ] **Step 11.1: 准备依赖列表 (前置 Task 都已落地确认)**

```bash
ssh root@192.168.2.69 'docker exec netflex-app ls -la /app/frontend/src/views/location-map/components/ /app/frontend/src/views/location-map/realtime/ /app/frontend/src/stores/tracking.js'
```

Expected: 列表里齐 8 个 components/* + 4 个 realtime/* + 1 个 stores/tracking.js. 缺一就回到对应 task 补.

- [ ] **Step 11.2: 整页重写 RealtimePositioning.vue (Sprint 0 banner 完全删除)**

文件: `frontend/src/views/location-map/RealtimePositioning.vue` (整文件覆盖)

```vue
<!--
  RealtimePositioning.vue — 定位地图二级菜单 A: 实时定位.
  Sprint 1 (2026-05-26): 完整功能落地, 替换 Sprint 0 的占位 shell.

  整合:
    - LocationMapBase                        (Sprint 0)
    - ModeSwitcher / DeviceListPanel / DeviceDetailDrawer / DeviceMarkerTooltip
    - OutdoorStatsPanel / FloorElevation     (Sprint 1 子组件)
    - markerRenderer / markerCluster / trailRenderer / smartFollow  (Sprint 1 模块)
    - useTrackingStore                       (Sprint 1 store)
    - positionsService Mock SSE              (Sprint 0 service)
-->
<template>
  <div class="realtime-positioning">
    <ModeSwitcher
      v-model="mode"
      v-model:selected-area-id="selectedAreaId"
      :areas="areas"
      :live="liveOn"
      :tracked-count="tracking.tracked.length"
      @fit-all="fitAllTracked"
    />

    <div class="realtime__body">
      <DeviceListPanel
        :devices="enrichedDevices"
        :mode="mode"
        :product-types="productTypes"
        :systems="systems"
        :areas="areas"
        v-model:collapsed="listCollapsed"
        @hover-device="onHoverDevice"
        @click-device="onClickDevice"
      />

      <div class="realtime__map-wrap">
        <LocationMapBase
          ref="baseRef"
          :project-id="projectId"
          :read-only="false"
          @area:dblclick="onAreaDblclick"
          @indoor:enter="onIndoorEnter"
          @indoor:exit="onIndoorExit"
          @floor:resize="refreshIndoorMarkers"
          @map:ready="onMapReady"
        />

        <OutdoorStatsPanel
          v-if="mode === 'outdoor'"
          :stats="projectStats"
          v-model:collapsed="statsCollapsed"
          @fly-to-area="flyToArea"
        />

        <FloorElevation
          :show="mode === 'indoor'"
          :floors="currentBuildingFloors"
          :current-floor-id="currentFloorId"
          :target-floor-ids="targetFloorIds"
          :drawer-open="drawerOpen"
          @switch-floor="onSwitchFloor"
        />

        <DeviceMarkerTooltip
          :device="hoverDevice"
          :position="hoverPosition"
          :status="hoverDevice?._status || 'online'"
        />
      </div>

      <DeviceDetailDrawer
        v-model:open="drawerOpen"
        :devices="trackedDevices"
        v-model:active-id="drawerActiveId"
        :mode="mode"
        @track="onTrack"
        @untrack="onUntrack"
        @jump-history="onJumpHistory"
        @jump-floor="onJumpFloor"
        @open-device="onOpenDeviceCenter"
      />
    </div>

    <transition name="toast-fade">
      <div v-if="toastMessage" class="rt-toast">{{ toastMessage }}</div>
    </transition>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useProjectStore } from '../../stores/project'
import { useTrackingStore } from '../../stores/tracking'
import { positionsService } from '../../services/positions'
import { api } from '../../api'

import LocationMapBase from './components/LocationMapBase.vue'
import ModeSwitcher from './components/ModeSwitcher.vue'
import DeviceListPanel from './components/DeviceListPanel.vue'
import DeviceDetailDrawer from './components/DeviceDetailDrawer.vue'
import DeviceMarkerTooltip from './components/DeviceMarkerTooltip.vue'
import OutdoorStatsPanel from './components/OutdoorStatsPanel.vue'
import FloorElevation from './components/FloorElevation.vue'

import { createMarkerEl, updateMarkerEl, deriveStatus } from './realtime/markerRenderer'
import { createCluster } from './realtime/markerCluster'
import { createTrailManager } from './realtime/trailRenderer'
import { makeSmartFollow } from './realtime/smartFollow'

// ===== 路由 / store =====
const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()
const tracking = useTrackingStore()

const projectId = computed(() =>
  Number(route.query.project_id) || projectStore.currentProjectId || null
)

// ===== 顶部 UI 状态 =====
const mode = ref('outdoor')
const selectedAreaId = ref(null)
const listCollapsed = ref(false)
const statsCollapsed = ref(false)
const liveOn = ref(true)

// ===== 业务数据 =====
const baseRef = ref(null)
const map = ref(null)
const devices = ref([])              // 静态 device 元数据 + 最新 position 合并
const positions = ref({})            // { [device_id]: DevicePosition }
const projectStats = ref(null)
const areas = ref([])
const productTypes = ref([])
const systems = ref([])

// ===== Marker / Cluster / Trail 实例 =====
const outdoorMarkers = new globalThis.Map()    // device_id → AMap.Marker
const indoorMarkers = new globalThis.Map()     // device_id → HTMLElement
let cluster = null
let trail = null
let smart = null
let sseHandle = null

// ===== 详情抽屉 / hover =====
const drawerOpen = ref(false)
const drawerActiveId = ref(null)
const hoverDevice = ref(null)
const hoverPosition = ref(null)

// ===== Toast =====
const toastMessage = ref('')
let toastTimer = null
function toast(msg, ms = 2500) {
  toastMessage.value = msg
  if (toastTimer) clearTimeout(toastTimer)
  toastTimer = setTimeout(() => { toastMessage.value = '' }, ms)
}

// ===== Derived (含 _status / _position / _floorLabel) =====
const enrichedDevices = computed(() => devices.value.map(d => {
  const pos = positions.value[d.device_id] || null
  return {
    ...d,
    _position: pos,
    _status: deriveStatus(d),
    _floorLabel: pos?.indoor?.floor_label || null,
  }
}))

const trackedDevices = computed(() =>
  tracking.tracked
    .map(id => enrichedDevices.value.find(d => d.device_id === id))
    .filter(Boolean)
)

// 当前 indoor 区域的楼层列表 (从 areas + 进入的 building 派生)
const currentBuilding = ref(null)
const currentFloorId = ref(null)
const currentBuildingFloors = computed(() => {
  if (!currentBuilding.value) return []
  return (currentBuilding.value.floors || []).map(f => ({
    id: f.id,
    label: f.label || f.name,
    person_count: countDevicesOnFloor(f.id),
    alarm_count: countAlarmsOnFloor(f.id),
  }))
})
const targetFloorIds = computed(() => {
  const ids = new Set()
  for (const d of trackedDevices.value) {
    const fId = d._position?.indoor?.floor_id
    if (fId) ids.add(fId)
  }
  return [...ids]
})

function countDevicesOnFloor(floorId) {
  let n = 0
  for (const d of enrichedDevices.value) {
    if (d._position?.indoor?.floor_id === floorId) n++
  }
  return n
}
function countAlarmsOnFloor(floorId) {
  let n = 0
  for (const d of enrichedDevices.value) {
    if (d._position?.indoor?.floor_id === floorId && d._status === 'alarm') n++
  }
  return n
}

// ===== 初始加载 =====
async function loadInitial() {
  if (!projectId.value) return
  // 设备元数据 (业务应用层规则: 默认隐藏 suppressed/affects_health=false 设备)
  try {
    const r = await api.get(`/api/devices?project_id=${projectId.value}&for_realtime=1`)
    devices.value = (r.items || r || []).filter(d => !d.suppressed)
  } catch (e) {
    console.error('[RealtimePositioning] load devices failed', e)
  }
  // 区域 / 类型 / 系统 元数据
  try {
    const [a, pt, sys] = await Promise.all([
      api.get(`/api/areas?project_id=${projectId.value}`),
      api.get(`/api/product-types`),
      api.get(`/api/systems?project_id=${projectId.value}`),
    ])
    areas.value = a.items || a || []
    productTypes.value = pt.items || pt || []
    systems.value = sys.items || sys || []
  } catch (e) {
    console.error('[RealtimePositioning] load meta failed', e)
  }
  // 项目级位置 snapshot
  try {
    const snap = await positionsService.getSnapshot(projectId.value)
    for (const it of snap.items || []) positions.value[it.device_id] = it
  } catch (e) {
    console.error('[RealtimePositioning] snapshot failed', e)
  }
  // 室外统计
  try {
    projectStats.value = await positionsService.getProjectStats(projectId.value)
  } catch (e) {
    console.error('[RealtimePositioning] stats failed', e)
  }
}

// ===== map ready =====
async function onMapReady(mapInst) {
  map.value = mapInst
  cluster = createCluster(mapInst)
  trail = createTrailManager({ map: mapInst })
  smart = makeSmartFollow({ baseRef, trackingStore: tracking, toast })
  refreshOutdoorMarkers()
  startStream()
}

// ===== SSE 接入 =====
function startStream() {
  if (!projectId.value) return
  sseHandle = positionsService.streamPositions(projectId.value, {
    onUpdate: ({ items }) => {
      for (const it of items) {
        positions.value[it.device_id] = it
        if (tracking.isTracked(it.device_id) && it.mode === 'outdoor' && it.outdoor) {
          trail?.appendPoint(it.device_id, {
            ts: Date.now(),
            mode: 'outdoor',
            lng: it.outdoor.lng,
            lat: it.outdoor.lat,
          })
        }
      }
      refreshOutdoorMarkers()
      refreshIndoorMarkers()
      followPrimary()
      liveOn.value = true
    },
    onLost: ({ device_id, last_known }) => {
      positions.value[device_id] = { ...(last_known || {}), is_stale: true }
      refreshOutdoorMarkers()
      refreshIndoorMarkers()
    },
    onError: () => { liveOn.value = false },
  })
}

// ===== Outdoor markers 刷新 =====
function refreshOutdoorMarkers() {
  if (!map.value || mode.value !== 'outdoor') {
    // 模式切到 indoor 时 clear outdoor markers
    for (const [, mk] of outdoorMarkers) map.value?.remove(mk)
    outdoorMarkers.clear()
    cluster?.setMarkers([])
    return
  }
  const wantedIds = new Set()
  const toCluster = []

  for (const d of enrichedDevices.value) {
    const pos = d._position
    if (!pos || pos.mode !== 'outdoor' || !pos.outdoor) continue
    wantedIds.add(d.device_id)

    const status = d._status
    const selected = tracking.isTracked(d.device_id)
    const isPrimary = tracking.isPrimary(d.device_id)
    const stale = !!pos.is_stale

    let mk = outdoorMarkers.get(d.device_id)
    if (!mk) {
      const el = createMarkerEl({ device: d, status, selected, isPrimary, stale })
      el.addEventListener('click', () => selectDevice(d.device_id, { addToTrack: true }))
      el.addEventListener('mouseenter', (ev) => {
        hoverDevice.value = d
        hoverPosition.value = { x: ev.clientX, y: ev.clientY }
      })
      el.addEventListener('mouseleave', () => { hoverDevice.value = null })
      mk = new window.AMap.Marker({
        position: [pos.outdoor.lng, pos.outdoor.lat],
        content: el,
        offset: new window.AMap.Pixel(-14, -28),
        extData: { device_id: d.device_id, status, el },
        zIndex: selected ? 200 : 100,
      })
      outdoorMarkers.set(d.device_id, mk)
    } else {
      mk.setPosition([pos.outdoor.lng, pos.outdoor.lat])
      const ext = mk.getExtData()
      updateMarkerEl(ext.el, { status, selected, isPrimary, stale })
      mk.setExtData({ ...ext, status })
      mk.setzIndex?.(selected ? 200 : 100)
    }
    toCluster.push(mk)
  }
  // 移除多余
  for (const [id, mk] of outdoorMarkers) {
    if (!wantedIds.has(id)) {
      map.value.remove(mk)
      outdoorMarkers.delete(id)
    }
  }
  cluster?.setMarkers(toCluster)
}

// ===== Indoor markers 刷新 (DOM 浮层 + worldToPixel) =====
function refreshIndoorMarkers() {
  const layer = baseRef.value?.getMarkerLayer?.()
  if (!layer || mode.value !== 'indoor' || !currentFloorId.value) {
    // clear
    for (const [, el] of indoorMarkers) el.remove()
    indoorMarkers.clear()
    return
  }
  const wantedIds = new Set()
  for (const d of enrichedDevices.value) {
    const pos = d._position
    if (!pos || pos.mode !== 'indoor' || !pos.indoor) continue
    if (pos.indoor.floor_id !== currentFloorId.value) continue
    wantedIds.add(d.device_id)

    const status = d._status
    const selected = tracking.isTracked(d.device_id)
    const isPrimary = tracking.isPrimary(d.device_id)
    const stale = !!pos.is_stale

    let el = indoorMarkers.get(d.device_id)
    if (!el) {
      el = createMarkerEl({ device: d, status, selected, isPrimary, stale })
      el.style.position = 'absolute'
      el.style.transform = 'translate(-50%, -100%)'
      el.style.pointerEvents = 'auto'
      el.addEventListener('click', () => selectDevice(d.device_id, { addToTrack: true }))
      el.addEventListener('mouseenter', (ev) => {
        hoverDevice.value = d
        hoverPosition.value = { x: ev.clientX, y: ev.clientY }
      })
      el.addEventListener('mouseleave', () => { hoverDevice.value = null })
      layer.appendChild(el)
      indoorMarkers.set(d.device_id, el)
    } else {
      updateMarkerEl(el, { status, selected, isPrimary, stale })
    }
    const { px, py } = baseRef.value.floorWorldToPixel(pos.indoor.x, pos.indoor.y)
    el.style.left = `${px}px`
    el.style.top = `${py}px`
  }
  for (const [id, el] of indoorMarkers) {
    if (!wantedIds.has(id)) {
      el.remove()
      indoorMarkers.delete(id)
    }
  }
}

// ===== 选中 / 跟踪 / 抽屉 联动 =====
function selectDevice(deviceId, { addToTrack = false } = {}) {
  if (addToTrack) {
    const ok = tracking.track(deviceId)
    if (!ok) toast(`已达 ${tracking.MAX_TRACKED} 个上限, 请先取消其他`)
  }
  drawerOpen.value = true
  drawerActiveId.value = deviceId
}
function onClickDevice(deviceId) { selectDevice(deviceId, { addToTrack: false }) }
function onHoverDevice(deviceId) {
  if (!deviceId) { hoverDevice.value = null; return }
  const d = enrichedDevices.value.find(x => x.device_id === deviceId)
  hoverDevice.value = d
}
function onTrack(id) { selectDevice(id, { addToTrack: true }) }
function onUntrack(id) { tracking.untrack(id); trail?.removeDevice(id) }

watch(() => tracking.lastFullError, (t) => {
  if (t) toast(`已达 ${tracking.MAX_TRACKED} 个上限, 请先取消其他`)
})

// ===== 模式切换 (智能跟随) =====
watch(mode, async (newMode, oldMode) => {
  if (newMode === oldMode) return
  const primaryId = tracking.primaryId
  const primaryPos = primaryId ? positions.value[primaryId] : null
  await smart?.switchTo(newMode, primaryPos, areas.value)
  refreshOutdoorMarkers()
  await nextTick()
  refreshIndoorMarkers()
})

// indoor 区域选择 (selector)
watch(selectedAreaId, (id) => {
  if (mode.value !== 'indoor' || !id) return
  const area = areas.value.find(a => a.id === id)
  if (area) baseRef.value?.enterIndoor(area)
})

function onAreaDblclick(area) {
  mode.value = 'indoor'
  selectedAreaId.value = area.id
}

function onIndoorEnter(building) {
  mode.value = 'indoor'
  currentBuilding.value = building
  // 默认进入首层
  const firstFloor = building.floors?.[0]
  currentFloorId.value = firstFloor?.id || null
  selectedAreaId.value = building.id
}
function onIndoorExit() {
  mode.value = 'outdoor'
  currentBuilding.value = null
  currentFloorId.value = null
}
function onSwitchFloor(floorId) {
  currentFloorId.value = floorId
  baseRef.value?.switchFloor(floorId)
}

// follow primary viewport
function followPrimary() {
  const id = tracking.primaryId
  if (!id) return
  const pos = positions.value[id]
  if (!pos) return
  if (mode.value === 'outdoor' && pos.mode === 'outdoor' && pos.outdoor) {
    map.value?.panTo([pos.outdoor.lng, pos.outdoor.lat])
  }
}

// ===== 群体视图 (fit-all) =====
function fitAllTracked() {
  if (!map.value || tracking.tracked.length < 2) return
  if (mode.value === 'outdoor') {
    const pts = tracking.tracked
      .map(id => positions.value[id])
      .filter(p => p?.mode === 'outdoor' && p.outdoor)
      .map(p => [p.outdoor.lng, p.outdoor.lat])
    if (pts.length < 2) return
    map.value.setFitView(pts.map(([lng, lat]) => new window.AMap.LngLat(lng, lat)).map(ll =>
      new window.AMap.Marker({ position: ll, content: '' })
    ), false, [60, 60, 60, 60])
  } else {
    // indoor 简化处理: 仅切到目标 primary 所在层
    const fId = trackedDevices.value[0]?._position?.indoor?.floor_id
    if (fId) onSwitchFloor(fId)
  }
}

// ===== 室外浮卡点击区域: 飞到区域中心 =====
function flyToArea(areaId) {
  const area = areas.value.find(a => a.id === areaId)
  if (!area || !map.value) return
  const center = area.center_lnglat || (Number.isFinite(area.center_lng) ? [area.center_lng, area.center_lat] : null)
  if (center) map.value.panTo(center)
}

// ===== 抽屉按钮 =====
function onJumpHistory(deviceId) {
  router.push({
    path: '/location-map/history',
    query: { device_id: deviceId, range: '24h' },
  })
}
function onJumpFloor(deviceId) {
  const pos = positions.value[deviceId]
  if (pos?.mode === 'indoor') {
    mode.value = 'indoor'
    const area = areas.value.find(a => a.id === pos.indoor.area_id)
    if (area) baseRef.value?.enterIndoor(area)
    if (pos.indoor.floor_id) onSwitchFloor(pos.indoor.floor_id)
  }
}
function onOpenDeviceCenter(deviceId) {
  router.push({ path: '/device-center', query: { device_id: deviceId, drawer: 1 } })
}

// ===== 抽屉自动开 / 关 =====
watch(() => tracking.tracked.length, (n) => {
  if (n === 0) drawerOpen.value = false
  else if (!drawerActiveId.value || !tracking.isTracked(drawerActiveId.value)) {
    drawerActiveId.value = tracking.primaryId
  }
})

// ===== 周期刷新统计 (10s 一次, SSE 不推统计) =====
let statsTimer = null
function startStatsRefresh() {
  statsTimer = setInterval(async () => {
    if (mode.value !== 'outdoor') return
    try { projectStats.value = await positionsService.getProjectStats(projectId.value) } catch {}
  }, 10000)
}

// ===== 生命周期 =====
onMounted(async () => {
  await loadInitial()
  startStatsRefresh()
})

onUnmounted(() => {
  sseHandle?.close?.()
  trail?.destroy?.()
  cluster?.destroy?.()
  if (statsTimer) clearInterval(statsTimer)
  if (toastTimer) clearTimeout(toastTimer)
  for (const [, mk] of outdoorMarkers) map.value?.remove?.(mk)
  for (const [, el] of indoorMarkers) el.remove?.()
})
</script>

<style>
/* 全局: marker DOM 样式 (因为是 createElement, 不能 scoped 命中) */
.rt-marker {
  position: relative;
  width: 28px;
  height: 28px;
  cursor: pointer;
  transition: transform 0.1s ease;
}
.rt-marker:hover { transform: scale(1.1); }
.rt-marker__icon {
  position: absolute;
  inset: 5px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  border-radius: 50%;
  box-shadow: 0 1px 4px rgba(0,0,0,0.2);
}
.rt-marker__status-ring {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  border: 2px solid #10b981;
  box-sizing: border-box;
}
.rt-marker__status-ring--online { border-color: #10b981; }
.rt-marker__status-ring--alarm {
  border-color: #ef4444;
  animation: rt-pulse 1.5s infinite;
}
.rt-marker__status-ring--offline { border-color: #9ca3af; }
.rt-marker--stale { opacity: 0.4; }
.rt-marker--offline { opacity: 0.4; }

.rt-marker__track-ring {
  position: absolute;
  inset: -4px;
  border-radius: 50%;
  border: 3px solid transparent;
  pointer-events: none;
}
.rt-marker--selected .rt-marker__track-ring { border-color: #3b82f6; }
.rt-marker--primary .rt-marker__track-ring {
  border-color: #3b82f6;
  box-shadow: inset 0 0 0 2px #fff;
}

@keyframes rt-pulse {
  0%, 100% { transform: scale(1); }
  50%      { transform: scale(1.15); opacity: 0.7; }
}
</style>

<style scoped>
.realtime-positioning {
  display: flex;
  flex-direction: column;
  width: 100%;
  height: 100%;
  overflow: hidden;
}
.realtime__body {
  flex: 1;
  display: flex;
  overflow: hidden;
  position: relative;
}
.realtime__map-wrap {
  flex: 1;
  position: relative;
  overflow: hidden;
}

.rt-toast {
  position: absolute;
  top: 64px;
  left: 50%;
  transform: translateX(-50%);
  background: rgba(17,24,39,0.92);
  color: #fff;
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 13px;
  z-index: 1200;
  box-shadow: 0 4px 12px rgba(0,0,0,0.2);
}
.toast-fade-enter-active, .toast-fade-leave-active { transition: opacity 0.2s; }
.toast-fade-enter-from, .toast-fade-leave-to { opacity: 0; }
</style>
```

- [ ] **Step 11.3: scp + docker cp**

```bash
scp "D:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue" root@192.168.2.69:/tmp/RealtimePositioning.vue
ssh root@192.168.2.69 'docker cp /tmp/RealtimePositioning.vue netflex-app:/app/frontend/src/views/location-map/RealtimePositioning.vue'
```

- [ ] **Step 11.4: 静态验证 — 所有引用都对齐**

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -nE "^import|positionsService|useTrackingStore|baseRef\.value\.(getMapInstance|floorWorldToPixel|getMarkerLayer|enterIndoor|switchFloor)" /app/frontend/src/views/location-map/RealtimePositioning.vue | head -30'
```

Expected: 13 import + 4 个 base.value.* 调用 (Sprint 0 / Task 1 暴露的方法) + useTrackingStore + positionsService 都命中.

特别确认: 没有 `import { Map }` from lucide-vue-next (避免 memory `feedback_lucide_map_shadow`):

```bash
ssh root@192.168.2.69 'docker exec netflex-app grep -n "lucide-vue-next" /app/frontend/src/views/location-map/RealtimePositioning.vue'
```

Expected: 没有匹配 (本视图不用 lucide icon, ModeSwitcher / DeviceList 用了 emoji + svg, 安全).

---

## Task 12: Build + Deploy + 用户视觉验证

**Files:** none (build artifact)

- [ ] **Step 12.1: vite build (memory feedback_frontend_build_first)**

```bash
ssh root@192.168.2.69 'cd /home/docker/netflex-mount && docker run --rm -v $(pwd)/frontend:/work -w /work node:20-slim sh -c "npm install --silent && npx vite build"'
```

(若 Makefile 有 `make build-frontend` 优先用之.)

Expected: `vite vN.x.x building for production... ✓ built in Ns` + 输出文件清单. **盯紧 build 警告**: 若有"`Map` is undefined" 之类警告大概率是 Map 类构造踩了 lucide 阴影 — 回 Step 11.4 复查.

- [ ] **Step 12.2: 拷 dist 到容器**

```bash
ssh root@192.168.2.69 'cd /home/docker/netflex-mount && docker cp frontend/dist/. netflex-app:/app/frontend/dist/'
```

- [ ] **Step 12.3: curl 验 md5 (memory feedback_deploy_verify_port — :5003 不是 :80)**

```bash
ssh root@192.168.2.69 'docker exec netflex-app md5sum /app/frontend/dist/index.html && curl -s http://localhost:5003/ -o /tmp/index.html && md5sum /tmp/index.html'
```

Expected: 两个 md5 一致.

- [ ] **Step 12.4: 用户视觉验证 (memory feedback_no_playwright_global_audit)**

**告知用户**:
- 访问 `http://100.73.245.109:5003/location-map/realtime` (Tailscale) 或 `http://192.168.2.69:5003/location-map/realtime` (办公室)
- Sprint 1 完整状态判定 (按 spec §3 各子项目逐条核对):
  - [ ] §3.1 三栏布局 (左 280 列表 / 中地图 / 右抽屉抽出时占据)
  - [ ] §3.2 顶部 [室外][室内] tab + 区域 selector + 1Hz live 指示 + ⊞全部框选
  - [ ] §3.3 切换状态: 选了 indoor 设备 → 点室外 tab → 飞到设备所属区域 center (智能跟随)
  - [ ] §3.4 跟踪 ≤5: 选第 6 个时弹 toast "已达 5 个上限"; primary 标识可手动切; 拖尾 outdoor 5s
  - [ ] §3.5 详情抽屉: 单击 marker → 选中 + 抽屉自动开 + 字段齐 (设备名/类型/状态/位置/电量/信号/系统/快捷按钮)
  - [ ] §3.5 hover marker → tooltip 显示
  - [ ] §3.6 室外右上浮卡: 在线/离线/告警 三色块 + 区域分布列表 + sparkline (若有数据)
  - [ ] §3.7 cluster: zoom < 14 时多 marker 聚成圆形数字徽章 + 严重色环; zoom ≥ 14 散开
  - [ ] §3.8 室内右下立面图: F1 在最下 + 当前层蓝高亮 + 选中目标层闪烁 + 跨层"目标在 F3 [点击跳转]" 提示
  - [ ] §3.9 左侧列表 + chip filter (类型/状态/系统/区域 4 类) + 搜索 + outdoor 默认折叠 + indoor 默认展开
  - [ ] §3.10 SSE: 1Hz Mock 推流, marker 位置每秒抖动 (Mock 内 `_jitter` 行为); 顶部 live 绿点呼吸; 关掉网络后变 "已断开"

请用户截图 5-7 张:
1. **outdoor 全景**: 左侧列表 + 右上浮卡 + 几个 outdoor markers + 顶部 tab
2. **跟踪态**: 选中 2-3 个目标, 蓝色高亮环 + primary 白内边 + 抽屉 tabs 可见 + 拖尾线
3. **第 6 个上限**: 已选 5 个, 试选第 6 → 看到 toast
4. **indoor 模式**: 双击区域进 → indoor 楼层平面图 + indoor markers + 右下立面图 + 当前层蓝高亮
5. **跨层提示**: 进 indoor 后切到非目标层 → 右下 "目标在 F3 [点击跳转]" 蓝提示
6. **smart follow**: outdoor 选了 indoor 设备 → 切 indoor → 自动飞到该楼层
7. (可选) cluster: 缩 zoom 到 < 14 → 看圆形数字徽章

**关于权限测试 (可选)**:
- viewer 角色 (location:view 有, location:history 无) 应能进 /location-map/realtime, 不能进 /history (Sprint 0 已验)
- 本 Sprint 不依赖 viewer 测试

如有视觉问题 (marker 位置偏 / 抽屉抽错 / cluster 不渲染 / SSE 不动), 根据用户反馈精准修复, 修复后重 Step 12.1-12.3.

- [ ] **Step 12.5: 用户确认 OK 之后, git status 看本地 mirror 改动**

```bash
cd "D:/ETC_project/Netflex_claude_ni" && git status
```

Expected 文件列表:
- `frontend/src/views/location-map/components/LocationMapBase.vue` (modified — 3 个新 expose + 1 个新 emit)
- `frontend/src/views/location-map/components/ModeSwitcher.vue` (new)
- `frontend/src/views/location-map/components/DeviceListPanel.vue` (new)
- `frontend/src/views/location-map/components/DeviceDetailDrawer.vue` (new)
- `frontend/src/views/location-map/components/DeviceMarkerTooltip.vue` (new)
- `frontend/src/views/location-map/components/OutdoorStatsPanel.vue` (new)
- `frontend/src/views/location-map/components/FloorElevation.vue` (new)
- `frontend/src/views/location-map/realtime/markerRenderer.js` (new)
- `frontend/src/views/location-map/realtime/markerCluster.js` (new)
- `frontend/src/views/location-map/realtime/trailRenderer.js` (new)
- `frontend/src/views/location-map/realtime/smartFollow.js` (new)
- `frontend/src/stores/tracking.js` (new)
- `frontend/src/views/location-map/RealtimePositioning.vue` (modified — 整页重写)

如本地 mirror 跟服务器不同步 (memory feedback_silent_class_hotpatch), 用 scp 从服务器拉回每个改动文件:

```bash
for f in \
  "frontend/src/views/location-map/components/LocationMapBase.vue" \
  "frontend/src/views/location-map/components/ModeSwitcher.vue" \
  "frontend/src/views/location-map/components/DeviceListPanel.vue" \
  "frontend/src/views/location-map/components/DeviceDetailDrawer.vue" \
  "frontend/src/views/location-map/components/DeviceMarkerTooltip.vue" \
  "frontend/src/views/location-map/components/OutdoorStatsPanel.vue" \
  "frontend/src/views/location-map/components/FloorElevation.vue" \
  "frontend/src/views/location-map/realtime/markerRenderer.js" \
  "frontend/src/views/location-map/realtime/markerCluster.js" \
  "frontend/src/views/location-map/realtime/trailRenderer.js" \
  "frontend/src/views/location-map/realtime/smartFollow.js" \
  "frontend/src/stores/tracking.js" \
  "frontend/src/views/location-map/RealtimePositioning.vue"; do \
    scp "root@192.168.2.69:/app/$f" "D:/ETC_project/Netflex_claude_ni/$f" 2>/dev/null || true
done
```

(实际上 docker 里文件路径是 `/app/...`, 但 scp 不能直接到 docker 内, 上述 for 循环跑不通. 改用先 docker cp 出来到 host /tmp 再 scp:)

```bash
ssh root@192.168.2.69 'for f in \
  views/location-map/components/LocationMapBase.vue \
  views/location-map/components/ModeSwitcher.vue \
  views/location-map/components/DeviceListPanel.vue \
  views/location-map/components/DeviceDetailDrawer.vue \
  views/location-map/components/DeviceMarkerTooltip.vue \
  views/location-map/components/OutdoorStatsPanel.vue \
  views/location-map/components/FloorElevation.vue \
  views/location-map/realtime/markerRenderer.js \
  views/location-map/realtime/markerCluster.js \
  views/location-map/realtime/trailRenderer.js \
  views/location-map/realtime/smartFollow.js \
  stores/tracking.js \
  views/location-map/RealtimePositioning.vue; do \
    base=$(basename "$f"); \
    docker cp "netflex-app:/app/frontend/src/$f" "/tmp/$base"; \
  done'
# 然后 13 个 scp 命令一一拉回 (或写个本地循环)
```

实际操作建议: 改动同步从一开始就做 (每个 Task 的 scp 都同步 host /tmp + 本地 mirror 同一份, Step 12.5 只需 verify), 不要积压到最后.

- [ ] **Step 12.6: 等用户显式指令再 commit (memory feedback_no_auto_commit)**

**不要主动 commit**. 等用户说 "commit Sprint 1" 或类似指令后执行:

```bash
cd "D:/ETC_project/Netflex_claude_ni" && \
git add frontend/src/views/location-map/ \
        frontend/src/stores/tracking.js && \
git commit -m "$(cat <<'EOF'
feat: 定位地图阶段 1 Sprint 1 — 实时定位完整功能 (14 子组件 / Mock SSE)

- LocationMapBase 扩展: 新增 expose getMapInstance/floorWorldToPixel/getCurrentFloor + emit floor:resize
- 子组件: ModeSwitcher / DeviceListPanel / DeviceDetailDrawer / DeviceMarkerTooltip / OutdoorStatsPanel / FloorElevation
- 业务模块: markerRenderer / markerCluster / trailRenderer / smartFollow (纯 JS, 可独立测试)
- 状态: useTrackingStore Pinia (多目标 ≤5, primary, 4 入口共享)
- RealtimePositioning 主整合: Mock SSE 1Hz / 智能跟随 / 拖尾 5s / cluster 14 阈值

视觉规范覆盖 spec §3 全部 10 子节. Sprint 2 (历史轨迹) 待后续 plan.

spec: docs/superpowers/specs/2026-05-26-location-map-stage1-presentation-spec.md
plan: docs/superpowers/plans/2026-05-26-location-map-stage1-sprint1-realtime.md

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
EOF
)"
```

- [ ] **Step 12.7: 等用户显式指令写 SERVER_CHANGELOG (memory feedback_no_auto_commit)**

**不要主动写 changelog**. 等用户说 "写 changelog" 再在 `SERVER_CHANGELOG(3).md` 加一条.

---

## Self-Review Checklist

### 1. Spec coverage

| Spec §3 子节 | Sprint 1 Task | 覆盖? |
|---|---|---|
| §3.1 布局总览 (三栏) | T11 (主整合) | ✓ |
| §3.2 模式切换 (tab + selector + 双击) | T5 + T11 (smart follow + indoor selector watcher) | ✓ |
| §3.3 切换状态智能跟随 | T4 (smartFollow.js) + T11 (watch mode) | ✓ |
| §3.4 多目标跟踪 ≤5 / primary / 群体视图 / 拖尾 | T3 (store) + T4 (trailRenderer) + T11 (fitAllTracked) | ✓ |
| §3.3 markers 视觉 (icon + status + tracking + stale) | T2 (markerRenderer) + T11 (全局 .rt-marker CSS) | ✓ |
| §3.5 详情抽屉 + tooltip | T7 (DeviceDetailDrawer + DeviceMarkerTooltip) | ✓ |
| §3.6 室外统计浮卡 (overview + 区域分布 + sparkline) | T8 (OutdoorStatsPanel) | ✓ |
| §3.7 cluster (zoom 14 阈值) | T10 (markerCluster) | ✓ |
| §3.8 楼层立面图 + 跨层提示 | T9 (FloorElevation) | ✓ |
| §3.9 左侧列表 + chip filter + 搜索 + 默认折叠规则 | T6 (DeviceListPanel) | ✓ |
| §3.10 SSE 1Hz 接入 + 离线 stale | T11 (startStream + 全局 .rt-marker--stale CSS) | ✓ |
| §5 API 契约 (positionsService.streamPositions/getSnapshot/getProjectStats) | T11 (调用) | ✓ |

**结论**: spec §3 全部 10 子节 + §5 API 契约都有 Task 对应. §3.10 离线 15min 隐藏阈值由 Mock service 决定 (本期不实现, 因 Mock 数据是无限刷新; 真后端来时随 SSE position_lost 事件实现).

### 2. Placeholder scan

逐 Task 自检:
- T1 Step 1.6 `currentFloor.value` — **明确告知** "若 Sprint 0 代码内不叫 currentFloor 则替换为实际变量名" + 提供 grep 命令找正确名 + 提供 fallback (新加 ref). 不算 placeholder.
- T2 Step 2.2 `getDeviceIconSvg(d, 18)` 签名 — **明确告知** "若签名不对换 helper" + 提供 grep 命令. 不算 placeholder.
- T11 Step 11.2 `api.get('/api/devices?...&for_realtime=1')` — 这个 query 参数 `for_realtime=1` 是新设, 后端 device 路由可能没有这个 filter. **风险点**: 但即使后端忽略此参数, 也只是返回全量 devices, 前端再 `.filter(!suppressed)` 即可, 不崩.
- T11 Step 11.2 `area.center_lnglat / area.center_lng/center_lat` — 沿用 Sprint 0 LocationMapBase loadAreas 派生数据结构 (`a.boundaryPolygon || a.boundary_polygon`), 同样适配多 key. 不算 placeholder.
- T11 Step 11.2 `setFitView(markers...)` 写法 — 用临时构造 Marker 当 bound provider, AMap 接受这种模式. Sprint 2 历史轨迹可用更优雅的 `Bounds` 对象, 本 Sprint 简化 ok.

无明确 TBD / TODO 阻塞.

### 3. Type consistency

**LocationMapBase API (Sprint 0 + T1 扩展)**:
- props: `projectId: Number, readOnly: Boolean` — Sprint 0 已固
- emit: `area:dblclick / indoor:enter / indoor:exit / floor:change / floor:resize / map:ready` — T1 新增 `floor:resize`
- expose: `enterIndoor(area) / exitIndoor() / switchFloor(floorId) / getMarkerLayer() / getMapInstance() / floorWorldToPixel(x,y) / getCurrentFloor()` — T1 新增后 3 个
- T11 引用全部对齐 (`baseRef.value.enterIndoor / exitIndoor / switchFloor / getMarkerLayer / getMapInstance / floorWorldToPixel`) ✓

**tracking store API**:
- T3 export: `useTrackingStore`, `MAX_TRACKED`, 方法 `track/untrack/toggle/setPrimary/clear`, 计算 `tracked/isTracked/isPrimary/isFull`, ref `trackedIds/primaryId/lastFullError`
- T6 DeviceListPanel 用: `isTracked / isFull / track / untrack` ✓
- T7 DeviceDetailDrawer 用: `isTracked` ✓
- T11 RealtimePositioning 用: 全部 ✓

**positionsService API (Sprint 0 已固)**:
- `getPosition / getSnapshot / streamPositions({onUpdate,onLost,onError}) / getTrajectory / getProjectStats`
- T11 用 `getSnapshot / streamPositions / getProjectStats` ✓ (历史轨迹留 Sprint 2)

**markerRenderer / markerCluster / trail / smartFollow API**:
- T2 markerRenderer: `createMarkerEl({device,status,selected,isPrimary,stale}) / updateMarkerEl(el, {...}) / deriveStatus(device)`
- T11 调用: `createMarkerEl({device:d, status, selected, isPrimary, stale}) / updateMarkerEl(ext.el, {...}) / deriveStatus(d)` ✓
- T10 markerCluster: `createCluster(map) → {setMarkers, destroy, CLUSTER_ZOOM_THRESHOLD}`
- T11 调用: `cluster = createCluster(mapInst); cluster.setMarkers(...); cluster.destroy()` ✓
- T4 trail: `createTrailManager({map}) → {appendPoint(id,point), removeDevice(id), clear, destroy}`
- T11 调用: `trail.appendPoint(it.device_id, {...}); trail.removeDevice(id); trail.destroy()` ✓
- T4 smart: `makeSmartFollow({baseRef, trackingStore, toast}) → {switchTo(targetMode, primaryPos, areas)}`
- T11 调用: `smart = makeSmartFollow({baseRef, trackingStore: tracking, toast}); smart.switchTo(...)` ✓

**子组件 props/emit 对齐**:
- ModeSwitcher emit `update:modelValue, update:selectedAreaId, fit-all` → T11 用 v-model + v-model:selected-area-id + @fit-all ✓
- DeviceListPanel emit `update:collapsed, hover-device, click-device` → T11 用 v-model:collapsed + @hover-device + @click-device ✓
- DeviceDetailDrawer emit `update:open, update:activeId, track, untrack, jump-history, jump-floor, open-device, switch-primary` → T11 用全部除 switch-primary (primary 切换在 store 直接做, 这个 emit 是冗余, 但留着无害) — 一致 ✓
- DeviceMarkerTooltip props `device, position, status` → T11 用 hoverDevice / hoverPosition / `hoverDevice?._status` ✓
- OutdoorStatsPanel emit `update:collapsed, fly-to-area` → T11 用 v-model:collapsed + @fly-to-area ✓
- FloorElevation emit `switch-floor` → T11 用 @switch-floor ✓

### 4. Ambiguity / 风险点

- **T1 currentFloor 变量名假设**: Sprint 0 LocationMapBase 可能没显式保存 currentFloor ref (查看 grep 看不到). 已在 Task 1.6 给 fallback (新加 ref). Executor 必须先 grep 验证.
- **T11 indoor markers 像素映射**: `floorWorldToPixel(x, y)` 假设楼层米尺度可从 `floor.width_m / height_m` 拿. 若 floor 表没这字段 (Sprint 0 业务模型不确定), 退化为 "1m=1px" — 视觉会偏但不崩. 真实修复 plan 应在 Sprint 1 落地后 audit floor meta 表是否需补字段, **不阻塞本 Sprint**.
- **T11 `api.get('/api/devices?...&for_realtime=1')` 假设**: 现有 device 路由可能没此 filter. **fallback 安全**: 即使忽略 filter, 前端 `.filter(!suppressed)` 兜底.
- **T10 cluster `_extData.status` 写入时机**: T11 在 `new AMap.Marker({extData: {status}})` 写入, T10 `renderClusterMarker` 读 `clusterData[i]._extData.status` — 调用栈一致 ✓.
- **T4 smartFollow.js indoor → outdoor panTo 用 area.center_lnglat**: Sprint 0 LocationMapBase loadAreas 拿到的 area 结构含 `center_lng/center_lat` (从 grep 看到). smartFollow 已经做了多 key fallback (`area.center_lnglat || [area.center_lng, area.center_lat]`).
- **T11 室外 fitAllTracked 借临时 marker 做 setFitView**: AMap 接受这种模式, 但临时 marker 没 cleanup 会泄漏 — 已用 `false` 参数 + `[60,60,60,60]` padding 跳过. 若实际 leak 视觉验证发现, T12 修复.

### 5. Memory 约束符合性

- ✓ `feedback_frontend_build_first`: T12.1 用 `node:20-slim` docker run + dist docker cp
- ✓ `feedback_deploy_verify_port`: T12.3 curl `:5003`
- ✓ `feedback_no_playwright_global_audit`: T12.4 让用户截图反馈, 不主动 Playwright
- ✓ `feedback_no_auto_commit`: T12.6/12.7 等用户显式指令再 commit + changelog
- ✓ `feedback_silent_class_hotpatch`: T12.5 git status + 主动 scp 回本地 mirror 协议
- ✓ `feedback_windows_tmp_edit_path`: 所有 scp/cp 用 `D:/tmp/` 显式路径 + Edit 工具落 Win 路径
- ✓ `feedback_lucide_map_shadow`: T11.4 单独 grep 验证 没 import lucide Map; 内部 globalThis.Map 显式
- ✓ `feedback_business_layering_principle`: T2 `deriveStatus` 只看 `alarm_active`; T11 加载 device 用 `for_realtime=1` 参数 + `.filter(!suppressed)` 双重保险
- ✓ `ui_table_pagination_sticky`: 本 Sprint 列表无翻页, 不适用
- ✓ `feedback_loca_hasside_quirk`: 本 Sprint 不用 loca, 但 cluster 自定义渲染走 setContent + setOffset (符合 AMap API quirk)

---

## Execution Handoff

**Plan complete and saved to `docs/superpowers/plans/2026-05-26-location-map-stage1-sprint1-realtime.md`.**

**Sprint 1 范围**: 12 tasks, 前端新增 12 文件 + 修改 2 文件 (LocationMapBase 扩展 + RealtimePositioning 重写). 估时单人 4-5 天, 派 subagent 并行 2.5-3 天.

**两个执行选项**:

**1. Subagent-Driven (recommended)** — 每个 Task 派一个独立 subagent (fresh context), Task 之间 review diff 并签字. T2/T3/T5/T6/T7/T8/T9/T10 之间互不依赖, 可并行 8 个 subagent. T1/T4 依赖前置 (T1 在 T11 之前必落, T4 在 T11 之前必落). T11 必须等所有前置完成. 适合本 plan (12 task, 中型).

**2. Inline Execution** — 在本 session 顺序执行所有 Task, 主 context 会膨胀 (12 task 共 ~3000 行代码 + ~30 次 scp/docker cp). 大概率到 T9/T10 已经压到 context 上限. 不推荐.

**Sprint 2 范围** (待后续 plan 文档, 本 Sprint 1 不动):
- 历史轨迹完整功能 (TrajectoryPlayer / 渐变色 / 停留点 / 幽灵延续 / 跨楼层箭头 / 统计面板 / HistoryTrajectory 整合)
- 旧 `Trajectory.vue` 删除

**Which approach?**
