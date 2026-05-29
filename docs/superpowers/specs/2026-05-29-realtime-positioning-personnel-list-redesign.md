# 实时定位 — 左侧列表融合人员/对讲机/组织/跟踪/收藏 设计 (RTP-PL)

> **状态**: spec draft (待用户审核) → 通过后 writing-plans
> **日期**: 2026-05-29
> **范围**: 仅 `/location-map/realtime` (实时定位). HistoryTrajectory 保持现状用旧 DeviceListPanel.
> **决策来源**: 用户 8 项需求 + brainstorming 4+2 轮 (1 个对话回合内拍板)

---

## 1. Goal (一句话)

把实时定位左侧的"按设备列出"重构为"按对讲机+人员组织结构列出", 让现场调度员能以"人"为单位检索/跟踪/收藏/一键定位.

---

## 2. 决策清单 (用户已拍板的)

| # | 决策 | 选择 |
|---|---|---|
| D1 | tracking/favorite 存储 key | 复合 key (`person:123` / `device:456`) |
| D2 | 收藏存储 | 后端表 `favorites(user_id, entity_type, entity_id, created_at)` |
| D3 | 独立对讲机展现 | 混进主列表, 单独 sticky header 一组 |
| D4 | scope 切分 | 2 阶段 (S1 数据/展现/检索, S2 tracking 重构/收藏/一键定位) |
| D5 | 收藏 entity_type 范围 | `person` + `device` (独立机也可收藏) |
| D6 | 跟踪上限 | 人 + 独立机 总和 ≤ 5 (一人多绑也算 1 个 key) |

## 3. 我的判断 (默认采纳, 用户审 spec 时纠偏)

| # | 决策 | 默认 | 理由 |
|---|---|---|---|
| J1 | 在线状态推导 | 信任后端 `Personnel.is_online` | 单一真相源, 一人多绑不用前端 OR/AND 拼 |
| J2 | Tab 结构 | 顶部 3 segmented: `全部 / 跟踪 ★ / 收藏 ♥` | 直接对应需求 5/6 |
| J3 | 部门展现 | 平铺 + sticky header (类通讯录); 顶部"部门筛选" select 多选 | 树展开收起在小宽度浮窗别扭 |
| J4 | 一人多绑展现 | 列表 1 行, 行尾徽标 `2 台`; 详情卡才展开看每台 | 列表保持紧凑 |
| J5 | 一键定位行为 | 室外: cyan halo + map.panTo (不强制 zoom); 室内: 切 area+floor + halo | 复用 L3 主目标视觉, 不破坏用户当前视野 |
| J6 | 高亮持续时长 | 3 秒消退, 不强制改变跟踪/收藏状态 | 纯"找到它", 跟踪与收藏单独操作 |
| J7 | 头像 fallback | 圆形 initials (姓首字) + 性别色 (男蓝/女粉/未填灰) | 后端 avatar 多数空 |
| J8 | 检索维度 | 4 维 OR: 部门名 / 姓名 / 工号 / 对讲机 device_code; debounce 200ms | 直接对应需求 2 |
| J9 | 一键定位入口 | 列表行右侧 ⌖ 按钮 + 详情卡顶部 "定位" 按钮 | 双入口减少操作路径 |
| J10 | 取消跟踪/收藏 UX | 同按钮 toggle: 已选状态高亮, 再点取消 | 通用 UI 模式 |
| J11 | 新组件命名 | 新建 `PersonnelListPanel.vue` 替换 RealtimePositioning 的 DeviceListPanel | HistoryTrajectory 仍用旧 DeviceListPanel (3-way 独立) |

---

## 4. 数据流

### 4.1 数据源 (S1)

```
RealtimePositioning.vue (loadInitial)
  ├─ GET /api/personnel?project_id=X            → personnel[] (含 avatar/department_id/role/is_online/active_bindings[])
  ├─ GET /api/devices?project_id=X              → devices[] (现已有, 前端过滤 product_type='对讲机')
  ├─ GET /api/org/departments?project_id=X      → departments[] (parent_id 树)
  └─ GET /api/me/favorites (S2)                 → favorites[] {entity_type, entity_id}
```

> /api/devices 已经支持按 product_type 字符串过滤吗? 若未实现, S1.0 先加一个 query 参数 `?product_type=对讲机`. 若已支持则跳过. **S1 第一步先 grep 确认**.

### 4.2 派生数据 (前端 computed)

```js
// 对讲机白名单
const talkieDevices = computed(() =>
  devices.value.filter(d => d.product_type_name === '对讲机' || d.device_type === 'talkie')
)
const talkieIdSet = computed(() => new Set(talkieDevices.value.map(d => d.id)))

// 已绑人员: active_bindings 任一指向对讲机 → 算"人员行"
const personRows = computed(() =>
  personnel.value
    .filter(p => p.active_bindings?.some(b => talkieIdSet.value.has(b.device_id)))
    .map(p => {
      const talkieBindings = p.active_bindings.filter(b => talkieIdSet.value.has(b.device_id))
      const positions = talkieBindings.map(b => allPositions.value[b.device_id]).filter(Boolean)
      const primaryPos = positions[0] || null  // 一人多绑取第一个有位置的
      return {
        kind: 'person',
        key: `person:${p.id}`,
        person_id: p.id,
        name: p.name,
        avatar: p.avatar,
        gender: p.gender,
        department_id: p.department_id,
        department_name: p.department_name,
        title: p.title,
        employee_id: p.employee_id,
        is_online: p.is_online,
        talkie_count: talkieBindings.length,
        talkie_bindings: talkieBindings,           // [{device_id, device_name, device_code, ...}]
        primary_device_id: talkieBindings[0]?.device_id,
        position: primaryPos,                       // 用于位置/楼层显示
      }
    })
)

// 独立对讲机 (未绑任何人员)
const allBoundDeviceIds = computed(() => new Set(
  personnel.value.flatMap(p => p.active_bindings?.map(b => b.device_id) || [])
))
const orphanTalkieRows = computed(() =>
  talkieDevices.value
    .filter(d => !allBoundDeviceIds.value.has(d.id))
    .map(d => ({
      kind: 'device',
      key: `device:${d.id}`,
      device_id: d.id,
      device_code: d.device_code,
      name: d.name,
      is_online: d._status === 'online',     // 直接从 enriched 算
      position: allPositions.value[d.id] || null,
    }))
)
```

### 4.3 组织结构分组 (S1)

按 `department_id` 分组, 部门按 parent_id 拍平为"显示路径" (`总部 / 工程部 / 三组`), sticky header 显示路径末段, hover 看完整路径.

未绑人员的独立对讲机统一归入"未绑定对讲机 (N)" sticky group, 排在所有部门之后.

---

## 5. UI 结构

### 5.1 PersonnelListPanel.vue 整体 (浮窗, 占左侧)

**用户选定方案 A (紧凑 32px 行, 一屏 ~14-16 行).** 行内只放最关键信息, 详情靠详情卡.

```
┌─ PersonnelListPanel (高 ~600px) ──────┐
│ [全部] [跟踪 3] [收藏 5]      [⌃]      │  ← 32px tab bar
│ 🔍 搜索人员/工号/对讲机...              │  ← 32px 搜索框 (debounce 200ms)
│ 部门: [总部 ×] [工程部 ×] [+]          │  ← 28px 部门筛选 chip + 加号 popover
├──────────────────────────────────────┤
│─ 总部 / 工程部 (12)               ▼ ─│  ← 24px sticky header (折叠/展开)
│  👤 张三            ● 室内 A3       ⌖ │  ← 32px 行
│ ▍👤 李四 ★         ● 室外          ⌖ │  ← 已跟踪 (左 3px cyan 条) + 已收藏 (姓名后 ★)
│  👤 王五            ○ --            ⌖ │  ← 离线无位置
│  👤 赵六            ● 室内 B7       ⌖ │
│ ... (滚动)                           │
│─ 总部 / 工程部 / 三组 (5)         ▼ ─│  ← 嵌套部门 (按部门 path 展示)
│  👤 钱七            ● 室外          ⌖ │
│ ...                                  │
│─ 未绑定对讲机 (3)                  ▼ ─│  ← 独立机 group, 永远排在最后
│  📻 TLK-001         ● 室内 A3       ⌖ │  ← 同样 32px, 头像位置换对讲机 icon
│  📻 TLK-002         ○ --            ⌖ │
└──────────────────────────────────────┘
```

> **独立对讲机**: D6 跟踪上限把独立机算在 5 个内, D5 收藏支持独立机. 独立机行的 click 也进详情卡 (机本身的卡而非人员卡).

### 5.2 32px 行布局细节

```
 0px       40px                              280px    320px
┌─┬─────────────────────────────────────────┬──────┐
│▍│👤  张三 ★      ● 室内 A3                 │  ⌖  │
└─┴─────────────────────────────────────────┴──────┘
 3   16+12   姓名+星(可省)  状态dot+位置(灰)        定位
 ▲
 已跟踪左边 3px cyan 竖条 (未跟踪不显)
```

**列定义** (从左到右):
1. **`.row-track-indicator`** 3px 宽: 左 cyan 竖条; 已跟踪显, 未跟踪不显 (透明)
2. **`.row-avatar`** 16×16 圆形 (人员) 或 16×16 圆形对讲机 icon (独立机): 头像 URL 就 `<img>`, 否则 initials 圆 (姓首字 + 性别色: 男 #3b82f6 / 女 #ec4899 / 未填 #94a3b8)
3. **`.row-name`** flex:1 截断: 姓名 (粗 13px) + 已收藏时姓名后追加 `★` (小尺寸 cyan)
4. **`.row-status`** 80-100px: dot (8px 圆: 绿在线/灰离线) + 位置摘要 ("室内 A3" / "室外" / "--" 离线), 字号 11px 灰色
5. **`.row-locate-btn`** 24×24: `⌖` icon button; click 触发一键定位 (J5/9.2 行为)

**整行 click** → 打开详情卡 (PersonnelDetailDrawer 或独立机的 DeviceDetailDrawer). 跟踪/收藏 toggle **移到详情卡顶部主操作**, 列表行不放按钮.

### 5.3 视觉状态对照

| 状态 | 视觉 |
|---|---|
| 默认 | 透明左条, 白底 |
| 已跟踪 | **左 3px cyan 竖条** + 行底浅 cyan 高亮 `rgba(6,182,212,0.04)` |
| 已收藏 | 姓名后追加 `★` (cyan 11px) |
| 同时跟踪+收藏 | 左竖条 + 行底高亮 + 姓名后 ★ |
| primary 跟踪 | 左竖条 4px 加粗 + 姓名最前 `▶` (cyan 11px) |
| 离线 | row-status dot 灰色, 位置显 `--`; 整行 opacity 0.65 |
| 在线无位置 (新接入未上报) | dot 绿色, 位置显 `等待…` |
| 室内 | 位置文本 `室内 区域简称 楼层简称` (如 `室内 A3`) |
| 室外 | 位置文本 `室外` |
| hover | 行底 `rgba(15,23,42,0.04)` |

### 5.4 sticky 部门 header (24px)

```
─── 总部 / 工程部 (12)              ▼ ───
```

- 24px 高, 左侧文本 12px 灰色, 右侧 chevron 折叠/展开按钮
- 部门 path 最多显两段 (`A / B`), 超过用前缀省略 (`... / B / C`); hover tooltip 显完整路径
- click header → 折叠/展开本组 (本地状态, 不持久化)
- 多组同时滚动时, **当前可见组的 header sticky 在容器顶**

### 5.5 详情卡 (PersonnelDetailDrawer, S2 新建)

行 click → 抽屉打开. 详情卡承载"列表行省略的所有信息":

- **头部**: 56×56 大头像 + 姓名 + 职务 + 部门 path + 在线 dot
- **主操作行 (顶部 horizontal)**: `[★ 跟踪 / 取消跟踪]` `[♥ 收藏 / 取消收藏]` `[⌖ 定位]` `[📜 历史轨迹]`
   - 互斥 button, 已选状态高亮填色 (跟踪 cyan, 收藏 pink)
- **关键指标 grid**: 当前位置 (室外/室内+楼层) / 工号 / 手机
- **对讲机绑定列表**: 每台一行 (32px 同款), 显示 device_code / 系统 / 独立在线 dot / 绑定时间; 可单台跳设备中心
- **详细字段折叠** (默认收起): 邮箱 / 性别 / 年龄 / 生日 / 备注

独立机的详情卡用 (改造后的) `DeviceDetailDrawer`: 显示 device_code / 系统 / 在线 / 位置 + 同样的主操作行 (跟踪/收藏/定位/历史轨迹), 无人员/绑定相关内容.

### 5.3 详情卡 (DeviceDetailDrawer 改造为 PersonnelDetailDrawer)

DeviceDetailDrawer 当前是按 device 展示. 改造关键点:

- 头部: 大头像 + 姓名 + 职务 + 部门路径 + 状态徽
- 关键指标: 当前位置 (室外/室内+楼层) + 工号 + 手机
- **对讲机绑定列表** (核心新增): 每台一行, 显示 device_code/系统/独立在线状态/绑定时间, 可单独跳设备中心
- 主操作 (顶部): `[定位 ⌖] [跟踪 ★] [收藏 ♥] [查看历史轨迹]` (互斥布局, 跟踪/收藏 toggle)
- 详细字段折叠: 邮箱/生日/性别/年龄/备注

---

## 6. Tab 切换语义

- **全部 (默认)**: 显示所有"对讲机相关行" (人员 + 独立机), 按部门 + 未绑组排列
- **跟踪 N**: 仅显示 `tracking.trackedKeys` 内的行, 顺序按加入时间, primary 置顶
- **收藏 N**: 仅显示 `favoriteStore.entries` 内的行, 顺序按收藏时间倒序

在 跟踪/收藏 tab 下, 检索/部门筛选仍可用 (在 tab 子集内过滤).

---

## 7. Tracking store 重构 (S2)

### 7.1 当前 (`tracking.js`)

```js
trackedIds: Set<number>           // 当前: device_id (number)
primaryId: number | null
track(id) / untrack(id) / toggle(id) / setPrimary(id) / clear()
```

### 7.2 重构后

```js
// 复合 key 形如 'person:123' / 'device:456'
trackedKeys: Set<string>
primaryKey: string | null
MAX_TRACKED = 5

// API 名字保留 (内部接受 string key), 但语义变成 key 而不是 number
track(key: string)
untrack(key: string)
toggle(key: string)
setPrimary(key: string)

// 新增辅助方法
parseKey(key) → { kind: 'person'|'device', id: number }
expandToDeviceIds(key, personnel, talkieIdSet) → number[]
  // 'person:123' → [device_id1, device_id2] (该人所有绑定的对讲机)
  // 'device:456' → [456]
```

### 7.3 下游 (marker/trail/tooltip) 适配

- **marker 高亮**: `tracking.isTracked('person:123')` 时, 给该人所有 device 的 marker 加 selected class
- **trail**: 一个 key 在 trailRenderer 里展开为多条 trail (一人多绑时多条线), 颜色用 key 的 hash 派生
- **TrackingChipBar**: chip 显示 `'人 张三 (2 台)'` 或 `'机 TLK-001'`, 单击设 primary, ctrl+单击 untrack
- **DeviceMarkerTooltip**: hover marker 时显示其关联 person (如有), 否则显示 device 本身

### 7.4 兼容性

`trackedIds` getter 派生为 `Set<number>` (展开所有 key 的 device_id 并集), 供未改造的下游临时使用. 全部下游改造完后删除.

---

## 8. 收藏后端 (S2)

### 8.1 后端 schema

```sql
CREATE TABLE favorites (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    entity_type     VARCHAR(20) NOT NULL,    -- 'person' | 'device'
    entity_id       INTEGER NOT NULL,
    created_at      TIMESTAMP DEFAULT now(),
    UNIQUE (user_id, entity_type, entity_id)
);
CREATE INDEX idx_favorites_user ON favorites(user_id);
```

### 8.2 后端路由 (新建 `app/routes/favorites.py`)

```
GET  /api/me/favorites                              → list (含解析后的 entity 数据, JOIN personnel/devices 取 name/avatar)
POST /api/me/favorites                              → body: {entity_type, entity_id} → 201 / 409 dup
DELETE /api/me/favorites/<entity_type>/<entity_id>  → 204
```

### 8.3 前端 store (`stores/favorites.js` 新建)

```js
export const useFavoritesStore = defineStore('favorites', () => {
  const entries = ref([])  // [{entity_type, entity_id, created_at, ...payload}]
  const keys = computed(() => new Set(entries.value.map(e => `${e.entity_type}:${e.entity_id}`)))
  const isFavorite = (key) => keys.value.has(key)

  async function load() { entries.value = await api.get('/api/me/favorites') }
  async function add(key) { const [t, id] = key.split(':'); await api.post('/api/me/favorites', { entity_type: t, entity_id: +id }); load() }
  async function remove(key) { const [t, id] = key.split(':'); await api.delete(`/api/me/favorites/${t}/${id}`); load() }
  async function toggle(key) { isFavorite(key) ? await remove(key) : await add(key) }

  return { entries, keys, isFavorite, load, add, remove, toggle }
})
```

### 8.4 加载时机

`RealtimePositioning.onMounted` 里 `favoritesStore.load()`, 顶层 tab 切换不重载, 仅本地 add/remove 时刷新.

---

## 9. 一键定位 (S2)

### 9.1 入口

- 列表行右侧 ⌖ 按钮 (per-row)
- 详情卡顶部 "定位" 按钮

### 9.2 行为 (按位置 mode 分流)

```js
function locateEntity(key) {
  const positions = expandToDevicePositions(key)
  if (!positions.length) { toast('该目标暂无位置数据'); return }
  const pos = positions[0]  // 一人多绑取第一个

  if (pos.mode === 'outdoor') {
    // 室外: 当前 mode 也必须是 outdoor, 否则先退出 indoor
    if (mode.value === 'indoor') {
      onRequestExitIndoor()  // 走 cinematic transition
      // wait for transition end (用一个 promise / nextTick 后再 pan)
    }
    map.value.panTo([pos.outdoor.lng, pos.outdoor.lat])  // 不改 zoom
    triggerHalo(key, 3000)  // 给该 entity 所有 marker 加 'rt-marker--locate-halo' 3 秒
  } else if (pos.mode === 'indoor') {
    // 室内: 切到 area + floor (经 cinematic transition)
    selectedAreaId.value = pos.indoor.area_id
    currentFloorId.value = pos.indoor.floor_id
    if (mode.value !== 'indoor') {
      await onRequestEnterIndoor(pos.indoor.area_id)
    }
    // IndoorView 接管: 内部接收 highlightDeviceId prop, 渲染 halo 3 秒
    indoorHighlightKey.value = key
    setTimeout(() => { indoorHighlightKey.value = null }, 3000)
  }
}
```

### 9.3 视觉

- 室外 halo: 新增 CSS class `rt-marker--locate-halo`, cyan 8px ring 脉冲 3 秒 (跟 L3 primary halo 区分: locate halo 更大 + 衰减更明显)
- 室内 halo: IndoorViewEmbedded 内部 marker 加同样的 class (CSS 已经在 markerRenderer.css, 复用)

---

## 10. 检索 (S1)

- 单一输入框, debounce 200ms
- 匹配维度 (OR):
  - `person.name` includes
  - `person.employee_id` includes (大小写敏感)
  - `person.department_name` includes
  - `talkie_bindings[*].device_code` includes
  - 独立机的 `device_code` / `name` includes
- 命中行 sticky header 仍显示 (即使部门下只剩 1 行也显示 header)

部门 select 多选: 选了部门后, 列表仅显示这些部门的人; 跟检索 AND 关系.

---

## 11. 阶段切分

### S1 ~ 1 天 (列表数据/展现/检索 闭环)

1. backend: `/api/devices` 加 `?product_type=对讲机` 过滤 (若未实现) + `/api/org/departments` 确认 path 返回
2. 新建 `PersonnelListPanel.vue` (替换 RealtimePositioning 用的 DeviceListPanel)
3. 数据派生: personRows / orphanTalkieRows / 部门分组
4. UI: 头像 + initials fallback + 在线状态 dot + 4 维检索 + 部门多选筛选
5. RealtimePositioning 切到新组件; DeviceListPanel 在 HistoryTrajectory 保留不动
6. 详情卡保持兼容 (S1 用旧 DeviceDetailDrawer 暂不动, S2 再扩)
7. 部署 + 用户验证

> S1 不动 tracking/收藏/一键定位, 只是数据源切换 + 新组织展现 + 检索. 可用!= 全功能.

### S2 ~ 1-2 天 (tracking 重构 + 收藏 + 一键定位)

1. backend: `favorites` 表 migration + `/api/me/favorites` 路由 + tests
2. frontend: `useFavoritesStore` (Pinia) 新建
3. `tracking.js` 重构成复合 key (保留旧 API 名, 内部 string key + helpers); 兼容 trackedIds getter (派生 number Set)
4. 适配下游: TrackingChipBar / DeviceMarkerTooltip / markerRenderer (按 person 高亮多 marker) / trailRenderer (一人多绑多线)
5. PersonnelListPanel: 加 3 tab (全部/跟踪/收藏) + 行内 ★ ♥ button toggle
6. 详情卡新建 `PersonnelDetailDrawer.vue` (替换 RealtimePositioning 的 DeviceDetailDrawer, HistoryTrajectory 保留旧的): 头像 + 部门 + 绑定对讲机列表 + 一键定位/跟踪/收藏 主操作
7. 一键定位 `locateEntity()`: 室外 panTo + halo 3 秒, 室内 enterIndoor + 设楼层 + halo 3 秒
8. 部署 + 用户验证

---

## 12. 风险 & 兜底

| 风险 | 应对 |
|---|---|
| `Personnel.is_online` 后端未实时维护 | S1 先观察现网值; 若 stale, S1.5 加一个 cron/SSE 推送维护 |
| 一人多绑时 position 选哪个 | 取 `active_bindings[0]` 的位置. 若空则按 binding 顺序找下一个. 详情卡列出所有绑定+各自位置 |
| Tracking 重构期间下游打挂 | trackedIds getter 派生 number Set 兼容, 灰度切换 |
| 部门路径深度过深 | sticky header 显示末两段, hover tooltip 显示完整路径. 超过 4 级以省略号截断 |
| 检索性能 | 项目人员 < 500 量级, 前端纯 JS filter 足够; > 1000 时再考虑后端分页 |
| 头像 URL 404 | `<img onerror>` fallback 到 initials |
| 一键定位时跨 cinematic transition 时序 | `await` enter/exitIndoorWithTransition 的 promise, halo 在 onComplete 后再触发 |

---

## 13. 不在本期 scope

- 跟踪/收藏的 e2e 性能埋点
- 收藏分组/标签
- 列表虚拟滚动 (项目人员 < 500 时不需要)
- 室内 marker 高亮在 IndoorViewEmbedded 的具体实现细节 (S2 写 plan 时再细化, 留口子)
- HistoryTrajectory 的同源改造 (轨迹页面"按设备查"语义跟"按人组织"不直接对齐, 单独立项)
- 大屏 OverviewScreen 不动

---

## 14. 待用户审 spec 时确认的项

1. **J1-J11 这些"我的判断"** 哪个不同意?
2. S1 阶段是否需要在交付前包含 backend `Personnel.is_online` 维护机制? (若现网值就是 stale, S1 看着会"全员离线")
3. 部门 sticky header 是否需要"全部折叠/全部展开" 顶部快捷? (我倾向不要, 通讯录模式默认全展开)
4. ~~列表行高 56px~~ → **已改: 32px 紧凑行 (用户 2026-05-29 反馈选定方案 A), 一屏 ~14-16 行**. 详见 5.1-5.5
5. 检索框是否要支持回车选中第一项 + 自动定位? (键盘流操作员喜欢, 但增加复杂度. 我倾向不要, 鼠标交互即可)
6. 列表行 click 直接进详情卡 (J11 修订): 跟踪/收藏 toggle 都收纳到详情卡顶部主操作行, 列表行内只留"一键定位 ⌖" 一个按钮. 是否 OK?
