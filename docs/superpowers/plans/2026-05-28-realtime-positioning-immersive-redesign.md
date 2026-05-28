# 实时定位沉浸式重构 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 `/location-map/realtime` 重构为"地图全屏铺底 + 玻璃浮窗叠加 + outdoor↔indoor 影院过渡"的沉浸式体验, 不影响大屏与历史轨迹。

**Architecture:** 7 个玻璃浮窗 (模式胶囊/概览/设备列表/详情抽屉/跟踪条/工具栏/楼层条) 叠在 AMap 或楼层图之上, cinematicTransition.js 编排 zoom+crossfade+scale 过渡; IndoorViewEmbedded 三栏改浮窗 + 浅色化 (~80 处 token 替换), Marker 视觉分 L1-L5 五档, 抽屉信息分区重排。

**Tech Stack:** Vue 3.5 + Pinia + AMap JS API 2.0 + Vite 8, 无单元测试框架。验证靠: vite build + 服务器 curl md5 + 用户截图反馈。

**Spec 锚点:** [docs/superpowers/specs/2026-05-28-realtime-positioning-immersive-redesign.md](../specs/2026-05-28-realtime-positioning-immersive-redesign.md) — 所有 §N 引用都指向该 spec。

---

## 工程上下文 (执行前必读)

### 路径双面
- **本地编辑面 (Windows)**: `d:/ETC_project/Netflex_claude_ni/frontend/src/` ← Claude 用 Edit/Write tool 改这里
- **服务器构建面**: `root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/` ← scp 推过去 + 在这里 build
- 两面的 `src/views/location-map/...` 内容**必须保持一致** (修改本地后立刻 scp)

### 服务器命令
```bash
# scp 单文件 (示例)
scp <local-file> root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/<dest>

# scp 多文件 (rsync 优选, 避免遗漏)
rsync -av --delete d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/ root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/

# 服务器 deploy (prod 容器必须 make deploy — build + image rebuild + container recreate + smoke, ~30-60s)
# 不要用 make build-fe (仅 dev 模式有效, prod 容器 baked-in dist, 改 host 无效)
# 参考 memory: feedback_make_deploy_not_build_fe
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy"

# curl 验真实端口 (memory: feedback_deploy_verify_port)
curl -s http://192.168.2.69:5003/ | head -20    # 验首页可达
curl -s http://192.168.2.69:5003/assets/index-<hash>.js | md5sum  # 验 bundle md5
```

### 提交规则 (memory: feedback_no_auto_commit + feedback_changelog_not_solo_commit)
- 改完 → 推服务器 → build → 用户截图验证, **不主动 commit**
- 用户明确说"提交"才走 `git add` + `git commit` + 写 SERVER_CHANGELOG(3).md (随代码一起入库)
- changelog **不单独 commit**

### 视觉验证规则 (memory: feedback_no_playwright_global_audit)
- **绝不**主动用 Playwright 截图
- build 成功 + bundle md5 一致 = 代码上线证据
- 视觉对错由用户截图反馈

### 关键 Vue 陷阱 (memory)
- `<template v-if v-for>` 必须拆分 (feedback_vue_template_v_if_v_for_combo)
- non-scoped `<style>` 不是真全局 (feedback_vue_sfc_style_not_global) — 跨组件用 DOM 的样式抽到 `.css` 由 JS import
- 全局 import lucide `{ Map }` 会遮蔽 `globalThis.Map` (feedback_lucide_map_shadow)
- watch + RAF 高频更新双保险 (feedback_vue_watch_raf_skip)
- plan/spec 字段名必须 grep 数据源核实 (feedback_plan_field_name_trust)

---

## File Structure (4 Sprints 全部新建/修改/删除清单)

### 新建 (Sprint 标注)
| 文件 | Sprint | 责任 |
|------|--------|------|
| `frontend/src/styles/location-map-glass.css` | S1 | 玻璃拟态 CSS 变量 + `.lmg-panel` 基线 |
| `frontend/src/views/location-map/components/ModeCapsule.vue` | S1 | 左上模式胶囊 (替代 ModeSwitcher) |
| `frontend/src/views/location-map/components/OverviewPanel.vue` | S1 | 右上概览面板 (替代 OutdoorStatsPanel, mode-aware) |
| `frontend/src/views/location-map/realtime/cinematicTransition.js` | S2 | 影院过渡 orchestrator |
| `frontend/src/views/location-map/components/FloorRibbon.vue` | S2 | 左侧楼层条 (indoor 模式) |
| `frontend/src/views/location-map/components/TrackingChipBar.vue` | S3 | 左下跟踪芯片条 |
| `frontend/src/views/location-map/components/MapToolbar.vue` | S3 | 右下地图工具栏 |
| `frontend/src/views/location-map/components/FilterPopover.vue` | S3 | 设备列表的滤镜 popover |

### 修改 (Sprint 标注)
| 文件 | Sprint | 改动 |
|------|--------|------|
| `frontend/src/views/location-map/LocationMapLayout.vue` | S1 | 去掉独立面包屑, import 主题 css |
| `frontend/src/views/location-map/RealtimePositioning.vue` | S1, S2, S3 | 重排浮窗组件, 接入 cinematic transition |
| `frontend/src/views/location-map/components/DeviceListPanel.vue` | S3 | 分组方式 + 视图模式 + 滤镜 popover + 收起态升级 |
| `frontend/src/views/location-map/components/DeviceDetailDrawer.vue` | S3 | 信息分区重排 + 多目标 tabs 溢出 |
| `frontend/src/views/location-map/components/DeviceMarkerTooltip.vue` | S3 | 富化 + 钉位 marker 上方 |
| `frontend/src/views/location-map/components/LocationMapBase.vue` | S3 | marker hover 传位置给 tooltip + map fog 提到 cinematic 控制 |
| `frontend/src/views/location-map/IndoorViewEmbedded.vue` | S2 | 三栏 → 浮窗 + 80 处深色 token → 浅色 |
| `frontend/src/views/location-map/realtime/markerRenderer.js` | S4 | L1-L5 视觉档逻辑 |
| `frontend/src/views/location-map/realtime/markerRenderer.css` | S4 | L1-L5 CSS rules |

### 删除 (Sprint 标注, 推迟到最后清理)
| 文件 | Sprint | 备注 |
|------|--------|------|
| `frontend/src/views/location-map/components/ModeSwitcher.vue` | S4 | S1 时新组件接管, S4 cleanup 时删除旧文件 |
| `frontend/src/views/location-map/components/OutdoorStatsPanel.vue` | S4 | 同上 |

### 不动 (本 spec 全程)
- `frontend/src/views/IndoorView.vue` (大屏)
- `frontend/src/views/OverviewScreen.vue` (大屏)
- `frontend/src/views/location-map/HistoryTrajectory.vue` (历史轨迹)
- `frontend/src/views/location-map/HistoryIndoorView.vue` (历史轨迹)
- `frontend/src/composables/useDeviceClustering.js` (共享低层)
- `frontend/src/stores/clusterSettings.js` (共享低层)
- `frontend/src/services/positions/**` (数据层)
- 任何后端文件

---

# Sprint 1 · 主题与浮窗壳子 (1-2 周, ~7 tasks)

**S1 Goal:** outdoor 页面"换皮": 玻璃浮窗 + 100% 地图视口 + 面包屑合并入胶囊 + 右上概览 mode-aware。 indoor 维持现状 (老 IndoorViewEmbedded 全屏接管, 无过渡)。

### Task S1.1: 玻璃主题 CSS token

**Files:**
- Create: `frontend/src/styles/location-map-glass.css`

- [ ] **Step 1: 写主题文件**

文件内容:

```css
/* location-map-glass.css — 实时定位/历史轨迹 浮窗玻璃拟态主题 token
 * Spec §3.1
 * 仅 location-map/ 下组件使用; 大屏不引用
 */

:root {
  /* 浮窗基线 */
  --lmg-panel-bg: rgba(255,255,255,0.72);
  --lmg-panel-bg-strong: rgba(255,255,255,0.88);
  --lmg-panel-border: rgba(255,255,255,0.45);
  --lmg-panel-radius: 14px;
  --lmg-panel-shadow:
    0 6px 28px rgba(8,15,40,0.10),
    0 1px 0 rgba(255,255,255,0.55) inset;
  --lmg-panel-backdrop: blur(14px) saturate(140%);

  /* 文字 */
  --lmg-text-primary: #0f172a;
  --lmg-text-secondary: #475569;
  --lmg-text-muted: #94a3b8;
  --lmg-text-on-accent: #ffffff;

  /* 强调色 (跟现有 area-pin cyan 系呼应) */
  --lmg-accent: #06b6d4;
  --lmg-accent-soft: rgba(6,182,212,0.15);
  --lmg-accent-ring: rgba(6,182,212,0.5);
  --lmg-accent-strong: #0891b2;

  /* 状态色 */
  --lmg-status-online: #10b981;
  --lmg-status-offline: #94a3b8;
  --lmg-status-alarm: #ef4444;
  --lmg-status-tracking: #06b6d4;
  --lmg-status-primary: #0891b2;
  --lmg-status-warning: #f59e0b;

  /* hover / active 叠加 */
  --lmg-hover-bg: rgba(15,23,42,0.04);
  --lmg-active-bg: rgba(6,182,212,0.10);
}

.lmg-panel {
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  color: var(--lmg-text-primary);
}

.lmg-panel--strong {
  background: var(--lmg-panel-bg-strong);
}

/* backdrop-filter 不支持时降级 (Spec §3.1) */
@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .lmg-panel,
  .lmg-panel--strong { background: rgba(255,255,255,0.95); }
}

/* 浮窗共用过渡 */
.lmg-panel--slide-enter-active,
.lmg-panel--slide-leave-active {
  transition: transform 0.22s ease-out, opacity 0.18s;
}
.lmg-panel--slide-enter-from { transform: translateX(-12px); opacity: 0; }
.lmg-panel--slide-leave-to   { transform: translateX(-12px); opacity: 0; }

/* 浮窗共用 z-index (Spec §2.3, 单一来源) */
.lmg-z-overview     { z-index: 30; }
.lmg-z-capsule      { z-index: 40; }
.lmg-z-tracking     { z-index: 45; }
.lmg-z-toolbar      { z-index: 45; }
.lmg-z-list         { z-index: 50; }
.lmg-z-drawer       { z-index: 60; }
.lmg-z-tooltip      { z-index: 80; }
.lmg-z-popover      { z-index: 100; }
.lmg-z-toast        { z-index: 200; }
.lmg-z-transition   { z-index: 999; }
```

- [ ] **Step 2: 验证文件落地**

Run: `wc -l "d:/ETC_project/Netflex_claude_ni/frontend/src/styles/location-map-glass.css"`
Expected: 大约 70-80 行

- [ ] **Step 3: scp 推服务器**

Run: `scp "d:/ETC_project/Netflex_claude_ni/frontend/src/styles/location-map-glass.css" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/styles/location-map-glass.css`
Expected: 1 file copied

- [ ] **Step 4: 不 build (没人 import 这个文件, build 无意义)**

S1.2 才在 LocationMapLayout 注入, 那时再 build 验证。

---

### Task S1.2: LocationMapLayout 注入主题 + 去面包屑

**Files:**
- Modify: `frontend/src/views/location-map/LocationMapLayout.vue` (全文 30 行)

- [ ] **Step 1: 读现状文件**

确认现状 30 行结构 (PageLayout + NfBreadcrumb + router-view)。

- [ ] **Step 2: 改文件**

新文件内容 (全量覆盖):

```vue
<!--
  LocationMapLayout.vue — 定位地图父级路由壳子.
  Sprint 1 (2026-05-28): 沉浸式重构 — 去掉独立面包屑, 改由 ModeCapsule 承担; 注入玻璃主题 CSS.
  地图本体 (LocationMapBase) 在各 child view (RealtimePositioning / HistoryTrajectory) 里渲染.
-->
<template>
  <PageLayout>
    <router-view />
  </PageLayout>
</template>

<script setup>
import PageLayout from '../../components/PageLayout.vue'
import '../../styles/location-map-glass.css'  // Sprint 1: 玻璃主题 token, 所有 location-map 组件共用
</script>
```

注意: NfBreadcrumb import 和 `breadcrumb` computed 全部删除 (面包屑改由 ModeCapsule 承担, Spec §5.2)。

- [ ] **Step 3: scp + build**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/LocationMapLayout.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/LocationMapLayout.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -20"
```
Expected: `built in X.XXs` 无 error

- [ ] **Step 4: 验证 bundle 含主题 class**

```bash
ssh root@192.168.2.69 "grep -o 'lmg-panel' /root/Netflex_claude/Netflex/frontend/dist/assets/index-*.css | head -3"
```
Expected: 至少出现 1 次 `lmg-panel`

- [ ] **Step 5: 等用户截图验证**

报告: "S1.2 完成: LocationMapLayout 已去面包屑+注入主题。请打开 http://192.168.2.69:5003/location-map/realtime 截图反馈, 应该看到面包屑消失, 地图布局现在缺少顶栏导航 (S1.3 ModeCapsule 才补回)"

---

### Task S1.3: ModeCapsule 组件 (左上模式胶囊)

**Files:**
- Create: `frontend/src/views/location-map/components/ModeCapsule.vue`

- [ ] **Step 1: 写组件**

文件内容:

```vue
<!--
  ModeCapsule.vue — 沉浸式左上模式胶囊 (Spec §5)
  Sprint 1 (2026-05-28): 替代 ModeSwitcher, 合并面包屑标题 + 室外/室内 segment + 区域 select.
  "1Hz live" 指示挪到 OverviewPanel, "全部框选" 挪到 MapToolbar.

  Props:
    mode: 'outdoor' | 'indoor'
    selectedAreaId: number | null
    areas: Array<{id, name, hasFloorPlans?}>
    pageTitle: string (默认 "实时定位")

  Emits:
    update:mode (mode)
    update:selectedAreaId (id)
    request-enter-indoor (areaId)   — 用户点 [室内] 时, 父组件决定是否调 cinematic transition
    request-exit-indoor ()          — 用户点 [室外] 时, 父组件决定是否调 cinematic transition
-->
<template>
  <div class="mode-capsule lmg-panel lmg-z-capsule">
    <span class="mc-title">{{ pageTitle }}</span>

    <div class="mc-seg">
      <button
        class="mc-seg-btn"
        :class="{ active: mode === 'outdoor' }"
        @click="onClickOutdoor"
      >室外</button>
      <button
        class="mc-seg-btn"
        :class="{ active: mode === 'indoor' }"
        :disabled="!hasIndoorOption"
        :title="hasIndoorOption ? '' : '当前项目没有可用的室内楼层'"
        @click="onClickIndoor"
      >室内</button>
    </div>

    <select
      class="mc-area"
      :value="selectedAreaId ?? ''"
      @change="onAreaChange"
    >
      <option value="" disabled>选择区域</option>
      <option v-for="a in areas" :key="a.id" :value="a.id">{{ a.name }}</option>
    </select>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  mode: { type: String, default: 'outdoor' },
  selectedAreaId: { type: Number, default: null },
  areas: { type: Array, default: () => [] },
  pageTitle: { type: String, default: '实时定位' },
})

const emit = defineEmits([
  'update:mode',
  'update:selectedAreaId',
  'request-enter-indoor',
  'request-exit-indoor',
])

const hasIndoorOption = computed(() =>
  props.areas.some(a => a.hasFloorPlans || a.hasFloorPlan || (a.floors && a.floors.length))
)

function onAreaChange(e) {
  const v = e.target.value
  emit('update:selectedAreaId', v === '' ? null : Number(v))
}

function onClickOutdoor() {
  if (props.mode === 'outdoor') return
  emit('request-exit-indoor')
}

function onClickIndoor() {
  if (!hasIndoorOption.value) return
  if (props.mode === 'indoor') return
  // 没选区域时, 默认进入第一个有楼层的区域 (Spec §4.4)
  let targetAreaId = props.selectedAreaId
  if (!targetAreaId) {
    const first = props.areas.find(a => a.hasFloorPlans || a.hasFloorPlan || (a.floors && a.floors.length))
    targetAreaId = first?.id || null
    if (targetAreaId) emit('update:selectedAreaId', targetAreaId)
  }
  if (targetAreaId) emit('request-enter-indoor', targetAreaId)
}
</script>

<style scoped>
.mode-capsule {
  position: absolute;
  top: 16px;
  left: 16px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 0 14px;
  font-size: 13px;
  color: var(--lmg-text-primary);
  user-select: none;
}

.mc-title {
  font-weight: 600;
  color: var(--lmg-text-primary);
  white-space: nowrap;
}

.mc-seg {
  display: inline-flex;
  background: var(--lmg-hover-bg);
  border-radius: 8px;
  padding: 2px;
}
.mc-seg-btn {
  padding: 4px 14px;
  border: 0;
  background: transparent;
  border-radius: 6px;
  cursor: pointer;
  font-size: 12px;
  color: var(--lmg-text-secondary);
  font-weight: 500;
  transition: background 0.15s, color 0.15s;
}
.mc-seg-btn:hover:not(:disabled) {
  color: var(--lmg-text-primary);
}
.mc-seg-btn.active {
  background: #ffffff;
  color: var(--lmg-accent-strong);
  box-shadow: 0 1px 3px rgba(0,0,0,0.08);
}
.mc-seg-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.mc-area {
  padding: 4px 10px;
  border: 1px solid rgba(0,0,0,0.08);
  border-radius: 6px;
  background: rgba(255,255,255,0.6);
  font-size: 12px;
  color: var(--lmg-text-primary);
  min-width: 120px;
  cursor: pointer;
}
</style>
```

- [ ] **Step 2: scp**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/ModeCapsule.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/ModeCapsule.vue
```

- [ ] **Step 3: 没人 import, 不 build 不验证**

S1.5 在 RealtimePositioning 接入时才 build。

---

### Task S1.4: OverviewPanel 改名升级 (右上概览, mode-aware)

**Files:**
- Create: `frontend/src/views/location-map/components/OverviewPanel.vue`
- (Do NOT modify or delete `OutdoorStatsPanel.vue` yet — Spec §14.3 推迟到 S4)

- [ ] **Step 1: 写新组件**

新建 `OverviewPanel.vue` 内容 (含 live 指示 + outdoor/indoor 两种内容, 折叠 localStorage):

```vue
<!--
  OverviewPanel.vue — 沉浸式右上概览面板 (Spec §6)
  Sprint 1 (2026-05-28): 替代 OutdoorStatsPanel.vue, 改名以 mode-aware (outdoor + indoor 共用框架).
  S1 仅实现 outdoor 内容 + indoor 占位 (S2 indoor 重构时补 indoor 内容).

  Props:
    mode: 'outdoor' | 'indoor'
    outdoorStats: Object | null    (来自 positionsService.getProjectStats)
    indoorContext: Object | null   (S2 indoor 时填 { areaName, floorLabel, areaStats }, S1 不用)
    live: boolean                  (1Hz SSE 是否健在)

  Emits:
    fly-to-area (areaId)
-->
<template>
  <div class="overview-panel lmg-panel lmg-z-overview" :class="{ collapsed }">
    <header class="ov-head" @click="toggle">
      <span class="ov-head-title">{{ headTitle }}</span>
      <span class="ov-live" :class="{ 'is-live': live }">
        <span class="ov-live-dot"></span>
        <span class="ov-live-text">{{ live ? '1Hz live' : '已断开' }}</span>
      </span>
      <span class="ov-chev">{{ collapsed ? '▼' : '▲' }}</span>
    </header>

    <div v-if="!collapsed" class="ov-body">
      <template v-if="mode === 'outdoor'">
        <div class="ov-overview">
          <div class="ov-cell is-online">
            <div class="ov-num">{{ outdoorStats?.overview?.online ?? '-' }}</div>
            <div class="ov-lbl">在线</div>
          </div>
          <div class="ov-cell is-alarm">
            <div class="ov-num">{{ outdoorStats?.overview?.alarm ?? '-' }}</div>
            <div class="ov-lbl">告警</div>
          </div>
          <div class="ov-cell is-offline">
            <div class="ov-num">{{ outdoorStats?.overview?.offline ?? '-' }}</div>
            <div class="ov-lbl">离线</div>
          </div>
        </div>

        <details v-if="outdoorStats?.areas?.length" open class="ov-section">
          <summary>区域分布 ({{ outdoorStats.areas.length }})</summary>
          <ul class="ov-list">
            <li
              v-for="a in outdoorStats.areas"
              :key="a.area_id"
              class="ov-list-row"
              @click="$emit('fly-to-area', a.area_id)"
            >
              <span class="ov-list-name">{{ a.area_name }}</span>
              <span class="ov-list-cnt">{{ a.device_count }}</span>
              <span v-if="a.alarm_count" class="ov-list-alarm">{{ a.alarm_count }} 告警</span>
              <span class="ov-list-rate">{{ Math.round((a.online_rate ?? 0) * 100) }}%</span>
            </li>
          </ul>
        </details>

        <div v-if="outdoorStats?.timeseries_1h?.length" class="ov-spark">
          <svg viewBox="0 0 100 30" preserveAspectRatio="none">
            <polyline :points="onlinePts" fill="none" stroke="var(--lmg-status-online)" stroke-width="1.2" />
            <polyline :points="alarmPts" fill="none" stroke="var(--lmg-status-alarm)" stroke-width="1.2" />
          </svg>
          <small class="ov-spark-cap">最近 1h</small>
        </div>
      </template>

      <template v-else>
        <!-- S2 indoor 重构时填充, S1 仅占位 -->
        <div class="ov-empty">室内概览将在 Sprint 2 引入</div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'

const props = defineProps({
  mode: { type: String, default: 'outdoor' },
  outdoorStats: { type: Object, default: null },
  indoorContext: { type: Object, default: null },
  live: { type: Boolean, default: true },
})

defineEmits(['fly-to-area'])

const STORAGE_KEY = 'lmg.overview.collapsed'
const collapsed = ref(false)

onMounted(() => {
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    if (v === '1') collapsed.value = true
  } catch (_) {}
})
function toggle() {
  collapsed.value = !collapsed.value
  try { localStorage.setItem(STORAGE_KEY, collapsed.value ? '1' : '0') } catch (_) {}
}

const headTitle = computed(() => {
  if (props.mode === 'outdoor') return '室外概览'
  if (props.indoorContext) {
    return `${props.indoorContext.areaName || ''} · ${props.indoorContext.floorLabel || ''}`
  }
  return '室内概览'
})

function buildPolyPoints(series, key) {
  if (!series || !series.length) return ''
  const max = Math.max(...series.map(p => Number(p[key]) || 0), 1)
  return series.map((p, i) => {
    const x = (i / (series.length - 1 || 1)) * 100
    const y = 30 - ((Number(p[key]) || 0) / max) * 28
    return `${x.toFixed(1)},${y.toFixed(1)}`
  }).join(' ')
}
const onlinePts = computed(() => buildPolyPoints(props.outdoorStats?.timeseries_1h, 'online'))
const alarmPts = computed(() => buildPolyPoints(props.outdoorStats?.timeseries_1h, 'alarm'))
</script>

<style scoped>
.overview-panel {
  position: absolute;
  top: 16px;
  right: 16px;
  width: 280px;
  font-size: 12px;
  color: var(--lmg-text-primary);
  overflow: hidden;
}
.overview-panel.collapsed { width: 200px; }

.ov-head {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  cursor: pointer;
  user-select: none;
  border-bottom: 1px solid rgba(0,0,0,0.06);
}
.overview-panel.collapsed .ov-head { border-bottom: 0; }

.ov-head-title { flex: 1; font-weight: 600; }
.ov-chev { color: var(--lmg-text-muted); font-size: 10px; }

.ov-live {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--lmg-text-muted);
}
.ov-live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--lmg-text-muted);
}
.ov-live.is-live .ov-live-dot {
  background: var(--lmg-status-online);
  animation: ov-pulse 1.5s infinite;
}
.ov-live.is-live .ov-live-text { color: var(--lmg-status-online); }

@keyframes ov-pulse {
  0%   { box-shadow: 0 0 0 0   rgba(16,185,129,0.5); }
  100% { box-shadow: 0 0 0 6px rgba(16,185,129,0);   }
}

.ov-body { padding: 12px; }

.ov-overview {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-bottom: 10px;
}
.ov-cell {
  text-align: center;
  padding: 6px 4px;
  border-radius: 8px;
}
.ov-cell.is-online { background: rgba(16,185,129,0.10); color: #047857; }
.ov-cell.is-alarm  { background: rgba(239,68,68,0.10);  color: #b91c1c; }
.ov-cell.is-offline{ background: rgba(107,114,128,0.10); color: #4b5563; }
.ov-num { font-size: 20px; font-weight: 700; }
.ov-lbl { font-size: 11px; opacity: 0.7; }

.ov-section summary {
  cursor: pointer;
  padding: 4px 0;
  color: var(--lmg-text-secondary);
}
.ov-list {
  list-style: none;
  margin: 4px 0 0;
  padding: 0;
  max-height: 180px;
  overflow-y: auto;
}
.ov-list-row {
  display: grid;
  grid-template-columns: 1fr auto auto auto;
  gap: 6px;
  padding: 4px 6px;
  align-items: center;
  cursor: pointer;
  border-radius: 4px;
  font-size: 11px;
}
.ov-list-row:hover { background: var(--lmg-hover-bg); }
.ov-list-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ov-list-cnt { color: var(--lmg-text-secondary); }
.ov-list-alarm { color: var(--lmg-status-alarm); }
.ov-list-rate { color: var(--lmg-status-online); }

.ov-spark { margin-top: 10px; height: 36px; }
.ov-spark svg { width: 100%; height: 30px; }
.ov-spark-cap { display: block; text-align: right; color: var(--lmg-text-muted); margin-top: 2px; }

.ov-empty { padding: 12px; color: var(--lmg-text-muted); text-align: center; font-size: 11px; }
</style>
```

- [ ] **Step 2: scp**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/OverviewPanel.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/OverviewPanel.vue
```

- [ ] **Step 3: 暂不 build (S1.5 接入时一起)**

---

### Task S1.5: RealtimePositioning 接入新浮窗 (S1 主交付)

**Files:**
- Modify: `frontend/src/views/location-map/RealtimePositioning.vue`

- [ ] **Step 1: 读现状 RealtimePositioning.vue 全文确认当前 import**

参考 [RealtimePositioning.vue:1-516](frontend/src/views/location-map/RealtimePositioning.vue), 重点关注:
- import ModeSwitcher / OutdoorStatsPanel
- `<ModeSwitcher .../>` 和 `<OutdoorStatsPanel .../>` 的用法

- [ ] **Step 2: 修改 import 段**

把:
```vue
import ModeSwitcher from './components/ModeSwitcher.vue'
import OutdoorStatsPanel from './components/OutdoorStatsPanel.vue'
```
改成:
```vue
import ModeCapsule from './components/ModeCapsule.vue'
import OverviewPanel from './components/OverviewPanel.vue'
```

(旧的 ModeSwitcher.vue / OutdoorStatsPanel.vue 文件保留, S4 cleanup 删除)

- [ ] **Step 3: 修改 template (替换组件)**

原 outdoor 模板:
```vue
<ModeSwitcher
  v-model="mode"
  v-model:selected-area-id="selectedAreaId"
  :areas="areas"
  :live="liveOn"
  :tracked-count="tracking.tracked.length"
  @fit-all="fitAllTracked"
/>

<div class="realtime__body">
  <DeviceListPanel ... />

  <div class="realtime__map-wrap">
    <LocationMapBase ... />

    <OutdoorStatsPanel
      :stats="projectStats"
      v-model:collapsed="statsCollapsed"
      @fly-to-area="flyToArea"
    />

    <DeviceMarkerTooltip ... />
  </div>

  <DeviceDetailDrawer ... />
</div>
```

改成 (沉浸式: 地图占满 + 浮窗叠加):
```vue
<!-- Sprint 1 (2026-05-28): 沉浸式改版 — 地图 100% 视口, 控件全浮窗 -->
<div class="realtime__map-wrap realtime__map-wrap--immersive">
  <LocationMapBase
    ref="baseRef"
    :project-id="projectId"
    :read-only="false"
    @area:dblclick="onAreaDblclick"
    @indoor:enter="onIndoorEnter"
    @indoor:exit="onIndoorExit"
    @map:ready="onMapReady"
  />

  <!-- 浮窗 1: 左上模式胶囊 -->
  <ModeCapsule
    v-model:mode="mode"
    v-model:selected-area-id="selectedAreaId"
    :areas="areas"
    page-title="实时定位"
    @request-enter-indoor="onRequestEnterIndoor"
    @request-exit-indoor="onRequestExitIndoor"
  />

  <!-- 浮窗 2: 右上概览 -->
  <OverviewPanel
    :mode="mode"
    :outdoor-stats="projectStats"
    :live="liveOn"
    @fly-to-area="flyToArea"
  />

  <!-- 左侧设备列表 (S3 升级为新浮窗形态; S1 沿用旧 DeviceListPanel) -->
  <DeviceListPanel
    :devices="enrichedDevices"
    :mode="mode"
    :product-types="productTypes"
    :systems="systems"
    :areas="areas"
    v-model:collapsed="listCollapsed"
    @hover-device="onHoverDevice"
    @click-device="onClickDevice"
    class="realtime__list lmg-z-list"
  />

  <!-- 右侧详情抽屉 (S3 升级; S1 沿用旧 DeviceDetailDrawer) -->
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
    class="realtime__drawer lmg-z-drawer"
  />

  <DeviceMarkerTooltip
    :device="hoverDevice"
    :position="hoverPosition"
    :status="hoverDevice?._status || 'online'"
  />
</div>
```

注意:
- 顶部不再有 ModeSwitcher 独立 bar, 整个 `<div class="realtime__body">` 移除
- 改成单一全屏 `<div class="realtime__map-wrap realtime__map-wrap--immersive">`
- 室内分支 `<template v-else>` 包裹的 `<IndoorViewEmbedded>` 保留不动 (S2 才改)

- [ ] **Step 4: 加 outdoor 模式 toggle 处理函数**

在 `<script setup>` 添加:

```js
// Sprint 1: ModeCapsule 触发的 indoor 进入/退出 — S1 不走 cinematic, 复用现有逻辑
function onRequestEnterIndoor(areaId) {
  if (!areaId) return
  // 复用现有 onIndoorEnter, 但需先从 areas 拿 building 数据传给 LocationMapBase
  const area = _cachedAreasInternal.value?.find(a => a.id === areaId)
  if (!area) {
    selectedAreaId.value = areaId
    mode.value = 'indoor'
    return
  }
  // 显式调用 enterIndoor (LocationMapBase expose 的方法)
  baseRef.value?.enterIndoor?.(area)
}
function onRequestExitIndoor() {
  // 触发 IndoorViewEmbedded exit → 走 onIndoorViewExit
  mode.value = 'outdoor'
  currentFloorId.value = null
}
```

补充: 需要拿到 `_cachedAreasInternal`. RealtimePositioning 当前没有这个 ref, areas 数据从 `/api/areas` 拉。可以直接用 `areas.value` (已经是 enriched 列表)。简化:

```js
function onRequestEnterIndoor(areaId) {
  if (!areaId) return
  selectedAreaId.value = areaId
  // 复用现有 LocationMapBase.enterIndoor (它内部会查 _cachedAreas)
  const area = areas.value.find(a => a.id === areaId)
  if (area && baseRef.value?.enterIndoor) {
    baseRef.value.enterIndoor(area)
  } else {
    mode.value = 'indoor'  // 兜底
  }
}
function onRequestExitIndoor() {
  mode.value = 'outdoor'
  currentFloorId.value = null
}
```

- [ ] **Step 5: 更新 `<style scoped>` 段**

把 `.realtime__map-wrap` 和 `.realtime-positioning` 改成沉浸式 (顶栏 / body 嵌套全去掉):

```css
<style scoped>
.realtime-positioning {
  width: 100%;
  height: 100%;
  overflow: hidden;
  position: relative;
}

.realtime__map-wrap--immersive {
  position: absolute;
  inset: 0;
  overflow: hidden;
}

/* 左侧设备列表浮窗: S1 暂用旧 DeviceListPanel, 但浮起来 */
.realtime__list {
  position: absolute;
  top: 72px;     /* 避开顶部胶囊 (16+40+16) */
  left: 16px;
  bottom: 16px;
  height: auto;  /* 覆盖旧 panel 的固定 100% */
}

/* 右侧抽屉浮窗: 同理 */
.realtime__drawer {
  position: absolute;
  top: 72px;
  right: 16px;
  bottom: 16px;
  height: auto;
}

.rt-toast {
  position: absolute;
  top: 72px;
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

注意: 旧 DeviceListPanel / DeviceDetailDrawer 内部样式可能跟新浮起位置冲突 (例如它们自带 100% height / left:0)。S1 不动它们, 用外层 position 强行 override + 旧组件可能需要轻微 CSS 兼容 (用 `:deep()` 处理)。如果运行后出现位置错乱, 在 `<style scoped>` 加:

```css
.realtime__list :deep(.device-list-panel) {
  position: relative !important;  /* 让浮窗外层定位生效 */
  height: 100%;
}
.realtime__drawer :deep(.device-detail-drawer) {
  position: relative !important;
  top: auto; right: auto; bottom: auto;
  width: 100%;
  height: 100%;
  border-left: 0;
  border-radius: var(--lmg-panel-radius);
  box-shadow: none;
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
}
```

- [ ] **Step 6: scp 整个文件**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/RealtimePositioning.vue
```

- [ ] **Step 7: 服务器 build**

```bash
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -30"
```
Expected: `built in X.XXs` 无 error, dist/assets 更新

- [ ] **Step 8: 验证 bundle 关键字符串**

```bash
ssh root@192.168.2.69 "grep -o 'mode-capsule\\|overview-panel\\|realtime__map-wrap--immersive' /root/Netflex_claude/Netflex/frontend/dist/assets/*.css /root/Netflex_claude/Netflex/frontend/dist/assets/*.js | head -10"
```
Expected: 3 个 class 名各出现至少 1 次 (memory: feedback_deploy_verify — bundle grep 是上线证据)

- [ ] **Step 9: 等用户截图验证**

报告: "S1 完成: 实时定位 outdoor 页面已沉浸式化, 玻璃浮窗 + 100% 地图视口 + 面包屑入胶囊。请打开 http://192.168.2.69:5003/location-map/realtime 截图反馈:
1. 左上是否看到玻璃胶囊 (实时定位 / [室外][室内] / 区域 ▾)
2. 右上是否看到玻璃概览面板 (含 1Hz live 指示)
3. 左侧设备列表是否浮起 (玻璃感)
4. 选中设备后右侧抽屉是否浮起
5. 地图是否占满红框
6. indoor 模式 (双击 polygon) 是否能进入旧 IndoorViewEmbedded (S1 indoor 不动)"

---

### Task S1.6: 修复用户反馈的 S1 视觉细节

**Files:**
- Possibly modify: `RealtimePositioning.vue`, `OverviewPanel.vue`, `ModeCapsule.vue`, 或 DeviceListPanel/DeviceDetailDrawer 的 `:deep()` override

- [ ] **Step 1: 收用户反馈截图**

等用户回来截图。常见问题:
- DeviceListPanel 自带白底没透明 → `:deep()` 加 background transparent
- DeviceDetailDrawer 滑入动画跟新位置冲突 → 调 transition
- 浮窗之间间距不舒服 → 调 16px → 12/20px
- 胶囊文字模糊 (backdrop-filter 性能) → 加 will-change

- [ ] **Step 2: 按反馈逐一改, 重复 scp + build + 截图循环**

参照 memory `feedback_deploy_verify` 完整循环: 改 → scp → build → curl md5 → 用户截图 → 反馈 → 改。每轮 ≤ 2 个改动, 避免一次改太多看不出哪个生效。

- [ ] **Step 3: 用户确认 S1 视觉 OK**

报告: "S1 视觉验收通过, 准备进 S2"

---

### Task S1.7: S1 总结 + 可选 commit

- [ ] **Step 1: 写 S1 总结**

回顾 S1 改了什么 (Tasks S1.1-S1.6), 列出已知遗留 (例如 DeviceListPanel/Drawer 内部还没玻璃化, 等 S3)。

- [ ] **Step 2: 等用户明确说"提交"**

memory `feedback_no_auto_commit`: 不主动 commit。等用户说 "提交 S1" 或类似。

- [ ] **Step 3 (用户说提交才执行): git commit + 写 changelog**

服务器:
```bash
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && git status"
# 检查改动
```

如果改动包含 git 仓库, 走标准 commit (`SERVER_CHANGELOG(3).md` 同时更新, 一起 commit 而非单独 commit)。

---

# Sprint 2 · 影院过渡 + Indoor 浮窗化与浅色化 (2 周, ~10 tasks)

**S2 Goal:** outdoor↔indoor 切换走 cinematic transition; IndoorViewEmbedded 三栏拆为浮窗 + 全部深色 token 替换为玻璃浅色。

### Task S2.1: cinematicTransition.js orchestrator

**Files:**
- Create: `frontend/src/views/location-map/realtime/cinematicTransition.js`

- [ ] **Step 1: 写 module**

```js
/**
 * cinematicTransition.js — outdoor ↔ indoor 影院过渡 orchestrator (Spec §4)
 * Sprint 2 (2026-05-28)
 *
 * 职责:
 *   enterIndoorWithTransition({ map, areaCenter, areaId, onMidpoint, onComplete })
 *   exitIndoorWithTransition({ map, originalView, onMidpoint, onComplete })
 *
 * 时序:
 *   enter: 0-400ms AMap zoom to area + outdoor markers fade
 *          400-600ms map-fog opacity 0→0.85
 *          600-800ms onMidpoint() → indoor mount + floor-plan scale/opacity 进
 *          800ms+    onComplete() → 浮窗 in
 *   exit: 反向, 500ms 内
 *
 * 不直接操作 DOM, 通过 callback 让调用方 mount/unmount 组件 + 切 reactive ref.
 */

const ENTER_T1 = 400  // outdoor zoom + markers fade
const ENTER_T2 = 600  // fog up
const ENTER_T3 = 800  // floor-plan in (midpoint)
const EXIT_T1 = 200   // 浮窗 out
const EXIT_T2 = 350   // floor-plan out
const EXIT_T3 = 500   // fog down + outdoor restore

const INDOOR_ZOOM = 19

function _wait(ms) { return new Promise(r => setTimeout(r, ms)) }

/**
 * @param {Object} opts
 * @param {AMap.Map} opts.map               AMap 实例
 * @param {[number,number]} opts.areaCenter [lng, lat]
 * @param {function} opts.setFogOpacity     (0..1) — 调 .map-fog opacity
 * @param {function} opts.setOutdoorMarkerOpacity (0..1) — 调 outdoor markers opacity
 * @param {function} opts.onMidpoint        midpoint 时调用, 应在此 mount indoor 容器
 * @param {function} opts.onComplete        完成时调用
 * @returns {Promise<{ originalZoom, originalCenter, originalPitch }>}
 */
export async function enterIndoorWithTransition(opts) {
  const { map, areaCenter, setFogOpacity, setOutdoorMarkerOpacity, onMidpoint, onComplete } = opts

  const originalZoom = map.getZoom()
  const originalCenter = map.getCenter()
  const originalPitch = map.getPitch()

  // Phase 1: 0-400ms AMap zoom + outdoor markers fade
  try { map.setZoomAndCenter(INDOOR_ZOOM, areaCenter, false) } catch (_) {}
  setOutdoorMarkerOpacity?.(0)  // CSS transition 0.4s 由调用方控制
  await _wait(ENTER_T1)

  // Phase 2: 400-600ms fog up
  setFogOpacity?.(0.85)
  await _wait(ENTER_T2 - ENTER_T1)

  // Phase 3: 600-800ms midpoint — indoor mount + floor-plan scale in
  try { map.setPitch(0) } catch (_) {}
  await onMidpoint?.()
  await _wait(ENTER_T3 - ENTER_T2)

  // Done
  await onComplete?.()
  return { originalZoom, originalCenter, originalPitch }
}

/**
 * @param {Object} opts
 * @param {AMap.Map} opts.map
 * @param {Object} opts.originalView  { originalZoom, originalCenter, originalPitch } 来自 enterIndoorWithTransition 返回
 * @param {function} opts.setFogOpacity
 * @param {function} opts.setOutdoorMarkerOpacity
 * @param {function} opts.onMidpoint  unmount indoor 容器
 * @param {function} opts.onComplete
 */
export async function exitIndoorWithTransition(opts) {
  const { map, originalView, setFogOpacity, setOutdoorMarkerOpacity, onMidpoint, onComplete } = opts

  // Phase 1: 浮窗 out (由调用方在 onMidpoint 前自行 slide-out)
  await _wait(EXIT_T1)

  // Phase 2: indoor unmount + floor-plan out
  await onMidpoint?.()
  await _wait(EXIT_T2 - EXIT_T1)

  // Phase 3: fog down + outdoor restore
  setFogOpacity?.(0)
  setOutdoorMarkerOpacity?.(1)
  if (originalView) {
    try {
      map.setZoomAndCenter(originalView.originalZoom, originalView.originalCenter, false)
      map.setPitch(originalView.originalPitch ?? 30)
    } catch (_) {}
  }
  await _wait(EXIT_T3 - EXIT_T2)

  await onComplete?.()
}

export const TRANSITION_TIMING = {
  ENTER_TOTAL: ENTER_T3,
  EXIT_TOTAL: EXIT_T3,
  ENTER_MIDPOINT: ENTER_T2,  // indoor mount 时机
  EXIT_MIDPOINT: EXIT_T1,    // indoor unmount 时机
}
```

- [ ] **Step 2: scp**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/cinematicTransition.js" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/realtime/cinematicTransition.js
```

- [ ] **Step 3: 不 build (S2.2 接入时一起)**

---

### Task S2.2: LocationMapBase 暴露 fog opacity / outdoor marker opacity 控制

**Files:**
- Modify: `frontend/src/views/location-map/components/LocationMapBase.vue`

- [ ] **Step 1: 读 LocationMapBase.vue, 找 .map-fog 相关代码**

参考 [LocationMapBase.vue:28-48](frontend/src/views/location-map/components/LocationMapBase.vue#L28-L48) (template 中 .map-fog div) + `:class="{ visible: indoorMode }"` 控制 + style 段 `.map-fog.visible { opacity: 1; }`.

- [ ] **Step 2: 添加可编程的 fog opacity 控制**

在 `<script setup>` 顶部加:

```js
// Sprint 2: 影院过渡 — 允许业务层 (RealtimePositioning + cinematicTransition.js) 编程式设 fog opacity
const fogOpacity = ref(0)  // 0..1, 默认 0 不显示
function setFogOpacity(v) {
  fogOpacity.value = Math.max(0, Math.min(1, v))
}
```

template 里 `.map-fog` 改成:

```vue
<div ref="mapFogEl" class="map-fog"
     :class="{ visible: indoorMode || fogOpacity > 0 }"
     :style="{ opacity: fogOpacity > 0 ? fogOpacity : null }"></div>
```

(`opacity: null` 让 CSS class 接管, 兼容老逻辑)

- [ ] **Step 3: 添加 outdoor marker opacity 控制 hook**

RealtimePositioning 已经管 outdoor markers, 不在 LocationMapBase 里。改成: LocationMapBase 暴露一个 `getMapContainer()` 返回 mapEl, RealtimePositioning 拿到后给 marker DOM 加 class `rt-marker--faded`, CSS 控 opacity 0.4s。

LocationMapBase `defineExpose` 追加:
```js
defineExpose({
  // ... 已有 enterIndoor, exitIndoor, switchFloor, getMarkerLayer, getMapInstance, floorWorldToPixel, getCurrentFloor
  setFogOpacity,  // Sprint 2
  getMapContainer() { return mapEl.value },  // Sprint 2
})
```

- [ ] **Step 4: scp + 暂不 build (S2.4 接入时一起)**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/LocationMapBase.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/LocationMapBase.vue
```

---

### Task S2.3: markerRenderer.css 加 .rt-marker--faded class

**Files:**
- Modify: `frontend/src/views/location-map/realtime/markerRenderer.css`

- [ ] **Step 1: 读现状文件**

- [ ] **Step 2: 末尾追加**

```css
/* Sprint 2 (2026-05-28): 影院过渡时 outdoor markers 集体淡出 */
.rt-marker {
  transition: opacity 0.35s ease;
}
.rt-marker--faded {
  opacity: 0;
  pointer-events: none;
}
```

- [ ] **Step 3: scp**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/markerRenderer.css" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/realtime/markerRenderer.css
```

---

### Task S2.4: RealtimePositioning 接入 cinematicTransition (outdoor → indoor)

**Files:**
- Modify: `frontend/src/views/location-map/RealtimePositioning.vue`

- [ ] **Step 1: import**

```js
import { enterIndoorWithTransition, exitIndoorWithTransition } from './realtime/cinematicTransition'
```

- [ ] **Step 2: 添加 transition 状态**

```js
// Sprint 2: 影院过渡进行中标志, 防止用户连点
const transitionInFlight = ref(false)
let savedView = null
```

- [ ] **Step 3: 重写 onRequestEnterIndoor (替换 S1 简化版)**

```js
async function onRequestEnterIndoor(areaId) {
  if (transitionInFlight.value) return
  if (!areaId) return
  const area = areas.value.find(a => a.id === areaId)
  if (!area) return

  transitionInFlight.value = true
  selectedAreaId.value = areaId

  // outdoor markers 集体淡出
  const fadeOutdoor = (v) => {
    for (const [, mk] of outdoorMarkers) {
      const el = mk.getExtData?.()?.el
      if (el) el.classList.toggle('rt-marker--faded', v < 1)
    }
  }

  savedView = await enterIndoorWithTransition({
    map: map.value,
    areaCenter: [area.center_lng, area.center_lat],
    setFogOpacity: (v) => baseRef.value?.setFogOpacity?.(v),
    setOutdoorMarkerOpacity: fadeOutdoor,
    onMidpoint: async () => {
      // mount IndoorViewEmbedded (mode='indoor' 触发 v-if)
      currentFloorId.value = null
      mode.value = 'indoor'
      await nextTick()
    },
    onComplete: async () => {
      transitionInFlight.value = false
    },
  })
}
```

- [ ] **Step 4: 重写 onRequestExitIndoor + onIndoorViewExit**

```js
async function onRequestExitIndoor() {
  if (transitionInFlight.value) return
  if (mode.value !== 'indoor') return
  transitionInFlight.value = true

  const fadeOutdoor = (v) => {
    for (const [, mk] of outdoorMarkers) {
      const el = mk.getExtData?.()?.el
      if (el) el.classList.toggle('rt-marker--faded', v < 1)
    }
  }

  await exitIndoorWithTransition({
    map: map.value,
    originalView: savedView,
    setFogOpacity: (v) => baseRef.value?.setFogOpacity?.(v),
    setOutdoorMarkerOpacity: fadeOutdoor,
    onMidpoint: async () => {
      mode.value = 'outdoor'
      currentFloorId.value = null
      await nextTick()
    },
    onComplete: async () => {
      transitionInFlight.value = false
      savedView = null
    },
  })
}

// IndoorViewEmbedded 内部点 × 退出
function onIndoorViewExit() {
  onRequestExitIndoor()  // 走过渡, 而非 S1 的简单切换
}
```

- [ ] **Step 5: onAreaDblclick / onIndoorEnter 也走过渡**

```js
function onAreaDblclick(area) {
  onRequestEnterIndoor(area.id)
}
function onIndoorEnter(building) {
  // LocationMapBase 内部 enterIndoor 已被 onRequestEnterIndoor 接管
  // 这个 emit 仅做 sync 角色, 不再切 mode (已由 enterIndoorWithTransition.onMidpoint 做)
  const floors = building.floors || []
  const basis = floors.find(f => f.is_basis)
  const sortedPositive = floors.filter(f => (f.floor_num ?? 0) >= 1).sort((x, y) => (x.floor_num || 0) - (y.floor_num || 0))
  const defaultFloor = basis || sortedPositive[0] || floors[0]
  currentFloorId.value = defaultFloor?.id || null
  selectedAreaId.value = building.id
}
```

- [ ] **Step 6: scp + build**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/RealtimePositioning.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -15"
```
Expected: build pass

- [ ] **Step 7: bundle grep**

```bash
ssh root@192.168.2.69 "grep -o 'enterIndoorWithTransition\\|rt-marker--faded' /root/Netflex_claude/Netflex/frontend/dist/assets/*.js | head -5"
```
Expected: 各出现 ≥1 次

- [ ] **Step 8: 等用户截图验证过渡效果**

报告: "S2 过渡接入完成。请双击地图上一个区域 (有楼层的, 例如测试区域), 观察:
1. 进入: 视野缩放 → markers 淡出 → 雾 → IndoorView 出现 (此刻 IndoorView 还是大屏深色, S2.5+ 才改浅色)
2. 退出: IndoorView 内点退出 → 雾散 → markers 重现 → 视野复位
3. 是否流畅 600-800ms"

---

### Task S2.5: IndoorViewEmbedded 主题浅色化 (深色 token 批量替换)

**Files:**
- Modify: `frontend/src/views/location-map/IndoorViewEmbedded.vue` (2306 行, ~80 处)

⚠ memory `feedback_silent_class_hotpatch.md`: 不要漂在服务器改, 必须改本地 + scp 回。

- [ ] **Step 1: 干跑 — grep 待替换 token 数量**

```bash
grep -nE 'rgba\(15, ?20, ?36' "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/IndoorViewEmbedded.vue" | wc -l
grep -nE 'rgba\(11, ?15, ?30' "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/IndoorViewEmbedded.vue" | wc -l
grep -nE '#e5e7eb|#cbd5e1|#94a3b8' "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/IndoorViewEmbedded.vue" | wc -l
```
记录数量 (例如 26+18+45 = 89 处), 用于 step 3 完成时对比。

- [ ] **Step 2: 准备替换映射表 (Spec §13.5)**

| 原 token | 目标 |
|---------|------|
| `background: radial-gradient(... 深蓝...)` (根元素) | `background: #f0f4f8` (跟 outdoor `.map-wrap` 一致) |
| `rgba(15, 20, 36, 0.92)` | `var(--lmg-panel-bg-strong)` |
| `rgba(15, 20, 36, 0.7)` 及类似 0.6/0.8 | `var(--lmg-panel-bg)` |
| `rgba(11, 15, 30, 0.85)` | `var(--lmg-panel-bg)` |
| `color: #e5e7eb` / `#f1f5f9` 作主文本 | `var(--lmg-text-primary)` |
| `color: #cbd5e1` 作次级文本 | `var(--lmg-text-secondary)` |
| `color: #94a3b8` / `#64748b` 作 muted | `var(--lmg-text-muted)` |
| `border: 1px solid rgba(255,255,255,0.08)` | `border: 1px solid var(--lmg-panel-border)` |
| 暗色 hover `rgba(255,255,255,0.06)` | `var(--lmg-hover-bg)` |
| `backdrop-filter: blur(*)` 深色叠层 | 保留 blur 但底色换 (`var(--lmg-panel-backdrop)`) |

⚠ **不要替换 marker / status dot 的语义色** (例如 `#06b6d4`, `#10b981`, `#ef4444` 等业务色保留)。

- [ ] **Step 3: 手动 Edit 逐处替换**

不要用 sed 全替, IndoorViewEmbedded 2306 行内嵌大量字符串/逻辑/CSS, sed 全替可能误伤。用 Read + Edit 逐节做:

a) `.indoor-screen` 根元素 (template 第 15 行附近): 改 background
b) `.bg-map` + `.bg-overlay`: 浅化
c) 左栏 `.indoor-left`, `.left-header`, `.left-section`, `.indoor-search`: 换 panel/border/text token
d) 区域树 `.area-item`, `.area-tree`: 换 hover/active token
e) 业态 chip `.use-chip`, `.use-chip-bar`: 换底/边
f) 楼层列表 `.floor-item`, `.fl-num`, `.fl-cell.fl-basis` 等: 换 text/border token
g) 中央 `.indoor-center`, `.floor-stage`, `.floor-orbit`, `.floor-board`: 主要是背景, 浅化
h) 楼栋迷你 `.building-mini-floating`, `.bm-stack`, `.bm-floor`: 换 panel/border
i) 跨层 popover `.cf-popover`, `.cf-pop-head`, `.cf-pop-item`: 换 panel/text
j) 右栏 `.indoor-right`, `.right-tabs`, `.right-tab`, `.right-table`: 换 panel/border/text
k) `.center-state`, `.placeholder-hint`: 换 muted text
l) marker / cluster / cf-badge 等业务色 **保留**

每个区域改完做一次 grep 确认:
```bash
grep -nE 'rgba\(15, ?20, ?36|rgba\(11, ?15, ?30' "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/IndoorViewEmbedded.vue" | head -10
```
直到 grep 输出为 0 行 (或剩下的都是有意保留的)。

- [ ] **Step 4: scp + build**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/IndoorViewEmbedded.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/IndoorViewEmbedded.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -15"
```
Expected: build pass

- [ ] **Step 5: 等用户截图验证浅色化**

报告: "S2.5 浅色化完成。请双击区域进入 indoor, 检查:
1. 整体底色已浅 (跟 outdoor AMap 浅底一致)
2. 文字可读 (深字)
3. marker / status dot 颜色不变 (业务色保留)
4. 左/右/楼栋迷你/跨层 popover 样式协调"

---

### Task S2.6: IndoorViewEmbedded 浮窗化 — 关闭其原三栏布局, 拆为浮窗

**Files:**
- Modify: `frontend/src/views/location-map/IndoorViewEmbedded.vue`

- [ ] **Step 1: 加 props.floatingLayout (defaults true 当 embedded=true)**

```js
const props = defineProps({
  // ... 已有 projectId, initialAreaId, initialFloorId, focusDeviceId, embedded
  floatingLayout: { type: Boolean, default: true },  // Sprint 2: 浮窗模式 (实时定位入口默认 true)
})
```

- [ ] **Step 2: template 加 wrapper class**

```vue
<template>
  <div class="indoor-screen" :class="{ 'indoor-floating': floatingLayout }">
    <!-- ... 原内容 -->
  </div>
</template>
```

- [ ] **Step 3: style 段加 floating 浮窗化 override**

在文件末尾 `<style scoped>` (或 non-scoped 视情况) 追加 (覆盖原三栏 grid):

```css
/* Sprint 2: 浮窗模式 — 左右栏 absolute 浮在中央楼层图之上 */
.indoor-screen.indoor-floating {
  display: block;  /* 取消 grid 三栏 */
  position: relative;
}
.indoor-screen.indoor-floating .indoor-body {
  display: block;
  position: absolute;
  inset: 0;
}
.indoor-screen.indoor-floating .indoor-center {
  position: absolute;
  inset: 0;
  /* 楼层图占满 */
}
.indoor-screen.indoor-floating .indoor-left {
  position: absolute;
  top: 72px;                /* 避开 ModeCapsule */
  left: 16px;
  bottom: 16px;
  width: 280px;
  /* 玻璃化 (跟 lmg-panel 一致) */
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  z-index: 50;
  overflow-y: auto;
}
.indoor-screen.indoor-floating .indoor-right {
  position: absolute;
  top: 72px;
  right: 16px;
  bottom: 16px;
  width: 320px;
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  z-index: 60;
  overflow-y: auto;
}
/* 退出按钮: floating 模式下挪到右上角 (避开 OverviewPanel) */
.indoor-screen.indoor-floating .lh-exit {
  position: absolute;
  top: 72px;          /* OverviewPanel 高度 + margin */
  right: 340px;       /* OverviewPanel width + gap */
  z-index: 70;
}
```

注意: 这些覆盖跟 S2.5 浅色化要联合调试; 可能某些原栏的边界 `border` / `padding` 需要在 floating 下重写。如果运行后某栏内部样式仍有深色残留 / 布局错乱, 加 selector 覆盖。

- [ ] **Step 4: scp + build + grep**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/IndoorViewEmbedded.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/IndoorViewEmbedded.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -15"
ssh root@192.168.2.69 "grep -o 'indoor-floating' /root/Netflex_claude/Netflex/frontend/dist/assets/*.css | head -3"
```
Expected: build pass, grep 命中

- [ ] **Step 5: RealtimePositioning 传 floatingLayout=true**

修改 `RealtimePositioning.vue` 里 `<IndoorViewEmbedded>` 标签:
```vue
<IndoorViewEmbedded
  :project-id="projectId"
  :initial-area-id="selectedAreaId"
  :initial-floor-id="currentFloorId"
  :embedded="true"
  :floating-layout="true"  ← 新增
  @exit="onIndoorViewExit"
/>
```

scp RealtimePositioning.vue + build。

- [ ] **Step 6: RealtimePositioning 加 indoorContext computed + 传给 OverviewPanel**

S2.5 浅色化后, indoor 模式下 OverviewPanel 应显示"区域名 · 楼层名" + indoor stats (Spec §6.3)。先填 area/floor 名称, areaStats 暂留 null (后续 sprint 接 areaStats API)。

在 RealtimePositioning.vue script 加:

```js
const indoorContext = computed(() => {
  if (mode.value !== 'indoor') return null
  const area = areas.value.find(a => a.id === selectedAreaId.value)
  // 当前楼层从 IndoorViewEmbedded 透传困难, 暂用 currentFloorId.value 反查
  let floorLabel = ''
  if (currentFloorId.value && area) {
    // 注意: areas.value 是 RealtimePositioning 拉的简化版, 没 floors 字段
    // 若需要 label, 可通过 expose 从 baseRef 拿 _cachedAreas, 或额外 API
    floorLabel = `F${currentFloorId.value}`  // 占位, S3 之后补真名
  }
  return {
    areaName: area?.name || '',
    floorLabel,
    areaStats: null,
  }
})
```

template `<OverviewPanel>` 加 prop:
```vue
<OverviewPanel
  :mode="mode"
  :outdoor-stats="projectStats"
  :indoor-context="indoorContext"
  :live="liveOn"
  @fly-to-area="flyToArea"
/>
```

- [ ] **Step 7: scp RealtimePositioning + build**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/RealtimePositioning.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -10"
```

- [ ] **Step 8: 等用户截图验证 indoor 浮窗化**

报告: "S2.6 浮窗化完成。进入 indoor:
1. 中央楼层图占满视口
2. 左栏 (区域/楼层) 浮在左侧, 玻璃质感
3. 右栏 (人员/设备 tabs) 浮在右侧, 玻璃质感
4. 退出按钮可点击且不被遮挡
5. 右上 OverviewPanel 标题显示 '{区域名} · {楼层名}'"

---

### Task S2.7: FloorRibbon 组件 (左侧楼层条独立浮窗)

**Files:**
- Create: `frontend/src/views/location-map/components/FloorRibbon.vue`

⏸ S2 阶段可选 — 若 S2.6 indoor-left 浮窗已能满足楼层切换, FloorRibbon 推迟到 S4。本 task 标记为可选 placeholder。

- [ ] **Step 1: 评估是否真的需要单独 FloorRibbon**

读 IndoorViewEmbedded.vue 左栏的楼层列表样式, 如果浮窗化后已经清晰, 跳过本 task; 否则按 Spec §13.3 写组件。

- [ ] **Step 2 (若需要写)**:

略 — 按 Spec §13.3 模板, 跟 OverviewPanel 类似结构。本 plan 不展开具体代码, 真正实施时基于 S2.6 反馈再补。

---

### Task S2.8: S2 总结 + 用户验收

- [ ] **Step 1: 完整 UX 流走查**

按 Spec §17 验收第 6 条逐项手测:
- 进入 indoor cinematic
- 切楼层 (在 indoor-left 楼层列表点不同楼)
- 跨层关联 popover (点 ↕N 角标)
- 退出 indoor cinematic

- [ ] **Step 2: 等用户确认 S2 通过**

报告 S2 整体效果, 列已知遗留 (待 S3 补的部分)。

---

# Sprint 3 · 内容升级 (设备列表/抽屉/跟踪条/工具栏/Tooltip) (1 周, ~10 tasks)

**S3 Goal:** 把 S1/S2 留的"旧组件套玻璃外壳"全部换成新组件 — 设备列表加分组+视图模式+滤镜 popover; 抽屉信息分区重排; 加跟踪条; 加地图工具栏; Tooltip 富化。

### Task S3.1: TrackingChipBar (左下跟踪芯片条)

**Files:**
- Create: `frontend/src/views/location-map/components/TrackingChipBar.vue`

- [ ] **Step 1: 写组件 (Spec §9)**

```vue
<!--
  TrackingChipBar.vue — 沉浸式左下跟踪芯片条 (Spec §9)
  Sprint 3 (2026-05-28)
  永久可见: 有跟踪显 chips, 无跟踪显 "未跟踪..." 提示

  Props:
    devices: Array<DeviceWithPosition>  — 来自 父组件的 trackedDevices computed
    primaryId: number | null
  Emits:
    set-primary (id)
    untrack (id)
    open-list ()  — 打开左侧列表 (focus 搜索)
-->
<template>
  <div class="tracking-bar lmg-panel lmg-z-tracking">
    <span class="tb-counter">ⓘ 跟踪 {{ devices.length }}/5</span>
    <span class="tb-divider"></span>

    <template v-if="devices.length > 0">
      <button
        v-for="d in devices"
        :key="d.device_id"
        class="tb-chip"
        :class="[
          { 'is-primary': d.device_id === primaryId },
          `is-${d._status || 'online'}`,
        ]"
        :title="`单击设为主目标, Ctrl+单击取消跟踪`"
        @click.stop="onChipClick($event, d)"
        @contextmenu.prevent="onChipContext($event, d)"
      >
        <span class="tb-chip-dot" :class="`is-${d._status || 'online'}`"></span>
        <span class="tb-chip-name">{{ d.name }}</span>
        <span v-if="d.device_id === primaryId" class="tb-chip-star">★</span>
      </button>
    </template>
    <template v-else>
      <span class="tb-empty">未跟踪任何设备</span>
    </template>

    <button class="tb-add" @click="$emit('open-list')" title="打开设备列表">＋</button>
  </div>
</template>

<script setup>
defineProps({
  devices: { type: Array, default: () => [] },
  primaryId: { type: Number, default: null },
})

const emit = defineEmits(['set-primary', 'untrack', 'open-list'])

function onChipClick(ev, d) {
  if (ev.ctrlKey || ev.metaKey) {
    emit('untrack', d.device_id)
  } else {
    emit('set-primary', d.device_id)
  }
}
function onChipContext(_ev, d) {
  // 简化版: 直接 emit set-primary; 完整 mini menu 留待后续 polish
  emit('set-primary', d.device_id)
}
</script>

<style scoped>
.tracking-bar {
  position: absolute;
  left: 16px;
  bottom: 16px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 0 14px;
  font-size: 12px;
  max-width: calc(100vw - 32px - 280px);  /* 避免跟右下工具栏重叠 */
  overflow-x: auto;
  white-space: nowrap;
}

.tb-counter { color: var(--lmg-text-secondary); flex-shrink: 0; }
.tb-divider {
  width: 1px;
  height: 16px;
  background: rgba(0,0,0,0.08);
  flex-shrink: 0;
}

.tb-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border: 1px solid rgba(0,0,0,0.08);
  background: rgba(255,255,255,0.6);
  border-radius: 14px;
  font-size: 12px;
  cursor: pointer;
  color: var(--lmg-text-primary);
  flex-shrink: 0;
  transition: background 0.12s, color 0.12s;
}
.tb-chip:hover { background: var(--lmg-hover-bg); }
.tb-chip.is-primary {
  background: var(--lmg-accent);
  color: var(--lmg-text-on-accent);
  border-color: var(--lmg-accent);
}
.tb-chip.is-alarm {
  background: var(--lmg-status-alarm);
  color: var(--lmg-text-on-accent);
  border-color: var(--lmg-status-alarm);
  animation: tb-pulse 1.2s infinite;
}
.tb-chip.is-offline { opacity: 0.5; }

.tb-chip-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}
.tb-chip-dot.is-online  { background: var(--lmg-status-online); }
.tb-chip-dot.is-alarm   { background: var(--lmg-text-on-accent); }
.tb-chip-dot.is-offline { background: var(--lmg-status-offline); }
.tb-chip.is-primary .tb-chip-dot { background: var(--lmg-text-on-accent); }

.tb-chip-star { color: #facc15; font-size: 11px; }

.tb-empty { color: var(--lmg-text-muted); font-size: 12px; }

.tb-add {
  width: 28px;
  height: 28px;
  border: 0;
  background: var(--lmg-accent-soft);
  color: var(--lmg-accent-strong);
  border-radius: 50%;
  cursor: pointer;
  font-size: 16px;
  line-height: 1;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.tb-add:hover { background: var(--lmg-active-bg); }

@keyframes tb-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239,68,68,0.5); }
  50%      { box-shadow: 0 0 0 6px rgba(239,68,68,0); }
}
</style>
```

- [ ] **Step 2: scp**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/TrackingChipBar.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/TrackingChipBar.vue
```

- [ ] **Step 3: RealtimePositioning import + 接入**

修改 `RealtimePositioning.vue`:

import:
```js
import TrackingChipBar from './components/TrackingChipBar.vue'
```

template (在 outdoor 模式的 `<div class="realtime__map-wrap--immersive">` 内部, 跟其他浮窗并列):
```vue
<TrackingChipBar
  :devices="trackedDevices"
  :primary-id="tracking.primaryId"
  @set-primary="onSetPrimary"
  @untrack="onUntrack"
  @open-list="onOpenList"
/>
```

script 加 handlers:
```js
function onSetPrimary(id) {
  // tracking store 应有 setPrimary 方法; 若无则用 untrack + track 顺序模拟
  if (typeof tracking.setPrimary === 'function') {
    tracking.setPrimary(id)
  } else {
    // 兜底: untrack 再 track, 使其变 primary (依赖 store 实现)
    tracking.untrack(id)
    tracking.track(id)
  }
  drawerOpen.value = true
  drawerActiveId.value = id
  // map flyTo
  const pos = positions.value[id]
  if (mode.value === 'outdoor' && pos?.outdoor && map.value) {
    map.value.panTo([pos.outdoor.lng, pos.outdoor.lat])
  }
}
function onOpenList() {
  listCollapsed.value = false
  // 后续可加: 让搜索框 autoFocus, 通过 ref
}
```

⚠ 实际执行时先 grep `tracking` store 看是否真有 `setPrimary` 方法:
```bash
grep -n "setPrimary\\|primaryId" "d:/ETC_project/Netflex_claude_ni/frontend/src/stores/tracking.js"
```
如有, 直接调; 如无, 兜底实现或 store 加 method (改 store 文件)。

- [ ] **Step 4: scp + build**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/RealtimePositioning.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -10"
ssh root@192.168.2.69 "grep -o 'tracking-bar\\|tb-chip' /root/Netflex_claude/Netflex/frontend/dist/assets/*.css | head -3"
```

- [ ] **Step 5: 等用户截图验证**

---

### Task S3.2: MapToolbar (右下地图工具栏)

**Files:**
- Create: `frontend/src/views/location-map/components/MapToolbar.vue`

- [ ] **Step 1: 写组件 (Spec §10, 简化 v1 — 5 个 icon + zoom 数值, 图层 popover 留 placeholder)**

```vue
<!--
  MapToolbar.vue — 沉浸式右下地图工具栏 (Spec §10)
  Sprint 3 (2026-05-28)
  v1: 复位/跟随/图层 placeholder/测距 placeholder/全屏 + zoom 数值
  v2 (S4 polish): 图层 popover + 测距 AMap.MouseTool 接入

  Props:
    mode: 'outdoor' | 'indoor'
    zoomLevel: number | null
    canFollow: boolean   — 是否有主目标
  Emits:
    reset-view ()
    follow-primary ()
    toggle-fullscreen ()
    open-layers ()
    open-ruler ()
-->
<template>
  <div class="map-toolbar lmg-panel lmg-z-toolbar">
    <button class="mt-btn" @click="$emit('reset-view')" title="复位视图">
      <span class="mt-icon">⟲</span><span class="mt-lbl">复位</span>
    </button>
    <button
      class="mt-btn"
      :disabled="!canFollow"
      @click="$emit('follow-primary')"
      title="跟随主目标"
    >
      <span class="mt-icon">⌖</span><span class="mt-lbl">跟随</span>
    </button>
    <button class="mt-btn" @click="$emit('open-layers')" title="图层 (v1 占位)">
      <span class="mt-icon">┃</span><span class="mt-lbl">图层</span>
    </button>
    <button class="mt-btn" @click="$emit('open-ruler')" title="测距 (v1 占位)">
      <span class="mt-icon">📏</span><span class="mt-lbl">测距</span>
    </button>
    <button class="mt-btn" @click="$emit('toggle-fullscreen')" title="全屏">
      <span class="mt-icon">⛶</span>
    </button>
    <div class="mt-meta">{{ Math.round((zoomLevel || 0)) }}</div>
  </div>
</template>

<script setup>
defineProps({
  mode: { type: String, default: 'outdoor' },
  zoomLevel: { type: Number, default: null },
  canFollow: { type: Boolean, default: false },
})
defineEmits(['reset-view', 'follow-primary', 'toggle-fullscreen', 'open-layers', 'open-ruler'])
</script>

<style scoped>
.map-toolbar {
  position: absolute;
  right: 16px;
  bottom: 16px;
  height: 40px;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 0 8px;
  font-size: 12px;
  color: var(--lmg-text-primary);
}

.mt-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  border: 0;
  background: transparent;
  border-radius: 6px;
  cursor: pointer;
  color: var(--lmg-text-secondary);
  font-size: 12px;
  transition: background 0.12s, color 0.12s;
}
.mt-btn:hover:not(:disabled) {
  background: var(--lmg-hover-bg);
  color: var(--lmg-text-primary);
}
.mt-btn:disabled { opacity: 0.4; cursor: not-allowed; }

.mt-icon { font-size: 14px; }
.mt-lbl  { font-size: 11px; }

.mt-meta {
  padding: 0 8px;
  border-left: 1px solid rgba(0,0,0,0.08);
  margin-left: 4px;
  color: var(--lmg-text-muted);
  font-variant-numeric: tabular-nums;
}
</style>
```

- [ ] **Step 2: scp + RealtimePositioning 接入**

import + template (在浮窗组内部):
```vue
<MapToolbar
  :mode="mode"
  :zoom-level="currentZoom"
  :can-follow="tracking.tracked.length > 0"
  @reset-view="onResetView"
  @follow-primary="onFollowPrimary"
  @toggle-fullscreen="onToggleFullscreen"
  @open-layers="() => { /* TODO S4 */ }"
  @open-ruler="() => { /* TODO S4 */ }"
/>
```

script handlers:
```js
const currentZoom = ref(null)
// 在 onMapReady 末尾追加监听:
//   mapInst.on('zoomchange', () => { currentZoom.value = mapInst.getZoom() })
//   currentZoom.value = mapInst.getZoom()

function onResetView() {
  if (mode.value === 'outdoor') {
    baseRef.value?.getMapInstance?.() && fitAllAreas()  // fitMapToAreas 是 LocationMapBase 内部, 这里我们用 setFitView via marker
    // 简化: 直接调 setFitView 不到所有 area; 实际可让 LocationMapBase 暴露 fitMapToAreas
  } else {
    // indoor: 触发 IndoorViewEmbedded 的 resetView (需 expose)
  }
}
function onFollowPrimary() {
  followPrimary()
  if (tracking.tracked.length >= 2) fitAllTracked()
}
function onToggleFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen()
  else document.documentElement.requestFullscreen()
}
```

⚠ 实际可能需要给 LocationMapBase 添加 expose `fitMapToAreas()` (现状只是内部函数)。task 实施时按需补:

```js
// LocationMapBase script
defineExpose({
  // ... 已有
  fitMapToAreas,  // S3.2 新增
})
```

- [ ] **Step 3: scp + build + grep + 用户验证**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/MapToolbar.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/MapToolbar.vue
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/RealtimePositioning.vue
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -10"
ssh root@192.168.2.69 "grep -o 'map-toolbar\\|mt-btn' /root/Netflex_claude/Netflex/frontend/dist/assets/*.css | head -3"
```

---

### Task S3.3: DeviceMarkerTooltip 富化 + 钉位

**Files:**
- Modify: `frontend/src/views/location-map/components/DeviceMarkerTooltip.vue`
- Modify: `frontend/src/views/location-map/components/LocationMapBase.vue` (hover 传 marker 屏幕坐标)
- Modify: `frontend/src/views/location-map/RealtimePositioning.vue` (hover handler 改)

- [ ] **Step 1: 改 DeviceMarkerTooltip.vue 全量**

```vue
<!--
  DeviceMarkerTooltip.vue — hover marker 富 tooltip (Spec §12)
  Sprint 3 (2026-05-28): 升级 — 钉位 marker 上方, 富信息 (类型/位置/楼层/电量/信号)

  Props:
    device: Object | null    (含 _position / _status / battery_percent / signal_strength)
    pinPosition: { x:number, y:number } | null
       — marker 在 viewport 的屏幕坐标 (取代旧 mouse-follow position)
    status: 'online' | 'alarm' | 'offline'
    isPrimary: boolean
-->
<template>
  <transition name="tooltip-fade">
    <div
      v-if="device"
      class="marker-tooltip lmg-panel lmg-z-tooltip"
      :style="style"
    >
      <div class="mt-head">
        <span class="mt-name">{{ device.name }}</span>
        <span v-if="isPrimary" class="mt-badge mt-badge--primary">★主目标</span>
      </div>
      <div class="mt-row">
        <span class="mt-key">类型</span>
        <span class="mt-val">{{ device.product_type_name || '-' }}</span>
      </div>
      <div class="mt-row">
        <span class="mt-key">状态</span>
        <span :class="`mt-val mt-status mt-status--${status}`">{{ statusLabel }}</span>
      </div>
      <div class="mt-row" v-if="device._position">
        <span class="mt-key">位置</span>
        <span class="mt-val mt-pos">{{ posText }}</span>
      </div>
      <div class="mt-row mt-bars" v-if="device.battery_percent != null || device.signal_strength != null">
        <div class="mt-bar" v-if="device.battery_percent != null">
          <span class="mt-bar-lbl">电量 {{ device.battery_percent }}%</span>
          <div class="mt-bar-track"><div class="mt-bar-fill" :style="{ width: device.battery_percent + '%' }"></div></div>
        </div>
        <div class="mt-bar" v-if="device.signal_strength != null">
          <span class="mt-bar-lbl">信号</span>
          <div class="mt-bar-track"><div class="mt-bar-fill mt-bar-fill--info" :style="{ width: (device.signal_strength * 100) + '%' }"></div></div>
        </div>
      </div>
    </div>
  </transition>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  device: { type: Object, default: null },
  pinPosition: { type: Object, default: null },
  status: { type: String, default: 'online' },
  isPrimary: { type: Boolean, default: false },
})

const STATUS_LABEL = { online: '在线', alarm: '告警', offline: '离线' }
const statusLabel = computed(() => STATUS_LABEL[props.status] || props.status)

const style = computed(() => {
  if (!props.pinPosition) return { display: 'none' }
  // 钉 marker 上方: marker 高度 ~36px (含 offset), tooltip 在 marker 上方 12px gap
  return {
    left: `${props.pinPosition.x}px`,
    top: `${props.pinPosition.y - 48}px`,
    transform: 'translate(-50%, -100%)',
  }
})

const posText = computed(() => {
  const p = props.device?._position
  if (!p) return '-'
  if (p.mode === 'outdoor' && p.outdoor) {
    return `${p.outdoor.lng.toFixed(5)}, ${p.outdoor.lat.toFixed(5)}`
  }
  if (p.mode === 'indoor' && p.indoor) {
    const xy = `(${p.indoor.x?.toFixed(1)}, ${p.indoor.y?.toFixed(1)})m`
    return `${p.indoor.area_name || ''} ${p.indoor.floor_label || ''} ${xy}`.trim()
  }
  return '-'
})
</script>

<style scoped>
.marker-tooltip {
  position: fixed;
  min-width: 220px;
  max-width: 280px;
  padding: 10px 12px;
  font-size: 12px;
  color: var(--lmg-text-primary);
  pointer-events: none;
}

.mt-head {
  display: flex;
  align-items: center;
  gap: 6px;
  padding-bottom: 6px;
  border-bottom: 1px solid rgba(0,0,0,0.06);
  margin-bottom: 6px;
}
.mt-name { font-weight: 600; flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mt-badge {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 8px;
}
.mt-badge--primary { background: var(--lmg-accent); color: var(--lmg-text-on-accent); }

.mt-row {
  display: flex;
  gap: 8px;
  padding: 2px 0;
  font-size: 11px;
}
.mt-key { width: 36px; color: var(--lmg-text-muted); flex-shrink: 0; }
.mt-val { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mt-pos { font-family: var(--font-mono, monospace); font-size: 11px; }

.mt-status--online  { color: var(--lmg-status-online); }
.mt-status--alarm   { color: var(--lmg-status-alarm); font-weight: 600; }
.mt-status--offline { color: var(--lmg-status-offline); }

.mt-bars {
  flex-direction: column;
  gap: 4px;
  border-top: 1px solid rgba(0,0,0,0.06);
  margin-top: 4px;
  padding-top: 4px;
}
.mt-bar { display: flex; flex-direction: column; gap: 2px; }
.mt-bar-lbl { font-size: 10px; color: var(--lmg-text-muted); }
.mt-bar-track { height: 4px; background: rgba(0,0,0,0.06); border-radius: 2px; overflow: hidden; }
.mt-bar-fill { height: 100%; background: var(--lmg-status-online); transition: width 0.2s; }
.mt-bar-fill--info { background: var(--lmg-accent); }

.tooltip-fade-enter-active, .tooltip-fade-leave-active { transition: opacity 0.15s; }
.tooltip-fade-enter-from, .tooltip-fade-leave-to { opacity: 0; }
</style>
```

- [ ] **Step 2: 改 RealtimePositioning hover handler**

现状 marker 的 mouseenter 直接拿 `ev.clientX / clientY` 当 hoverPosition (跟随鼠标)。新方案: 钉到 marker 屏幕坐标。

在 RealtimePositioning.vue 找:
```js
el.addEventListener('mouseenter', (ev) => {
  hoverDevice.value = d
  hoverPosition.value = { x: ev.clientX, y: ev.clientY }
})
```

改成:
```js
el.addEventListener('mouseenter', () => {
  hoverDevice.value = d
  // 钉 marker 屏幕坐标 (Spec §12.3)
  if (map.value && d._position?.outdoor) {
    const pixel = map.value.lngLatToContainer(
      new window.AMap.LngLat(d._position.outdoor.lng, d._position.outdoor.lat)
    )
    // pixel 是相对 mapContainer 的; tooltip position:fixed 需 viewport 绝对
    const mapEl = baseRef.value?.getMapContainer?.()
    if (mapEl && pixel) {
      const rect = mapEl.getBoundingClientRect()
      hoverPosition.value = { x: rect.left + pixel.x, y: rect.top + pixel.y }
    }
  }
})
```

template 里 `<DeviceMarkerTooltip>` 把 `position` 改成 `pin-position`:

```vue
<DeviceMarkerTooltip
  :device="hoverDevice"
  :pin-position="hoverPosition"
  :status="hoverDevice?._status || 'online'"
  :is-primary="hoverDevice && tracking.isPrimary(hoverDevice.device_id)"
/>
```

- [ ] **Step 3: scp 3 文件 + build**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/DeviceMarkerTooltip.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/DeviceMarkerTooltip.vue
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/RealtimePositioning.vue
# LocationMapBase 在 S2.2 已加 getMapContainer expose, 若漏请补
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -10"
```

- [ ] **Step 4: 用户截图验证**

报告: "S3.3 tooltip 富化完成。hover marker 应看到: 名称 / 类型 / 状态 / 位置 / 电量 / 信号 多行 tooltip, 钉在 marker 上方而非跟随鼠标"

---

### Task S3.4: DeviceDetailDrawer 重排 (信息分区)

**Files:**
- Modify: `frontend/src/views/location-map/components/DeviceDetailDrawer.vue`

⚠ 这是已存在文件大改 (~330 行 → 重排 template + 调 style)。本 task 只列改动要点 + 关键 template diff, 不重写全文 (engineer 按要点改)。

- [ ] **Step 1: 读现状文件 (见 §8 spec)**

- [ ] **Step 2: 替换 template (.drawer__body 部分)**

按 Spec §8.1 布局重排, 关键变化:

1. 主操作区移到字段前面 (而非底部), 改成 互斥大按钮:
```vue
<!-- 主操作区 (Sprint 3) -->
<div class="drawer__main-action">
  <button
    v-if="!isTracked"
    class="action-btn action-btn--primary"
    @click="$emit('track', activeDevice.device_id)"
  >⊕ 开始跟踪</button>
  <template v-else>
    <button
      class="action-btn"
      :class="{ 'action-btn--primary': !isPrimary }"
      :disabled="isPrimary"
      @click="$emit('set-primary', activeDevice.device_id)"
    >⊕ {{ isPrimary ? '主目标' : '设为主目标' }}</button>
    <button class="action-btn action-btn--ghost" @click="$emit('untrack', activeDevice.device_id)">✗ 取消跟踪</button>
  </template>
</div>
```

(注: 增加 `set-primary` emit, 父组件需绑定 → 调 `onSetPrimary`)

2. 关键指标分区 (状态/位置/电量/信号):
```vue
<div class="drawer__key-section">
  <!-- 状态 / 位置 / 电量 / 信号 4-5 行 (现状已有, 改容器 class) -->
  ...
</div>
```

3. 详细字段折叠:
```vue
<details class="drawer__more">
  <summary>详细字段</summary>
  <!-- 类型 / 系统 / 网关 / 注册时间 ... -->
</details>
```

4. 信号单位从 0-1 改 dBm:
```vue
<small>{{ formatDbm(activeDevice.signal_strength) }}</small>
```
加 `function formatDbm(v) { if (v == null) return '-'; const dbm = Math.round(-100 + v * 70); return `${dbm}dBm` }` (若后端真返回 dBm 就直接显示)。

5. 多目标 tabs 溢出处理 (5 个内不溢, ≥6 显示 ▾ popover):
```vue
<div class="drawer__tabs">
  <button v-for="d in visibleTabDevices" :key="d.device_id" ...></button>
  <button v-if="overflowDevices.length" class="drawer__tab-more">+{{ overflowDevices.length }} ▾</button>
</div>
```

5 个内不溢余直接显; ≥6 时前 4 显 + 1 个 "+N ▾" popover, popover 内列剩余设备。简化: 跟踪上限 5, 实际不会溢出, ▾ 留 placeholder。

- [ ] **Step 3: 改 style (加新 class CSS, Spec §8.1)**

略 — engineer 按要点写。底色仍跟现状一致, 只需补 `.drawer__main-action`, `.drawer__key-section`, `.drawer__more` 等新 class CSS。

- [ ] **Step 4: 父组件 RealtimePositioning 绑定 set-primary**

```vue
<DeviceDetailDrawer
  ...
  @set-primary="onSetPrimary"
  ...
/>
```

- [ ] **Step 5: scp + build + 用户验证**

---

### Task S3.5: DeviceListPanel 分组+视图+滤镜 popover+收起态

**Files:**
- Create: `frontend/src/views/location-map/components/FilterPopover.vue`
- Modify: `frontend/src/views/location-map/components/DeviceListPanel.vue`

⚠ 大改, 本 task 仅列要点。

- [ ] **Step 1: 写 FilterPopover.vue (Spec §7.3 (C))**

略 — 标准 popover 组件, props: `:items`, `:selected`, `@select`, `@close`; 4 个 chip 群 (类型/状态/系统/区域) 共用。

- [ ] **Step 2: 改 DeviceListPanel 加分组+视图**

按 Spec §7.3 (A)(B)(D) 实现:
- 加 `groupBy` ref 持久化 localStorage 'lmg.list.groupBy'
- 加 `viewMode` ref 持久化 localStorage 'lmg.list.viewMode'
- 加 grouped computed (按 area_id / floor / type / system 聚合)
- template 嵌套 v-for: 外层 `<div class="dlp-group">` 显示 group header (折叠展开), 内层原 device list
- 卡片模式行高 56px, 内容多 1 行 (位置 + 电量 + 信号 mini bar)
- 收起态 36px 竖条 (Spec §7.2): 显示 "≡5" + 已跟踪头像 stack
- chip filter `<details>` 改成 chip 按钮一排, 点击 popover

- [ ] **Step 3: 父组件 RealtimePositioning 收起态默认改 true (Spec §2.2)**

```js
const listCollapsed = ref(true)  // S3: 默认收起 (Spec §2.2)
```

- [ ] **Step 4: scp + build + 用户验证**

---

### Task S3.6: S3 总结 + 用户验收

- [ ] **Step 1: 走查 Spec §17 验收 6 项 UX 流**
- [ ] **Step 2: 等用户确认 S3 通过**

---

# Sprint 4 · Marker 5 档 + 收尾 (0.5-1 周, ~5 tasks)

**S4 Goal:** Marker 视觉 5 档明确化; 性能 & 兼容性收尾; 清理过时文件 (ModeSwitcher / OutdoorStatsPanel)。

### Task S4.1: Marker L1-L5 视觉档实现

**Files:**
- Modify: `frontend/src/views/location-map/realtime/markerRenderer.js`
- Modify: `frontend/src/views/location-map/realtime/markerRenderer.css`

- [ ] **Step 1: 改 markerRenderer.js**

`createMarkerEl({ device, status, selected, isPrimary, stale })` 内的 root el class:

```js
function _computeLevel({ status, selected, isPrimary, stale }) {
  if (status === 'alarm') return 'L4'
  if (stale || status === 'offline') return 'L5'
  if (isPrimary) return 'L3'
  if (selected) return 'L2'
  return 'L1'
}
// el.className = `rt-marker rt-marker--${level}` (取代现有简单 class)
```

同步改 `updateMarkerEl` 在状态变化时 toggle class:
```js
function updateMarkerEl(el, { status, selected, isPrimary, stale }) {
  const level = _computeLevel({ status, selected, isPrimary, stale })
  el.classList.remove('rt-marker--L1', 'rt-marker--L2', 'rt-marker--L3', 'rt-marker--L4', 'rt-marker--L5')
  el.classList.add(`rt-marker--${level}`)
}
```

- [ ] **Step 2: 改 markerRenderer.css**

按 Spec §11.2 加 5 档 CSS:

```css
/* Sprint 4 (2026-05-28): Marker 视觉 5 档 (Spec §11) */

.rt-marker--L1 { /* 普通在线: 现状, 无加成 */ }

.rt-marker--L2 {
  /* 跟踪中: cyan ring 2px */
  outline: 2px solid var(--lmg-accent-ring);
  outline-offset: 2px;
  border-radius: 50%;
}

.rt-marker--L3 {
  /* 主目标: ring + pulse + scale */
  outline: 2px solid var(--lmg-accent);
  outline-offset: 2px;
  border-radius: 50%;
  transform: scale(1.15);
  animation: rt-marker-pulse 1.5s ease-in-out infinite;
  z-index: 200;
}

.rt-marker--L4 {
  /* 告警: red pulse + 抖动 */
  outline: 2px solid var(--lmg-status-alarm);
  outline-offset: 2px;
  border-radius: 50%;
  animation: rt-marker-shake 0.5s ease-in-out infinite;
  z-index: 150;
}

.rt-marker--L5 {
  /* 离线/stale: 灰度 + 虚线 ring */
  filter: grayscale(0.6) opacity(0.5);
  outline: 1px dashed var(--lmg-status-offline);
  outline-offset: 2px;
  border-radius: 50%;
}

@keyframes rt-marker-pulse {
  0%, 100% { box-shadow: 0 0 0 0   rgba(6,182,212,0.5); }
  50%      { box-shadow: 0 0 0 12px rgba(6,182,212,0);   }
}
@keyframes rt-marker-shake {
  0%, 100% { transform: translateX(0); }
  25%      { transform: translateX(-1px); }
  75%      { transform: translateX(1px); }
}
```

- [ ] **Step 3: scp + build + grep + 用户验证**

```bash
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/markerRenderer.js" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/realtime/markerRenderer.js
scp "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/markerRenderer.css" root@192.168.2.69:/root/Netflex_claude/Netflex/frontend/src/views/location-map/realtime/markerRenderer.css
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -10"
ssh root@192.168.2.69 "grep -o 'rt-marker--L3\\|rt-marker-pulse' /root/Netflex_claude/Netflex/frontend/dist/assets/*.css | head -3"
```

- [ ] **Step 4: 用户截图验证** — 5 档区分明显

---

### Task S4.2: 性能测试 + backdrop-filter 兼容降级

- [ ] **Step 1: Chrome DevTools Performance 抓 10s outdoor 空闲**

报告 fps + 主要 cost (尤其 backdrop-filter 是否成瓶颈)

- [ ] **Step 2 (若 fps < 50): 优化策略**

- 减少同时浮窗数 (折叠默认值调整)
- 浮窗 `will-change: backdrop-filter` 增加 GPU 提示
- 极端情况: `@supports not (backdrop-filter)` 已在 S1.1 设了 fallback, 验证移动浏览器走 fallback 时仍能用

- [ ] **Step 3 (可选): mobile / 窄屏适配评估**

抓 768px 宽截图, 列哪些浮窗挤压。若严重, 单独 ticket。

---

### Task S4.3: 图层 popover + 测距 (S3.2 留的 placeholder)

⏸ 优先级低, 视用户反馈决定是否本 Sprint 实现。若实现:

- [ ] **Step 1: 加 LayerPopover.vue** — popover 含 checkbox 开关 (区域多边形/区域标签/marker/cluster/trail/告警脉冲) 各 toggle
- [ ] **Step 2: 加 RulerTool 逻辑** — AMap.MouseTool.rule() outdoor 模式; indoor 模式用 floorWorldToPixel 反推距离
- [ ] **Step 3: scp + build + 用户验证**

---

### Task S4.4: 清理过时文件

- [ ] **Step 1: 确认无任何文件引用旧组件**

```bash
grep -rn "ModeSwitcher\\|OutdoorStatsPanel" "d:/ETC_project/Netflex_claude_ni/frontend/src" 2>&1 | head -10
```
Expected: 无输出 (除了本身定义)

- [ ] **Step 2: 删除文件**

```bash
rm "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/ModeSwitcher.vue"
rm "d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/OutdoorStatsPanel.vue"
ssh root@192.168.2.69 "rm /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/ModeSwitcher.vue /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/OutdoorStatsPanel.vue"
```

- [ ] **Step 3: build verify no broken import**

```bash
ssh root@192.168.2.69 "cd /root/Netflex_claude/Netflex && make deploy 2>&1 | tail -10"
```
Expected: pass

---

### Task S4.5: S4 总结 + 整体验收 + 最终 commit

- [ ] **Step 1: 完整 §17 验收 6 项 UX 流通过**
- [ ] **Step 2: 大屏 `/indoor-screen` 和 `/overview-screen` 截图对比 (Spec §17 第 3 条三方独立验证)**

```bash
# 让用户截图大屏入口对比, Claude 不主动 Playwright
```

- [ ] **Step 3: 历史轨迹 `/location-map/history` 截图对比**

- [ ] **Step 4: 等用户明确说"提交"**

memory `feedback_no_auto_commit`. 然后 commit + 写完整 SERVER_CHANGELOG(3).md 条目 (按 Spec §0 决策摘要 + 4 个 Sprint 工作记)。

---

## Self-Review

### Spec coverage 检查

| Spec § | 覆盖 task |
|--------|----------|
| §0 决策摘要 | 整 plan 各 Sprint 实现 D1-D7 |
| §1 目标原则/不在范围 | plan 工程上下文段强调 |
| §2 视口分区 + z-index 表 | S1.1 (CSS 提供 .lmg-z-*) + S1.5 (template 编排) |
| §3 玻璃主题 token | ✅ S1.1 |
| §4 影院过渡时序 | ✅ S2.1 + S2.4 |
| §5 ModeCapsule | ✅ S1.3 |
| §6 OverviewPanel (含 indoor 内容) | S1.4 (outdoor) + indoor 内容 S2.5 后通过 OverviewPanel prop 传 indoorContext (RealtimePositioning 需补 watch mode 切 stats — 这点 plan 留隐式, 实施时 engineer 注意) ⚠ |
| §7 设备列表 | ✅ S3.5 |
| §8 抽屉重排 | ✅ S3.4 |
| §9 跟踪条 | ✅ S3.1 |
| §10 工具栏 | ✅ S3.2 (v1) + S4.3 (图层/测距 polish) |
| §11 Marker 5 档 | ✅ S4.1 |
| §12 Tooltip 富化 | ✅ S3.3 |
| §13 Indoor 浮窗化 + 浅色 | ✅ S2.5 (浅色) + S2.6 (浮窗化) |
| §14 文件清单 | ✅ plan File Structure 段 |
| §15 Sprint 切片 | ✅ plan 4 Sprint 章节 |
| §16 风险 | 各 task ⚠ 注明; R3 (IndoorViewEmbedded) S2.5 强调手动 Edit |
| §17 验收标准 | S1.6 / S2.8 / S3.6 / S4.5 各阶段验收 + S4.5 最终 §17 走查 |
| §18 后续 (out of scope) | plan 不实现, 仅 plan 末尾标注 |

### 隐含修复:
- §6 OverviewPanel 的 indoor 内容数据流: RealtimePositioning 需要在 mode 切 indoor 时拉 areaStats, 通过 `:indoor-context` prop 传给 OverviewPanel。这点应在 S2.6 task 补一条 step。

修正 S2.6 加 step:

加到 S2.6 Step 末尾:
- [ ] **Step 7: RealtimePositioning 加 indoorContext computed 并传给 OverviewPanel**

```js
const indoorContext = computed(() => {
  if (mode.value !== 'indoor') return null
  const area = areas.value.find(a => a.id === selectedAreaId.value)
  const floor = /* 从 IndoorView state 或 _cachedAreas 找当前楼 */ null
  return {
    areaName: area?.name || '',
    floorLabel: floor?.label || '',
    areaStats: null,  // 后续 sprint 接 areaStats API
  }
})
```
template `<OverviewPanel :indoor-context="indoorContext" />`

### Placeholder 扫描

| 处 | 说明 | 决定 |
|----|------|------|
| S2.7 FloorRibbon | "评估是否真的需要" — 不算 placeholder, 是 design decision gate | 保留 |
| S3.4 Step 3 "略" | 详情抽屉 CSS engineer 按要点写 | 接受: 真正 polish 需视觉迭代, 全代码无意义 |
| S3.5 Step 1/2 "略" | DeviceListPanel + FilterPopover 重写 | 接受: 改动大, 列要点足够 |
| S4.3 整 task | 图层 popover + 测距 — "视用户反馈决定是否本 Sprint 实现" | 接受: 优先级低, gating ok |

### Type consistency 检查

- `enterIndoorWithTransition` / `exitIndoorWithTransition` 在 S2.1 定义, S2.4 调用 — 签名一致 ✓
- `setFogOpacity` / `getMapContainer` 在 S2.2 暴露, S2.4 / S3.3 使用 ✓
- `lmg-z-*` z-index class 在 S1.1 定义, 各组件使用 — 但 LayerPopover (S4.3) 用 `lmg-z-popover`, S1.1 已定义 ✓
- `tracking.setPrimary` — S3.1 Step 3 ⚠ 警告: 实际可能不存在, 需 grep 验证 ✓
- `_cachedAreasInternal` — S1.5 Step 4 提到但简化为用 `areas.value`, 没残留 ✓

✅ Self-review 通过, 没有需要返工的关键问题。

---

## 执行注意 (Top 5)

1. **每 Sprint 之间停, 等用户截图反馈** (memory: feedback_no_playwright_global_audit + feedback_no_auto_commit)
2. **scp 后必 build, build 后必 grep bundle 验证** (memory: feedback_deploy_verify + feedback_deploy_verify_port)
3. **改 IndoorViewEmbedded 用手动 Edit 不要 sed** (S2.5 强调, 避免误伤业务色)
4. **共享低层模块改前 grep 全用方** (Spec §13.8 评估表; 本 plan 范围内 markerRenderer 已确认安全, useDeviceClustering / clusterSettings 不动)
5. **commit 仅在用户明确指令** (memory: feedback_no_auto_commit, feedback_changelog_not_solo_commit)
