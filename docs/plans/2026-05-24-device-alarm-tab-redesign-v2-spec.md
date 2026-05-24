# 设备详情抽屉「告警」tab v2 重设计（v2 修订版）

**日期：** 2026-05-24（晚）
**版本说明：** v2 = 同日上午交付的 v1 之后的二次重设计。v1 用户实际试用后给出 6 项简化要求，本文档据此重做。

---

## 背景与问题

### v1 的痛点（用户使用截图反馈）

1. 顶部 2 卡 stats（当前活跃 / 近 24h 触发次数）信息密度太低，删掉
2. 行内时间窗 segmented `[7d|30d|全部]` 三档冗余，30d 已够大
3. "持续 2d 5h、累计 X 次"紧凑摘要不直观，缺乏事件 ID 锚点
4. 缺少与告警中心的"事件 ID / 处理流程"联动
5. 列表里出现驱动字典外的"野"告警码（截图里 `2` 和 `10`），用户认为这"不应该出现"
6. 状态指示不够直观，要求红/绿圆点

### 野告警 bug 根因

`app/routes/alarms.py:device_alarm_summary` 第 393 行：
```python
all_codes = set(code_dict_map.keys()) | set(by_code_instances.keys())
```
取并集，导致 `alarm_type='2'/'10'` 的历史 stray 实例（`driver_version_id=NULL`）混入设备视角的告警项列表。

确证数据库现状（device_id=10886 "测试用真实模拟近端机"）：

| id | alarm_type | status    | driver_version_id |
|----|-----------|-----------|-------------------|
| 33 | 2         | triggered | NULL              |
| 43 | 10        | resolved  | NULL              |

---

## 目标

把设备详情抽屉的「告警」tab 从"统计视角"改成"告警项视角"：

- 一眼看出每个告警项是正常还是告警（红/绿圆点）
- 展开后看到与告警中心一致的事件 ID 和处理流程状态
- 告警项严格锚定到设备当前驱动版本的字典，野数据不污染

---

## 数据范围

**告警项来源（唯一锚）：** 当前设备 active driver version 的 `DriverAlarmCode` 全集。

**告警实例过滤：** `Alarm` 表中 `device_id=X AND alarm_type ∈ driver_dict_codes` 的记录，按 `created_at desc`。

**字典外的实例：** 完全隐藏，不出现在本 tab 任何位置（如需追溯，通过告警中心或数据库直查）。

---

## 布局规范

### 头部

```
告警项 (N)        ← N = 字典码数量
```

（取消顶部 stats 卡）

### 行（折叠态）

```
┌─────────────────────────────────────────────┐
│ 🔴  发无光             [触发中]           ▸ │
│     MNB_GJZT_JDFWG                          │
└─────────────────────────────────────────────┘
```

- 左侧 8px 圆点：红 = `current_status ∈ {triggered, acknowledged, processing}`，绿 = `recovered` 或 `never`
- 名称：`code_dict.name`，缺失时 fallback `'未命名告警'`
- 副标小灰字：`code`（param_code，便于驱动调试）
- 状态标签：中文化（触发中 / 已确认 / 处理中 / 已恢复 / 未触发）
- 右侧三角箭头：折叠态 ▸，展开态 ▾

### 行（展开态 - 活跃告警）

```
┌─────────────────────────────────────────────────────┐
│ 🔴  发无光             [触发中]                 ▾   │
│     MNB_GJZT_JDFWG                                  │
├─────────────────────────────────────────────────────┤
│  当前状态      触发中                               │
│  触发时间      2026-05-22 09:09:24                  │
│  持续时间      2 天 5 小时 12 分钟                  │
│  累计触发次数   1                                   │
│  当前事件ID    #33   [📋 流程时间线] [打开告警详情→]│
├─────────────────────────────────────────────────────┤
│  最近告警记录                      [近 7d | 近 30d] │
│  ┌────┬─────────────┬──────┬─────────────┬──────┬───┐
│  │事件│ 触发时间    │ 持续 │ 恢复时间    │ 流程 │操作│
│  │#33 │ 05-22 09:09 │ 2d5h │ —          │待处理│📋→│
│  │#28 │ 05-20 14:32 │ 8h   │ 05-20 22:30│已关闭│📋→│
│  └────┴─────────────┴──────┴─────────────┴──────┴───┘
└─────────────────────────────────────────────────────┘
```

### 行（展开态 - 正常）

```
┌─────────────────────────────────────────────────────┐
│ 🟢  收无光             [正常]                   ▾   │
│     MNB_GJZT_JDSWG                                  │
├─────────────────────────────────────────────────────┤
│  当前状态      正常                                 │
├─────────────────────────────────────────────────────┤
│  最近告警记录                      [近 7d | 近 30d] │
│  （该告警项最近 7 天无记录）                        │
└─────────────────────────────────────────────────────┘
```

### 时间线（点 📋 后行内展开，面板末尾追加）

```
  流程时间线
  ●  触发         2026-05-22 09:09:24    累计 1 次
  │
  ○  已确认       —                       (待操作)
  │
  ○  设备恢复     —
  │
  ○  已关闭       —
```

- 实心节点 = 已发生；空心节点 = 未发生（虚线）
- 已发生节点亮色（按 level：红/橙/绿/灰）；未发生节点灰
- 二次点击 📋 收起；同一行的"最近告警记录"表内每行也可点 📋 展开自己的时间线（per-row 独立 state）

**节点字段映射：**

| 节点          | 出现条件                                                              | 字段                                                |
|---------------|----------------------------------------------------------------------|----------------------------------------------------|
| 触发          | 总是                                                                  | `created_at` + `alarm_times`                       |
| 已确认        | `status ∈ {acknowledged, processing, resolved, closed}` 且 `handled_at` 非空 | `handled_at` + `handled_by_name`                   |
| 处理中        | `status='processing'`                                                 | 同"已确认"节点替换标签                              |
| 设备恢复      | `recovered_at` 非空                                                   | `recovered_at` + `recovery_source`                 |
| 已关闭        | `closed_at` 非空                                                      | `closed_at` + `closed_by_name` + `handle_note`     |
| 已忽略（特殊） | `status='ignored'`                                                    | 替换"已关闭"节点 + `ignore_reason`                  |

### 事件ID 区域 - 两个按钮的语义

| 按钮         | 行为                                                                                          |
|--------------|---------------------------------------------------------------------------------------------|
| 📋 流程时间线 | 行内展开/收起时间线组件，不离开抽屉                                                          |
| 打开告警详情 →| `router.push('/alarm-center/detail/' + alarm_id)`，离开抽屉跳到告警中心详情页                |

---

## 后端契约

### 修改 `/api/devices/<int:did>/alarm-summary`（`app/routes/alarms.py`）

**Codes 范围收紧（一行改动）：**

```python
# 旧
all_codes = set(code_dict_map.keys()) | set(by_code_instances.keys())
# 新
all_codes = set(code_dict_map.keys())
```

副作用：`by_code_instances` 中 code 不在字典里的 entry 不会再产生 `codes_out` 项，
对应 `instances` 自然过滤，无需额外处理。

**Instance 字段补充**（每个 `codes[].instances[]` 元素新增 8 字段）：

```python
{
    'alarm_id': a.id,
    'status': a.status,
    'start': a.created_at.isoformat() if a.created_at else None,
    'end': a.handled_at.isoformat() if a.handled_at else None,
    'alarm_times': a.alarm_times,
    'handled_by': a.handled_by,
    'handled_at': a.handled_at.isoformat() if a.handled_at else None,
    'updated_at': a.updated_at.isoformat() if a.updated_at else None,
    # v2 新增
    'handled_by_name': user_map.get(a.handled_by).realname if (...) else None,
    'recovered_at': a.recovered_at.isoformat() if a.recovered_at else None,
    'recovery_source': a.recovery_source,
    'closed_at': a.closed_at.isoformat() if a.closed_at else None,
    'closed_by': a.closed_by,
    'closed_by_name': user_map.get(a.closed_by).realname if (...) else None,
    'handle_note': a.handle_note,
    'ignore_reason': a.ignore_reason,
}
```

`user_map`：一次性 `User.query.filter(User.id.in_({handled_by, closed_by} ...)).all()` 后转 dict，
避免 N+1。

**保留字段不变**：`codes[].current_status`/`current_alarm_id`/`total_times`/`first_occurred`/
`last_seen`/`events`/`description`/`driver_version_id`/`stats.*` 全部保留，不破坏现有调用方。

`stats.last_24h_times`（v1 新增）保留不删——可能有其他视图用，且无害。

---

## 前端 `DeviceDetailDrawer.vue` 改动范围

**告警 tab 区域改写**（v1 实现可复用大半）：

**复用：**
- `toggleExpanded(code)` — accordion 多项独立展开
- `_formatMs(ms)` — 持续时间格式化
- `alarmCodeName(code)` — 名称 fallback
- `sortedAlarmCodes` computed
- `perRowRange` Map<code, range>
- `filteredInstances(code, range)` helper

**新增：**
- `expandedTimeline` Map<alarmId, boolean> — 哪些事件的行内时间线已展开
- `toggleTimeline(alarmId)` — 切换
- `flowTimelineNodes(instance)` computed helper — 把 instance 字段映射成节点数组
- `goAlarmDetail(alarmId)` — `router.push('/alarm-center/detail/' + alarmId)`

**模板新增组件：**
- 事件ID 单元（事件号 + 两图标按钮）
- AlarmFlowTimeline 节点列表（vertical timeline，4-5 节点）

**移除：**
- 顶部 stats 区 dom + style + computed (`alarmActiveCount` 等)
- `HIST_RANGES_V2` 的 `'all'` 档位，只保留 7d/30d
- 4 种状态色卡背景（红 / 橙 / 灰 / 透明）— 改为左侧 8px 圆点 + 普通白底
- 累计持续 / 平均间隔 卡（活跃面板下方第二行卡）— 用户没要求，留 当前状态/触发时间/持续时间/累计触发次数/事件ID 5 行就够

**默认值：**
- `perRowRange` 默认 `'7d'`（v1 是 `'30d'`，对齐 v2 头档）

---

## 边界与不做的事

- **不引入新表 / 新 endpoint**：所有数据从现有 `alarm-summary` endpoint 派生
- **不动 `Alarm` 写入侧**：v1 已完成的 5 态状态机不动
- **不修复 stray 数据**：id=33/43 不删（保留为 stray 记录，告警中心仍可见，仅设备视角隐藏）
- **不改告警中心 UI**：本次只动设备详情抽屉
- **不做 alarm_events 时间线**：用 `Alarm` 状态字段拼即可，alarm_events hypertable 仅给后端聚合用
- **不引入路由 query 过滤**：跳告警详情用 `/alarm-center/detail/:id` 直链，不带 query

---

## 验证

### Smoke（pytest）

`scripts/smoke_alarm_summary_v3.py`：

1. 制造场景：driver dict codes={`A`, `B`}，制造 stray instance code=`X`（`dv_id=NULL`）
2. 调用 `alarm-summary`，断言 `codes` 长度 = 2（不含 `X`）
3. 断言每个 `codes[].instances[0]` 含新增 8 字段（即使为 null）
4. 断言 stray 实例不出现在任何 `codes[].instances[]` 中
5. 制造一条 `closed` 状态的 instance（含 `handled_at`/`recovered_at`/`closed_at`/`closed_by`），
   断言 instance 字段含 `handled_by_name`/`closed_by_name`/`recovery_source`

### 前端 UI（用户截图反馈）

- 截图里 `2` / `10` 两条应消失
- 红 / 绿圆点正确（活跃 = 红，未触发 = 绿）
- 点击事件ID 旁 `[📋]` 在面板末尾展开时间线，再点收起
- 点击 `[→]` 路由跳转 `/alarm-center/detail/<id>`
- 时间窗 segmented 只剩 `[近 7d | 近 30d]`，默认 7d

---

## 关联

- 上游 G-031.2（5/21）alarm-summary endpoint
- v1（5/24 上午）`docs/superpowers/specs/2026-05-24-device-alarm-tab-redesign.md`（被本文档覆盖）
- 告警中心路由 `/alarm-center/detail/:id`（`frontend/src/router/index.js:70`）
- v0.6 告警状态机定义 `app/models/alarm.py:Alarm.status`（triggered → acknowledged → processing → resolved → closed + ignored）
