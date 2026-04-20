# 按角色分化 Dashboard — 贴近老版 NetFlex 工作台

**日期：** 2026-04-11
**背景：** 老版 NetFlex 对 4 种登录角色分别提供不同的首页工作台（BasicConfigWorkbench / ProjectWorkbench / FireControlWatch / EstateWorkbench），进入系统后视觉与信息密度完全不同。新版 `Dashboard.vue` 目前是统一的 4 格统计卡片，与老版差异较大。本文档记录将 Phase 7（Dashboard 告警卡片）扩展为 **按角色分化 Dashboard** 的决策与实施方案。

---

## 1. 角色 → 老版工作台 1:1 映射

| 新角色 | 中文 | 老版 `work_unit_type` | 老版首页文件 | 老版布局核心 |
|---|---|---|---|---|
| `admin` | 管理员 | 0 | `BasicConfigManagement/index` | 基础配置导航面板（项目/角色/账号/产品库） |
| `service` | 服务单位 | 1 | `ProjectModule/ProjectWorkbench/index` (3185 行) | 设备数据分析（ECharts）+ 设备表 + 维修工单 |
| `fire` | 消防单位 | 2 | `FireControlModule/FireControlWatchManagement` | 消防值守 + 录音管理 |
| `operator` | 运营单位 | 3 | `EstateModule/EstateWorkbench/index` (1255 行) | **stat cards + 健康指数环 + 告警趋势柱图 + 项目地图**（左-右分栏） |

登录流程：后端 `auth.user.role` 作为权威来源，前端根据 role 路由到对应 Dashboard 组件。

---

## 2. 技术方案

### 2.1 路由结构

保留 `/dashboard` 路径不变。新增一个 **dispatcher 组件** `views/DashboardRouter.vue`：

```vue
<script setup>
import { computed } from 'vue'
import { useAuthStore } from '../stores/auth'
import DashboardOperator from './DashboardOperator.vue'
import DashboardService  from './DashboardService.vue'
import DashboardAdmin    from './DashboardAdmin.vue'
import DashboardFire     from './DashboardFire.vue'
import Dashboard         from './Dashboard.vue' // 兜底

const auth = useAuthStore()
const component = computed(() => {
  switch (auth.user?.role) {
    case 'operator': return DashboardOperator
    case 'service':  return DashboardService
    case 'admin':    return DashboardAdmin
    case 'fire':     return DashboardFire
    default:         return Dashboard
  }
})
</script>

<template>
  <component :is="component" />
</template>
```

`router/index.js` 把 `/dashboard` 改指向 `DashboardRouter`。

### 2.2 渐进实施

由于 4 个 Dashboard 一次做完工期太大，分 4 个子阶段：

- **Phase 7a — DashboardOperator.vue** (运营单位，贴近 EstateWorkbench)
- **Phase 7b — DashboardService.vue** (服务单位，贴近 ProjectWorkbench 核心)
- **Phase 7c — DashboardAdmin.vue** (管理员，基础配置导航 + 全局摘要)
- **Phase 7d — DashboardFire.vue** (消防单位)

**在未实现的阶段，对应角色登录后走 `DashboardRouter` 的 default 分支，渲染现有 `Dashboard.vue`**，确保不崩。

---

## 3. Phase 7a 详细设计 — DashboardOperator.vue

### 3.1 视觉布局（对齐 EstateWorkbench）

```
┌───────────────────────────────────────────────────────────┐
│  顶部统计条                                                 │
│  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐             │
│  │设备总│ │人员  │ │巡检点│ │今日任│ │未处理│             │
│  │  N   │ │  N   │ │  N   │ │  N   │ │  N   │             │
│  └──────┘ └──────┘ └──────┘ └──────┘ └──────┘             │
├──────────────────────────────┬────────────────────────────┤
│  左列                         │  右列                       │
│                              │                            │
│  ① 健康指数环形图              │  项目地图                   │
│    (纯 CSS conic-gradient)    │  (Leaflet，复用 MapView)    │
│    [正常 / 离线 / 故障 占比]    │  - 设备点位                 │
│                              │  - 告警聚合                 │
│  ② 告警趋势                   │  - 可点击设备查看详情        │
│    [24h] [7d] 切换按钮        │                            │
│    纯 CSS flex 柱状图          │                            │
│                              │                            │
│  ③ 区域列表                   │                            │
│    - 区域名 + 告警数 + 离线数   │                            │
│    - 点击跳 /map?area=X       │                            │
└──────────────────────────────┴────────────────────────────┘
```

### 3.2 数据依赖

| 板块 | 接口 | 备注 |
|---|---|---|
| 顶部 stat cards | `/api/devices` / `/api/personnel` / `/api/patrol/checkpoints` / `/api/patrol/stats` / `/api/alarms/stats` | 复用现有 Dashboard.vue 的逻辑 |
| 健康指数环 | `/api/alarms/stats` 新增 `devices.healthy/offline/alarm` | 后端扩展 |
| 告警趋势 | `/api/alarms/stats` 新增 `trend_24h` (24 个 bucket) / `trend_7d` (7 个 bucket) | 后端扩展 |
| 区域列表 | `/api/areas` + 客户端聚合 | 不需后端改动 |
| 项目地图 | 内嵌 MapView 或提取其核心 | 复用现有 |

### 3.3 后端扩展：`/api/alarms/stats`

当前返回：
```json
{ "pending": 5, "handled": 12, "last_24h": 8 }
```

扩展后：
```json
{
  "pending": 5,
  "handled": 12,
  "last_24h": 8,
  "devices": { "total": 30, "healthy": 20, "offline": 5, "alarm": 5 },
  "trend_24h": [0, 1, 0, 2, ...],   // 24 个 bucket，索引 0 = 当前小时起往前 23 小时
  "trend_7d":  [3, 5, 2, 0, 1, 4, 8] // 7 天
}
```

设备状态判断：
- `alarm`：有未处理告警（`status IN ('pending', 'processing')`）的 device
- `offline`：`last_heartbeat_at` > 5 分钟前
- `healthy`：其余

### 3.4 纯 CSS 健康环实现

避免引入 ECharts，用 `conic-gradient` + 中心文字：

```css
.health-ring {
  width: 180px; height: 180px;
  border-radius: 50%;
  background: conic-gradient(
    var(--success) 0% var(--healthy-pct),
    var(--text-3) var(--healthy-pct) var(--offline-end),
    var(--danger)  var(--offline-end) 100%
  );
}
.health-ring::before {
  content: ''; position: absolute;
  inset: 16px;
  border-radius: 50%;
  background: var(--white);
}
```

CSS 变量 `--healthy-pct` / `--offline-end` 由 Vue 计算注入。

### 3.5 告警趋势柱图（纯 CSS）

```vue
<div class="trend-bars">
  <div
    v-for="(v, i) in buckets"
    :key="i"
    class="bar"
    :style="{ height: (v / maxVal * 100) + '%' }"
    :title="`${v} 条`"
  />
</div>
```

---

## 4. 验收清单

### Phase 7a

- [ ] 后端 `/api/alarms/stats` 新字段返回正确
- [ ] operator 登录后 `/dashboard` 渲染 `DashboardOperator`
- [ ] admin / service / fire 登录后走 fallback（现有 Dashboard.vue），不崩
- [ ] 顶部 5 个 stat cards 数字与后端一致
- [ ] 健康环占比与设备数量一致（手动验证）
- [ ] 趋势柱图 24h/7d 切换正常
- [ ] 区域列表点击跳转 `/map?area=X`
- [ ] 地图能渲染至少一个设备点位

### Phase 7b–7d（待启动时填写）

TBD

---

## 5. 非目标

- **不**复刻老版 ECharts（引入第三方图表库成本太大，与项目"零运行时依赖"原则冲突）
- **不**实现老版语言包 `languagePackage`（新项目中文硬编码）
- **不**做 Phase 7b–7d 的 UI 细节（本文档只落地 7a）
- **不**删除现有 `Dashboard.vue`（作为 fallback 保留）
