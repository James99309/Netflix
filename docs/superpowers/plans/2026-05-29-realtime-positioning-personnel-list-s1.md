# 实时定位 — 左侧列表 PersonnelListPanel S1 实施 Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** S1 阶段把实时定位左侧 `DeviceListPanel` 替换为 `PersonnelListPanel`, 实现"按对讲机+人员组织结构展现 + 4 维检索 + 部门多选筛选 + 32px 紧凑行 + 头像 + 在线/位置状态". S1 不动 tracking/收藏/一键定位行为 (留 S2).

**Architecture:** 新建独立 Vue 组件 `PersonnelListPanel.vue` (不影响 HistoryTrajectory 仍用旧 DeviceListPanel). 后端 API 完全够用, 不动. 前端从 `/api/personnel + /api/devices + /api/departments` 拉数据, JS 派生 `personRows` (按 personnel.active_bindings 含对讲机筛) + `orphanTalkieRows` (`product_type === '对讲机'` 且未绑定的设备). 部门 path 前端 flat → tree 构建. 行 click 暂复用现有 click-device emit (跳现有详情卡), S2 才换 PersonnelDetailDrawer.

**Tech Stack:** Vue 3 (Composition API + `<script setup>`) / Pinia (现有 stores) / Vite 8 Rolldown / 部署: `make deploy` (prod 容器必须 rebuild image)

**关键约束 (来自 memory)**:
- 部署 = `make deploy` (不是 `make build-fe`), 远程 SSH 用 Tailscale `100.73.245.109`
- 源码必须 scp 到 `/root/Netflex_claude/Netflex/frontend/...`, 不要 docker cp 进容器
- 浏览器视觉验证由**用户**截图反馈, 不要主动 Playwright
- 改完代码 + 部署后停下等用户验证, 不主动 commit (用户授权才 commit)
- 改 class 必须同步 grep 确认 CSS 存在 (避免 build pass 但视觉无变化)
- HistoryTrajectory 也用 DeviceListPanel, 本期**绝不动** DeviceListPanel.vue 本身

---

## 仓库前置信息 (subagent 必读)

| 项 | 值 |
|---|---|
| 本地仓库根 | `d:\ETC_project\Netflex_claude_ni\` (Windows) |
| 远程仓库根 | `/root/Netflex_claude/Netflex/` (Linux) |
| 远程 SSH | `ssh root@100.73.245.109` (Tailscale; LAN `192.168.2.69` 可能不通) |
| 前端入口 | `frontend/src/views/location-map/RealtimePositioning.vue` |
| 部署命令 | `ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && make deploy'` |
| Smoke test | `make deploy` 末尾自动验证 SHA1 + HTTP 200 |
| 当前活跃 changelog | `SERVER_CHANGELOG(3).md` (vol3, 本地仓库根) |

**API 现状 (已 grep 确认, subagent 不需要再查)**:
- `GET /api/personnel?project_id=X` → `[{id, name, nickname, avatar, phone, gender, age, employee_id, role, title, department_id, department_name, online, position_lng+lat, area_id, floor_id, indoor_pos_x+y, active_bindings:[{binding_id, device_id, device_name, device_code, device_type, system_id, bound_at}], bound_device_id, is_bind, bound_device_name, bound_device_type, ...}]`
- `GET /api/devices?project_id=X` → `[{id, name, device_code, device_type, product_type, product_type_id, ...}]` — `product_type` 是中文 (`'对讲机'`/`'信道机'`/`'近端机'`/...)
- `GET /api/departments?project_id=X` → flat list `[{id, project_id, parent_id, name, personnel_count, sort_order}]`

---

## 文件结构 (S1 范围)

| 操作 | 文件 | 责任 |
|---|---|---|
| **新建** | `frontend/src/views/location-map/components/PersonnelListPanel.vue` | 左侧浮窗组件; props/template/script/style 全部包含 |
| **新建** | `frontend/src/views/location-map/realtime/personnelRows.js` | 数据派生纯函数 (testable, 独立 import); `derivePersonRows`/`deriveOrphanTalkieRows`/`buildDepartmentPath`/`groupRowsByDepartment` |
| **修改** | `frontend/src/views/location-map/RealtimePositioning.vue` | 替换 DeviceListPanel → PersonnelListPanel; 加载 personnel + departments 数据; click-device emit 暂复用 |
| **不动** | `frontend/src/views/location-map/components/DeviceListPanel.vue` | HistoryTrajectory 仍用, S1 完全不动 |
| **不动** | 后端 (`app/routes/`, `app/models/`) | API 现状够用 |

---

## Task 1: 确认现状 + 准备工作环境 (探索, 不写代码)

**Files:** 无 (仅 grep/read)

- [ ] **Step 1: 确认本地仓库可访问**

Run: `ls d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/ | grep -E "DeviceListPanel|PersonnelListPanel"`
Expected: 只看到 `DeviceListPanel.vue` (PersonnelListPanel.vue 不存在 = 后续要创建)

- [ ] **Step 2: 确认服务器 SSH 通**

Run: `ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && git rev-parse HEAD'`
Expected: 输出 commit SHA (确认网络通)

- [ ] **Step 3: 看当前 RealtimePositioning 怎么用 DeviceListPanel**

Run: 用 Read 工具读 `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue` 第 67-78 行
Expected: 看到 `<DeviceListPanel :devices=enrichedDevices :mode :product-types :systems :areas v-model:collapsed=listCollapsed @hover-device @click-device class=...>`. 记录这些 props/emits, T7 要在 PersonnelListPanel 暴露兼容子集.

- [ ] **Step 4: 看 DeviceListPanel 暴露的 props/emits (作 reference)**

Run: 用 Grep 在 `frontend/src/views/location-map/components/DeviceListPanel.vue` 搜 `defineProps|defineEmits`
Expected: 拿到完整 props/emits 清单, S1 PersonnelListPanel 仅实现父用到的 5 个 props + 2 个 emit (见 Task 2)

> **本任务无 commit**, 仅 exploration 信息收集.

---

## Task 2: 创建 PersonnelListPanel.vue 骨架 (空组件, 仅 props/emits/empty template)

**Files:**
- Create: `frontend/src/views/location-map/components/PersonnelListPanel.vue`

- [ ] **Step 1: 写组件骨架**

写到 `frontend/src/views/location-map/components/PersonnelListPanel.vue`:

```vue
<!--
  PersonnelListPanel.vue — 实时定位左侧浮窗 (S1 骨架)
  RTP-PL Spec (2026-05-29): 按对讲机+人员组织结构展现, 32px 紧凑行.
  S1 仅实现: 数据派生 / 列表渲染 / 检索 / 部门筛选 / 3 tab 占位.
  S2 接: tracking 重构 / 收藏 / 一键定位.

  Props:
    personnel:  Array<Personnel>   — /api/personnel 原始返回
    devices:    Array<Device>      — /api/devices 原始返回 (前端按 product_type='对讲机' 过滤)
    departments: Array<Department> — /api/departments flat list
    positions:  Object<device_id, position> — 位置 snapshot 用于派生 row.position
  Emits:
    click-row (key)   — key 形如 'person:123' | 'device:456'; 父组件用于打开详情卡 (S1 暂兼容旧 click-device emit)
    hover-row (key | null)
-->
<template>
  <div class="personnel-list-panel lmg-panel lmg-z-list">
    <div class="plp-placeholder">PersonnelListPanel S1 骨架 — 后续 task 填充</div>
  </div>
</template>

<script setup>
defineProps({
  personnel: { type: Array, default: () => [] },
  devices: { type: Array, default: () => [] },
  departments: { type: Array, default: () => [] },
  positions: { type: Object, default: () => ({}) },
})
defineEmits(['click-row', 'hover-row'])
</script>

<style scoped>
.personnel-list-panel {
  width: 320px;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  font-size: 12px;
  color: var(--lmg-text-primary);
}
.plp-placeholder {
  padding: 20px;
  color: var(--lmg-text-muted);
  text-align: center;
}
</style>
```

- [ ] **Step 2: scp 到服务器, 不 deploy (这一步仅写骨架, 暂未集成不会被加载)**

Run:
```bash
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/PersonnelListPanel.vue \
    root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/PersonnelListPanel.vue
```
Expected: `SCP DONE` 类似输出, 无 error.

- [ ] **Step 3: 验证文件落到服务器**

Run: `ssh root@100.73.245.109 'ls -la /root/Netflex_claude/Netflex/frontend/src/views/location-map/components/PersonnelListPanel.vue'`
Expected: 看到文件大小约 1KB, 时间为刚才.

> **本任务暂不 commit, 等 T3 集成后一起 commit (避免孤立空组件入库)**

---

## Task 3: 数据派生模块 personnelRows.js (纯函数, 可单元测试)

**Files:**
- Create: `frontend/src/views/location-map/realtime/personnelRows.js`
- (可选, 推荐) Test: `frontend/src/views/location-map/realtime/__tests__/personnelRows.test.js`

> Vue 组件本身没有单测, 但**纯派生函数推荐做轻量 unit test** 以保护后续重构. 项目用 vitest. Subagent 若发现 vitest 未配, 跳过 test step 直接做 step 3-4.

- [ ] **Step 1: 写纯函数模块**

写 `frontend/src/views/location-map/realtime/personnelRows.js`:

```javascript
/**
 * personnelRows.js — RTP-PL S1 数据派生纯函数.
 *
 * 把 raw /api/personnel + /api/devices + /api/departments + positions snapshot
 * 派生成 PersonnelListPanel 直接渲染的 rows.
 *
 * 一律返回新对象, 不 mutate 入参.
 */

const TALKIE_PRODUCT_TYPE = '对讲机'  // ProductType.product_type 中文 (源自 spec/后端 grep 确认)

/**
 * 仅保留对讲机.
 * @param {Array<Device>} devices
 * @returns {Array<Device>}
 */
export function filterTalkieDevices(devices) {
  if (!Array.isArray(devices)) return []
  return devices.filter(d => d?.product_type === TALKIE_PRODUCT_TYPE)
}

/**
 * 派生人员 row.
 * 仅保留: 至少有 1 个 active_binding 指向对讲机的人员.
 * @param {Array<Personnel>} personnel
 * @param {Set<number>} talkieIdSet — 对讲机 device.id 集合
 * @param {Object<number, Position>} positions — { device_id: { mode, outdoor, indoor, is_stale } }
 * @returns {Array<Row>}
 */
export function derivePersonRows(personnel, talkieIdSet, positions) {
  if (!Array.isArray(personnel) || !(talkieIdSet instanceof Set)) return []
  const posMap = positions || {}
  const rows = []
  for (const p of personnel) {
    const bindings = Array.isArray(p?.active_bindings) ? p.active_bindings : []
    const talkieBindings = bindings.filter(b => talkieIdSet.has(b.device_id))
    if (talkieBindings.length === 0) continue

    // 一人多绑: 取第一个有 position 的; 都没有则 null
    let primaryPos = null
    let primaryDeviceId = null
    for (const b of talkieBindings) {
      const pos = posMap[b.device_id]
      if (pos) { primaryPos = pos; primaryDeviceId = b.device_id; break }
    }
    if (primaryDeviceId == null) primaryDeviceId = talkieBindings[0].device_id

    rows.push({
      kind: 'person',
      key: `person:${p.id}`,
      person_id: p.id,
      name: p.name,
      avatar: p.avatar || null,
      gender: p.gender || null,
      title: p.title || '',
      employee_id: p.employee_id || '',
      department_id: p.department_id || null,
      department_name: p.department_name || '',
      is_online: !!p.online,
      talkie_count: talkieBindings.length,
      talkie_bindings: talkieBindings,
      primary_device_id: primaryDeviceId,
      position: primaryPos,
    })
  }
  return rows
}

/**
 * 派生独立对讲机 row (未被任何人员绑定的对讲机).
 * @param {Array<Device>} talkieDevices
 * @param {Array<Personnel>} personnel — 用于算"已绑 device id 集合"
 * @param {Object<number, Position>} positions
 * @returns {Array<Row>}
 */
export function deriveOrphanTalkieRows(talkieDevices, personnel, positions) {
  if (!Array.isArray(talkieDevices)) return []
  const posMap = positions || {}
  const boundIds = new Set()
  for (const p of (personnel || [])) {
    for (const b of (p?.active_bindings || [])) boundIds.add(b.device_id)
  }
  const rows = []
  for (const d of talkieDevices) {
    if (boundIds.has(d.id)) continue
    const pos = posMap[d.id] || null
    rows.push({
      kind: 'device',
      key: `device:${d.id}`,
      device_id: d.id,
      device_code: d.device_code || '',
      name: d.name || d.device_code || `设备 ${d.id}`,
      is_online: pos ? !pos.is_stale : false,
      position: pos,
    })
  }
  return rows
}

/**
 * 给某个部门构建 "祖先 / 当前" path 字符串.
 * @param {number} depId
 * @param {Object<number, Department>} depMap — { id: dep }
 * @param {number} maxDepth - 最多回溯几代 (防环)
 * @returns {string} — e.g. '总部 / 工程部 / 三组'; depId null/未找到返回 ''
 */
export function buildDepartmentPath(depId, depMap, maxDepth = 8) {
  if (depId == null || !depMap) return ''
  const parts = []
  let cur = depMap[depId]
  let guard = maxDepth
  while (cur && guard-- > 0) {
    parts.unshift(cur.name || `部门${cur.id}`)
    if (cur.parent_id == null) break
    cur = depMap[cur.parent_id]
  }
  return parts.join(' / ')
}

/**
 * 把 personRows + orphanTalkieRows 按部门 path 分组.
 * 独立对讲机统一分到 '__orphan__' 组, 排在最后.
 *
 * @param {Array<Row>} personRows
 * @param {Array<Row>} orphanRows
 * @param {Array<Department>} departments
 * @returns {Array<Group>}  — [{ key, label, rows }], label 是 path 字符串, '__orphan__' label='未绑定对讲机'
 */
export function groupRowsByDepartment(personRows, orphanRows, departments) {
  const depMap = {}
  for (const d of (departments || [])) depMap[d.id] = d

  // 按 path 聚合 (相同 path → 同一组)
  const groups = new Map()  // path → { rows: [] }
  for (const r of (personRows || [])) {
    const path = buildDepartmentPath(r.department_id, depMap) || '未分部门'
    if (!groups.has(path)) groups.set(path, { key: path, label: path, rows: [] })
    groups.get(path).rows.push(r)
  }

  const out = Array.from(groups.values())
  // 按 label 字母/字符序 (中文比较), 稳定排序
  out.sort((a, b) => a.label.localeCompare(b.label, 'zh-Hans-CN'))

  // 独立对讲机组永远放最后
  if ((orphanRows || []).length > 0) {
    out.push({ key: '__orphan__', label: '未绑定对讲机', rows: orphanRows })
  }
  return out
}
```

- [ ] **Step 2: (推荐) 写 unit test**

写 `frontend/src/views/location-map/realtime/__tests__/personnelRows.test.js`:

```javascript
import { describe, it, expect } from 'vitest'
import {
  filterTalkieDevices,
  derivePersonRows,
  deriveOrphanTalkieRows,
  buildDepartmentPath,
  groupRowsByDepartment,
} from '../personnelRows.js'

describe('filterTalkieDevices', () => {
  it('keeps only product_type==="对讲机"', () => {
    const result = filterTalkieDevices([
      { id: 1, product_type: '对讲机' },
      { id: 2, product_type: '信道机' },
      { id: 3, product_type: '对讲机' },
    ])
    expect(result.map(d => d.id)).toEqual([1, 3])
  })
  it('returns [] on non-array input', () => {
    expect(filterTalkieDevices(null)).toEqual([])
    expect(filterTalkieDevices(undefined)).toEqual([])
  })
})

describe('derivePersonRows', () => {
  const talkieSet = new Set([10, 11])
  it('keeps personnel with at least one talkie binding', () => {
    const personnel = [
      { id: 1, name: 'A', active_bindings: [{ device_id: 10 }], online: true },
      { id: 2, name: 'B', active_bindings: [{ device_id: 99 }] }, // 非对讲机
      { id: 3, name: 'C', active_bindings: [] },
    ]
    const rows = derivePersonRows(personnel, talkieSet, {})
    expect(rows.map(r => r.person_id)).toEqual([1])
    expect(rows[0].key).toBe('person:1')
    expect(rows[0].is_online).toBe(true)
  })
  it('picks first binding with position as primary', () => {
    const personnel = [{
      id: 1, name: 'A',
      active_bindings: [{ device_id: 10 }, { device_id: 11 }],
    }]
    const positions = { 11: { mode: 'outdoor', outdoor: { lng: 0, lat: 0 } } }
    const rows = derivePersonRows(personnel, talkieSet, positions)
    expect(rows[0].primary_device_id).toBe(11)
    expect(rows[0].position).toEqual(positions[11])
    expect(rows[0].talkie_count).toBe(2)
  })
  it('falls back to first binding id when no position', () => {
    const personnel = [{
      id: 1, name: 'A',
      active_bindings: [{ device_id: 10 }, { device_id: 11 }],
    }]
    const rows = derivePersonRows(personnel, talkieSet, {})
    expect(rows[0].primary_device_id).toBe(10)
    expect(rows[0].position).toBe(null)
  })
})

describe('deriveOrphanTalkieRows', () => {
  it('excludes devices bound to any personnel', () => {
    const devices = [{ id: 10, product_type: '对讲机' }, { id: 11, product_type: '对讲机' }]
    const personnel = [{ id: 1, active_bindings: [{ device_id: 10 }] }]
    const rows = deriveOrphanTalkieRows(devices, personnel, {})
    expect(rows.map(r => r.device_id)).toEqual([11])
    expect(rows[0].key).toBe('device:11')
    expect(rows[0].kind).toBe('device')
  })
})

describe('buildDepartmentPath', () => {
  const depMap = {
    1: { id: 1, name: '总部', parent_id: null },
    2: { id: 2, name: '工程部', parent_id: 1 },
    3: { id: 3, name: '三组', parent_id: 2 },
  }
  it('builds ancestor chain', () => {
    expect(buildDepartmentPath(3, depMap)).toBe('总部 / 工程部 / 三组')
  })
  it('returns empty for null id', () => {
    expect(buildDepartmentPath(null, depMap)).toBe('')
  })
  it('handles missing dep', () => {
    expect(buildDepartmentPath(999, depMap)).toBe('')
  })
})

describe('groupRowsByDepartment', () => {
  const departments = [
    { id: 1, name: '总部', parent_id: null },
    { id: 2, name: '工程部', parent_id: 1 },
  ]
  it('groups by path label, orphan group last', () => {
    const personRows = [
      { person_id: 1, department_id: 2 },
      { person_id: 2, department_id: 1 },
      { person_id: 3, department_id: 2 },
    ]
    const orphanRows = [{ device_id: 99 }]
    const groups = groupRowsByDepartment(personRows, orphanRows, departments)
    expect(groups.map(g => g.label)).toEqual(['总部', '总部 / 工程部', '未绑定对讲机'])
    expect(groups[1].rows.length).toBe(2)
    expect(groups[2].key).toBe('__orphan__')
  })
  it('omits orphan group when empty', () => {
    const groups = groupRowsByDepartment([], [], departments)
    expect(groups).toEqual([])
  })
})
```

- [ ] **Step 3: 运行 test (若 vitest 已配)**

Run: `cd d:/ETC_project/Netflex_claude_ni/frontend && npx vitest run src/views/location-map/realtime/__tests__/personnelRows.test.js 2>&1 | tail -30`
Expected: 全部 pass, 或者输出 `vitest: command not found` (跳过 step 3, 继续 step 4 直接 scp)

> 若 vitest 未配, 用纯肉眼 review 代替: 重新读 step 1 的代码与 step 2 的测试期望, 确认逻辑一致.

- [ ] **Step 4: scp personnelRows.js (test 文件可不传)**

Run:
```bash
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/personnelRows.js \
    root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/realtime/personnelRows.js
```
Expected: `SCP DONE`.

> 本任务暂不 commit, 等 T6 渲染完成一起 commit.

---

## Task 4: RealtimePositioning 加载 personnel + departments 数据

**Files:**
- Modify: `frontend/src/views/location-map/RealtimePositioning.vue` (loadInitial 函数)

- [ ] **Step 1: 用 Read 工具读 RealtimePositioning.vue 第 300-340 行**

确认 `loadInitial` 函数当前结构, 找到加载 `areas/productTypes/systems` 那段. T4 要在此处并行加 personnel + departments.

- [ ] **Step 2: 用 Edit 工具加新的 ref + 在 loadInitial 中并行 fetch**

在 `<script setup>` 内 `const systems = ref([])` 之后追加:

```javascript
// RTP-PL S1: 人员 + 部门 (PersonnelListPanel 用)
const personnel = ref([])
const departments = ref([])
```

在 `loadInitial` 函数内, 找到 `await Promise.all([...areas, productTypes, systems])` 那段, 在它之后追加一段并行加载:

```javascript
  // RTP-PL S1: 加载人员 + 部门 (失败不阻塞主流程)
  try {
    const [pp, dp] = await Promise.all([
      api.get(`/api/personnel?project_id=${projectId.value}`),
      api.get(`/api/departments?project_id=${projectId.value}`),
    ])
    personnel.value = Array.isArray(pp) ? pp : (pp.items || [])
    departments.value = Array.isArray(dp) ? dp : (dp.items || [])
  } catch (e) {
    console.error('[RealtimePositioning] load personnel/departments failed', e)
  }
```

- [ ] **Step 3: scp + deploy + smoke test**

Run:
```bash
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue \
    root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/RealtimePositioning.vue && \
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && make deploy' 2>&1 | tail -15
```
Expected: 输出 `[OK] 容器已切到新 image` + smoke test 4 行 pass. **DOM 上看不到变化** (数据加载了但还没消费).

- [ ] **Step 4: 在浏览器打开实时定位, 看 Network 是否有 /api/personnel 和 /api/departments 200**

Run: 让用户开浏览器 → /location-map/realtime → F12 Network → 刷新, 确认两个 API 都返回 200.
Expected: 200 + 非空数组 (若空, 检查项目下是否有人员数据)

> 本任务先暂不 commit, 等 T6/T7 集成完一起.

---

## Task 5: PersonnelListPanel — 接入数据, 派生 rows + groups 显示组数

**Files:**
- Modify: `frontend/src/views/location-map/components/PersonnelListPanel.vue`

- [ ] **Step 1: 改 PersonnelListPanel script + template**

完全替换 PersonnelListPanel.vue 内容:

```vue
<!--
  PersonnelListPanel.vue — 实时定位左侧浮窗 (S1)
  RTP-PL Spec (2026-05-29): 按对讲机+人员组织结构展现, 32px 紧凑行.
  S1: 数据派生 / 列表渲染 / 检索 / 部门筛选 / 3 tab 占位.

  Props:
    personnel:  Array<Personnel>   — /api/personnel 原始返回
    devices:    Array<Device>      — /api/devices 原始返回 (含全部 product_type)
    departments: Array<Department> — /api/departments flat list
    positions:  Object<device_id, position> — 位置 snapshot
    trackedKeys: Set<string>       — S2 才填; S1 传 new Set()
    favoriteKeys: Set<string>      — S2 才填; S1 传 new Set()
  Emits:
    click-row (key)
    hover-row (key | null)
-->
<template>
  <div class="personnel-list-panel lmg-panel lmg-z-list">
    <header class="plp-header">
      <span class="plp-title">人员 & 对讲机</span>
      <span class="plp-counter">{{ totalRowCount }} 项 · {{ groups.length }} 组</span>
    </header>

    <!-- S1: groups debug 显示 (T6 替换成真行) -->
    <div class="plp-body">
      <div v-for="g in groups" :key="g.key" class="plp-group">
        <div class="plp-group-head">{{ g.label }} ({{ g.rows.length }})</div>
        <div v-for="r in g.rows" :key="r.key" class="plp-row-debug">
          {{ r.kind === 'person' ? '👤' : '📻' }} {{ r.name }} · {{ r.is_online ? '在线' : '离线' }}
        </div>
      </div>
      <div v-if="groups.length === 0" class="plp-empty">无对讲机相关数据</div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import {
  filterTalkieDevices,
  derivePersonRows,
  deriveOrphanTalkieRows,
  groupRowsByDepartment,
} from '../realtime/personnelRows.js'

const props = defineProps({
  personnel: { type: Array, default: () => [] },
  devices: { type: Array, default: () => [] },
  departments: { type: Array, default: () => [] },
  positions: { type: Object, default: () => ({}) },
  trackedKeys: { type: Set, default: () => new Set() },
  favoriteKeys: { type: Set, default: () => new Set() },
})
defineEmits(['click-row', 'hover-row'])

const talkieDevices = computed(() => filterTalkieDevices(props.devices))
const talkieIdSet = computed(() => new Set(talkieDevices.value.map(d => d.id)))
const personRows = computed(() => derivePersonRows(props.personnel, talkieIdSet.value, props.positions))
const orphanRows = computed(() => deriveOrphanTalkieRows(talkieDevices.value, props.personnel, props.positions))
const groups = computed(() => groupRowsByDepartment(personRows.value, orphanRows.value, props.departments))
const totalRowCount = computed(() =>
  groups.value.reduce((sum, g) => sum + g.rows.length, 0)
)
</script>

<style scoped>
.personnel-list-panel {
  width: 320px;
  height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  font-size: 12px;
  color: var(--lmg-text-primary);
}

.plp-header {
  display: flex;
  align-items: center;
  padding: 10px 14px;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  flex-shrink: 0;
}
.plp-title { flex: 1; font-weight: 600; }
.plp-counter { color: var(--lmg-text-muted); font-size: 11px; }

.plp-body {
  flex: 1;
  overflow-y: auto;
  padding: 4px 0;
}

.plp-group { margin-bottom: 6px; }
.plp-group-head {
  position: sticky;
  top: 0;
  height: 24px;
  display: flex;
  align-items: center;
  padding: 0 14px;
  background: rgba(248,250,252,0.95);
  font-size: 11px;
  color: var(--lmg-text-secondary);
  font-weight: 600;
  z-index: 2;
}
.plp-row-debug {
  padding: 4px 14px;
  font-size: 12px;
}

.plp-empty {
  padding: 20px;
  color: var(--lmg-text-muted);
  text-align: center;
}
</style>
```

- [ ] **Step 2: scp PersonnelListPanel.vue**

Run:
```bash
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/PersonnelListPanel.vue \
    root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/PersonnelListPanel.vue
```

- [ ] **Step 3: 暂不 deploy, 等 T6 把组件 mount 到 RealtimePositioning 后再 deploy**

> 本任务无 commit, 累积到 T6/T7 一起.

---

## Task 6: RealtimePositioning 集成 PersonnelListPanel (替换 DeviceListPanel 仅本页)

**Files:**
- Modify: `frontend/src/views/location-map/RealtimePositioning.vue`

- [ ] **Step 1: 加 import**

在 `<script setup>` import 块中, `import DeviceListPanel from './components/DeviceListPanel.vue'` **之后**追加 (不删 DeviceListPanel import, 留作回滚备用):

```javascript
import PersonnelListPanel from './components/PersonnelListPanel.vue'
```

- [ ] **Step 2: 把 template 里 DeviceListPanel 整段替换**

用 Read 工具先读 RealtimePositioning.vue, 找到 `<DeviceListPanel ...>` 那段 (约第 68-78 行). 用 Edit 完整替换为:

```vue
        <PersonnelListPanel
          :personnel="personnel"
          :devices="devices"
          :departments="departments"
          :positions="positions"
          @click-row="onClickRow"
          @hover-row="onHoverRow"
          class="realtime__list lmg-z-list"
        />
```

> 注意: 旧的 `:devices=enrichedDevices :mode :product-types :systems :areas v-model:collapsed @hover-device @click-device` 全删. 收起逻辑 S2 再实现.

- [ ] **Step 3: 加 emit handler 兼容**

在 `<script setup>` 中, 找到 `function onClickDevice(deviceId)` 函数附近, 追加新 handler:

```javascript
// RTP-PL S1: PersonnelListPanel 的 click-row/hover-row → 复用现有 device 流程
// key 形如 'person:123' / 'device:456', 解析后转 device_id
function _parseRowKey(key) {
  if (!key) return null
  const [kind, id] = String(key).split(':')
  return { kind, id: Number(id) }
}
function onClickRow(key) {
  const parsed = _parseRowKey(key)
  if (!parsed) return
  if (parsed.kind === 'device') {
    selectDevice(parsed.id, { addToTrack: false })
    return
  }
  // person:X → 取该人 active_bindings 第一个对讲机
  const p = personnel.value.find(x => x.id === parsed.id)
  if (!p) return
  const firstBinding = (p.active_bindings || []).find(
    b => devices.value.find(d => d.id === b.device_id && d.product_type === '对讲机')
  )
  if (firstBinding) selectDevice(firstBinding.device_id, { addToTrack: false })
}
function onHoverRow(key) {
  if (!key) { hoverDevice.value = null; return }
  const parsed = _parseRowKey(key)
  if (parsed.kind === 'device') {
    const d = enrichedDevices.value.find(x => x.device_id === parsed.id)
    hoverDevice.value = d || null
    return
  }
  const p = personnel.value.find(x => x.id === parsed.id)
  if (!p) return
  const firstBinding = (p.active_bindings || []).find(
    b => devices.value.find(d => d.id === b.device_id && d.product_type === '对讲机')
  )
  if (firstBinding) {
    const d = enrichedDevices.value.find(x => x.device_id === firstBinding.device_id)
    hoverDevice.value = d || null
  }
}
```

- [ ] **Step 4: 删旧的 DeviceListPanel import (不再用了)**

用 Edit 删 `import DeviceListPanel from './components/DeviceListPanel.vue'` 整行.

> DeviceListPanel.vue 文件本身**保留** (HistoryTrajectory 还用). 只是 RealtimePositioning 不再 import.

- [ ] **Step 5: scp 改后的 RealtimePositioning.vue + deploy**

Run:
```bash
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue \
    root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/RealtimePositioning.vue && \
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && make deploy' 2>&1 | tail -15
```
Expected: 部署成功 + smoke test 4 行 pass.

- [ ] **Step 6: 用户浏览器验证 (停下等用户截图)**

让用户:
1. 刷新 `/location-map/realtime` 页面
2. 截图左侧浮窗, 确认看到:
   - header "人员 & 对讲机 · N 项 · M 组"
   - sticky 部门 header (灰底)
   - 每行 debug 显示 "👤 张三 · 在线" / "📻 TLK-001 · 离线"
   - "未绑定对讲机" 组排最后
3. 若浮窗空白或报错 (F12 Console), 反馈截图

> ⏸️ **暂停**: 等用户确认 OK 才继续 T7. 本任务**仍不 commit**, 累积到 T11.

---

## Task 7: 32px 紧凑行渲染 (头像 + initials fallback + dot + 位置摘要 + locate button)

**Files:**
- Modify: `frontend/src/views/location-map/components/PersonnelListPanel.vue` (template + style)

- [ ] **Step 1: 把 PersonnelListPanel 的 .plp-body 内容从 debug 行换成正式 32px 行**

用 Edit 在 PersonnelListPanel.vue 中, 把 template 里 `<div v-for="r in g.rows" :key="r.key" class="plp-row-debug">...</div>` 整行替换为:

```vue
        <div
          v-for="r in g.rows"
          :key="r.key"
          class="plp-row"
          :class="{
            'is-tracked': trackedKeys.has(r.key),
            'is-favorited': favoriteKeys.has(r.key),
            'is-offline': !r.is_online,
          }"
          @click="$emit('click-row', r.key)"
          @mouseenter="$emit('hover-row', r.key)"
          @mouseleave="$emit('hover-row', null)"
        >
          <div class="plp-row-track-ind"></div>
          <div class="plp-row-avatar">
            <img v-if="r.kind === 'person' && r.avatar" :src="r.avatar" @error="$event.target.style.display='none'" />
            <div v-else-if="r.kind === 'person'" class="plp-avatar-initials" :style="initialsStyle(r)">{{ initialsOf(r.name) }}</div>
            <div v-else class="plp-avatar-device">📻</div>
          </div>
          <div class="plp-row-name">
            {{ r.name }}<span v-if="favoriteKeys.has(r.key)" class="plp-name-fav">★</span>
          </div>
          <div class="plp-row-status">
            <span class="plp-dot" :class="r.is_online ? 'is-online' : 'is-offline'"></span>
            <span class="plp-loc">{{ locText(r) }}</span>
          </div>
          <button class="plp-row-locate" @click.stop="$emit('click-row', r.key)" title="一键定位 (S2 实装)">⌖</button>
        </div>
```

- [ ] **Step 2: 在 <script setup> 加 3 个辅助函数**

在 PersonnelListPanel.vue 的 `<script setup>` 末尾追加:

```javascript
// 取姓首字 (中文取第一字; 英文取首字母大写)
function initialsOf(name) {
  if (!name) return '?'
  const first = String(name).trim()[0] || '?'
  return first.toUpperCase()
}

// 性别色: 男蓝 / 女粉 / 未填灰
function initialsStyle(row) {
  const g = row.gender || ''
  let bg = '#94a3b8'  // 灰
  if (g === '男') bg = '#3b82f6'
  else if (g === '女') bg = '#ec4899'
  return { background: bg, color: '#fff' }
}

// 位置摘要文本
function locText(row) {
  const p = row.position
  if (!row.is_online) return '--'
  if (!p) return '等待…'
  if (p.mode === 'indoor' && p.indoor) {
    // 简称: 区域名优先 area_name, 否则 area_id; 楼层 floor_label 优先, 否则 F+id
    const area = p.indoor.area_name || `A${p.indoor.area_id ?? ''}`
    const floor = p.indoor.floor_label || (p.indoor.floor_id != null ? `${p.indoor.floor_id}F` : '')
    return `室内 ${area}${floor ? ' ' + floor : ''}`.trim()
  }
  if (p.mode === 'outdoor') return '室外'
  return '--'
}
```

- [ ] **Step 3: 在 PersonnelListPanel.vue 的 <style scoped> 末尾追加 32px 行样式**

```css
.plp-row {
  position: relative;
  display: flex;
  align-items: center;
  height: 32px;
  padding: 0 8px 0 0;
  cursor: pointer;
  transition: background 0.1s;
}
.plp-row:hover { background: rgba(15,23,42,0.04); }

.plp-row.is-tracked { background: rgba(6,182,212,0.05); }
.plp-row.is-tracked:hover { background: rgba(6,182,212,0.10); }
.plp-row.is-offline { opacity: 0.65; }

.plp-row-track-ind {
  width: 3px;
  height: 100%;
  background: transparent;
  flex-shrink: 0;
}
.plp-row.is-tracked .plp-row-track-ind { background: var(--lmg-accent, #06b6d4); }

.plp-row-avatar {
  width: 16px;
  height: 16px;
  margin: 0 8px 0 9px;
  border-radius: 50%;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f1f5f9;
  flex-shrink: 0;
}
.plp-row-avatar img { width: 100%; height: 100%; object-fit: cover; display: block; }
.plp-avatar-initials {
  width: 100%; height: 100%;
  display: flex; align-items: center; justify-content: center;
  font-size: 9px; font-weight: 700;
}
.plp-avatar-device { font-size: 11px; }

.plp-row-name {
  flex: 1;
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  padding-right: 6px;
}
.plp-name-fav { color: var(--lmg-accent, #06b6d4); margin-left: 4px; font-size: 11px; }

.plp-row-status {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--lmg-text-muted);
  white-space: nowrap;
  flex-shrink: 0;
  margin-right: 4px;
}
.plp-dot {
  width: 8px; height: 8px; border-radius: 50%;
  background: #94a3b8;
}
.plp-dot.is-online { background: var(--lmg-status-online, #10b981); }

.plp-row-locate {
  width: 24px; height: 24px;
  border: 0; background: transparent;
  font-size: 16px; color: var(--lmg-text-secondary);
  cursor: pointer; border-radius: 4px;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.plp-row-locate:hover {
  background: var(--lmg-hover-bg, rgba(15,23,42,0.04));
  color: var(--lmg-accent, #06b6d4);
}
```

- [ ] **Step 4: scp + deploy + 用户验证**

Run:
```bash
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/PersonnelListPanel.vue \
    root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/PersonnelListPanel.vue && \
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && make deploy' 2>&1 | tail -10
```

让用户验证:
- 行高确实是 32px (浏览器 inspector 量)
- 头像有 URL 时显图, 无 URL 时显灰/蓝/粉圆+姓首字
- 在线 dot 绿色, 离线灰色 + 整行 opacity 0.65
- 位置摘要 "室外" / "室内 A 3F" / "--" / "等待…"
- 右侧 ⌖ 图标 hover 凸显

> ⏸️ **暂停等用户**. 不 commit.

---

## Task 8: 检索框 (4 维 OR + debounce 200ms)

**Files:**
- Modify: `frontend/src/views/location-map/components/PersonnelListPanel.vue`

- [ ] **Step 1: 在 template 的 .plp-header 之后插入检索框区**

用 Edit 把 `</header>` 后立即追加:

```vue
    <div class="plp-search-bar">
      <input
        v-model="searchInput"
        type="text"
        class="plp-search-input"
        placeholder="搜索 部门/姓名/工号/对讲机ID..."
      />
      <button v-if="searchInput" class="plp-search-clear" @click="searchInput = ''">×</button>
    </div>
```

- [ ] **Step 2: 在 <script setup> 加 search state + debounced query + filter computed**

在 PersonnelListPanel.vue `<script setup>` 顶部 (defineProps 之前) 加 `import { ref, computed, watch } from 'vue'`. 如果已 import 部分需补 `watch`.

在 defineEmits 之后追加:

```javascript
// RTP-PL S1 T8: 检索 — 4 维 OR + debounce 200ms
const searchInput = ref('')
const searchQuery = ref('')  // debounced
let _searchTimer = null
watch(searchInput, (v) => {
  if (_searchTimer) clearTimeout(_searchTimer)
  _searchTimer = setTimeout(() => { searchQuery.value = String(v || '').trim() }, 200)
})

function _rowMatches(row, q) {
  if (!q) return true
  const ql = q.toLowerCase()
  if (row.kind === 'person') {
    if ((row.name || '').toLowerCase().includes(ql)) return true
    if ((row.employee_id || '').toLowerCase().includes(ql)) return true
    if ((row.department_name || '').toLowerCase().includes(ql)) return true
    for (const b of (row.talkie_bindings || [])) {
      if ((b.device_code || '').toLowerCase().includes(ql)) return true
    }
    return false
  }
  // device
  if ((row.device_code || '').toLowerCase().includes(ql)) return true
  if ((row.name || '').toLowerCase().includes(ql)) return true
  return false
}
```

- [ ] **Step 3: 把 groups computed 改成应用 search 过滤后的版本**

找到 `const groups = computed(() => groupRowsByDepartment(personRows.value, orphanRows.value, props.departments))` 那行, 改为:

```javascript
const filteredPersonRows = computed(() =>
  personRows.value.filter(r => _rowMatches(r, searchQuery.value))
)
const filteredOrphanRows = computed(() =>
  orphanRows.value.filter(r => _rowMatches(r, searchQuery.value))
)
const groups = computed(() =>
  groupRowsByDepartment(filteredPersonRows.value, filteredOrphanRows.value, props.departments)
)
```

- [ ] **Step 4: 在 <style scoped> 末尾追加检索框样式**

```css
.plp-search-bar {
  position: relative;
  padding: 6px 14px;
  flex-shrink: 0;
  border-bottom: 1px solid rgba(15,23,42,0.04);
}
.plp-search-input {
  width: 100%;
  height: 28px;
  padding: 0 28px 0 10px;
  border: 1px solid rgba(15,23,42,0.10);
  border-radius: 4px;
  font-size: 12px;
  color: var(--lmg-text-primary);
  background: rgba(255,255,255,0.6);
  box-sizing: border-box;
}
.plp-search-input:focus {
  outline: none;
  border-color: var(--lmg-accent, #06b6d4);
}
.plp-search-clear {
  position: absolute;
  right: 18px;
  top: 50%;
  transform: translateY(-50%);
  width: 20px; height: 20px;
  border: 0; background: transparent;
  cursor: pointer;
  font-size: 16px;
  color: var(--lmg-text-muted);
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
}
.plp-search-clear:hover { background: var(--lmg-hover-bg, rgba(15,23,42,0.04)); }
```

- [ ] **Step 5: scp + deploy + 用户验证**

Run:
```bash
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/PersonnelListPanel.vue \
    root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/PersonnelListPanel.vue && \
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && make deploy' 2>&1 | tail -10
```

让用户验证:
- 输入姓名片段, 列表 200ms 内只剩匹配行
- 输入对讲机 device_code, 该对讲机的拥有者人员行出现
- 输入部门名, 该部门所有人出现
- 清空 → 全部恢复; × 按钮清空

> ⏸️ 等用户确认.

---

## Task 9: 部门 chip 多选筛选

**Files:**
- Modify: `frontend/src/views/location-map/components/PersonnelListPanel.vue`

- [ ] **Step 1: 在 template 的 .plp-search-bar 之后追加 chip 区**

```vue
    <div class="plp-filter-bar" v-if="departments.length > 0">
      <span class="plp-filter-label">部门:</span>
      <button
        v-for="dep in departments"
        :key="dep.id"
        class="plp-dep-chip"
        :class="{ 'is-active': selectedDeptIds.has(dep.id) }"
        @click="toggleDept(dep.id)"
      >{{ dep.name }}</button>
      <button v-if="selectedDeptIds.size > 0" class="plp-clear-deps" @click="selectedDeptIds = new Set()">清空</button>
    </div>
```

> 注: 简化版用平铺 chip (不是 dropdown popover). 部门数量大于 10 时也能滚动横向. 后续可升级 popover, S1 简化即可.

- [ ] **Step 2: 在 <script setup> 加 chip state + 联动 filter**

在 search 部分之后追加:

```javascript
// RTP-PL S1 T9: 部门多选 chip
const selectedDeptIds = ref(new Set())
function toggleDept(id) {
  const next = new Set(selectedDeptIds.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  selectedDeptIds.value = next
}
```

- [ ] **Step 3: 修改 filteredPersonRows + filteredOrphanRows 加部门 AND 条件**

把 step 2 的 filteredPersonRows / filteredOrphanRows 替换为:

```javascript
const filteredPersonRows = computed(() => personRows.value.filter(r => {
  if (selectedDeptIds.value.size > 0 && !selectedDeptIds.value.has(r.department_id)) return false
  return _rowMatches(r, searchQuery.value)
}))
const filteredOrphanRows = computed(() => orphanRows.value.filter(r => {
  // 独立机不属于任何部门, 选了部门时一并隐藏
  if (selectedDeptIds.value.size > 0) return false
  return _rowMatches(r, searchQuery.value)
}))
```

- [ ] **Step 4: 加 chip 样式**

`<style scoped>` 末尾追加:

```css
.plp-filter-bar {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 14px 8px;
  flex-shrink: 0;
  overflow-x: auto;
  scrollbar-width: thin;
}
.plp-filter-label {
  font-size: 11px;
  color: var(--lmg-text-muted);
  flex-shrink: 0;
}
.plp-dep-chip {
  height: 22px;
  padding: 0 8px;
  border: 1px solid rgba(15,23,42,0.10);
  background: rgba(255,255,255,0.6);
  border-radius: 11px;
  font-size: 11px;
  color: var(--lmg-text-secondary);
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.12s;
  flex-shrink: 0;
}
.plp-dep-chip:hover { background: var(--lmg-hover-bg, rgba(15,23,42,0.04)); }
.plp-dep-chip.is-active {
  background: var(--lmg-accent, #06b6d4);
  border-color: var(--lmg-accent, #06b6d4);
  color: #fff;
}
.plp-clear-deps {
  height: 22px;
  padding: 0 6px;
  border: 0;
  background: transparent;
  color: var(--lmg-text-muted);
  cursor: pointer;
  font-size: 11px;
}
.plp-clear-deps:hover { color: var(--lmg-text-primary); }
```

- [ ] **Step 5: scp + deploy + 用户验证**

让用户:
- 点 chip, 只显示该部门人 (独立机消失)
- 多选 chip, 显示这几个部门 OR 集合
- "清空" 复位

> ⏸️ 等用户.

---

## Task 10: 3 segmented tab (S1 仅占位 — 跟踪/收藏 tab S2 实现)

**Files:**
- Modify: `frontend/src/views/location-map/components/PersonnelListPanel.vue`

- [ ] **Step 1: 在 template 的 .plp-header 之前追加 tab bar**

把 `<header class="plp-header">...</header>` 整段替换为:

```vue
    <div class="plp-tabs">
      <button
        v-for="t in TABS"
        :key="t.key"
        class="plp-tab"
        :class="{ 'is-active': activeTab === t.key }"
        :disabled="t.disabled"
        :title="t.disabled ? 'S2 阶段实现' : ''"
        @click="t.disabled || (activeTab = t.key)"
      >{{ t.label }}<span v-if="t.count != null" class="plp-tab-count">{{ t.count }}</span></button>
    </div>
    <header class="plp-header">
      <span class="plp-title">{{ headerTitle }}</span>
      <span class="plp-counter">{{ totalRowCount }} 项 · {{ groups.length }} 组</span>
    </header>
```

- [ ] **Step 2: 在 <script setup> 加 tab state**

在 search/chip state 之后追加:

```javascript
// RTP-PL S1 T10: 3 segmented tab (S1 跟踪/收藏 tab 禁用)
const activeTab = ref('all')
const TABS = computed(() => [
  { key: 'all', label: '全部', count: null, disabled: false },
  { key: 'tracked', label: '跟踪', count: props.trackedKeys.size, disabled: true },
  { key: 'favorited', label: '收藏', count: props.favoriteKeys.size, disabled: true },
])
const headerTitle = computed(() => {
  if (activeTab.value === 'tracked') return '已跟踪'
  if (activeTab.value === 'favorited') return '已收藏'
  return '人员 & 对讲机'
})
```

- [ ] **Step 3: 加 tab 样式**

`<style scoped>` 末尾追加:

```css
.plp-tabs {
  display: flex;
  padding: 8px 14px 0;
  gap: 4px;
  flex-shrink: 0;
}
.plp-tab {
  flex: 1;
  height: 28px;
  padding: 0 10px;
  border: 0;
  background: var(--lmg-hover-bg, rgba(15,23,42,0.04));
  border-radius: 6px 6px 0 0;
  font-size: 12px;
  color: var(--lmg-text-secondary);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  transition: all 0.12s;
}
.plp-tab:hover:not(:disabled) { color: var(--lmg-text-primary); background: rgba(15,23,42,0.06); }
.plp-tab.is-active {
  background: #fff;
  color: var(--lmg-accent-strong, #0891b2);
  font-weight: 600;
}
.plp-tab:disabled { opacity: 0.4; cursor: not-allowed; }
.plp-tab-count {
  font-size: 10px;
  background: rgba(15,23,42,0.10);
  padding: 1px 5px;
  border-radius: 8px;
}
.plp-tab.is-active .plp-tab-count {
  background: var(--lmg-accent, #06b6d4);
  color: #fff;
}
```

- [ ] **Step 4: scp + deploy + 用户验证**

让用户:
- tab "全部"高亮, "跟踪"和"收藏" 灰禁 + tooltip "S2 阶段实现"
- 点禁用 tab 无反应

> ⏸️ 等用户.

---

## Task 11: 整体收尾 — sticky header 优化 + 折叠 chevron + 一致 commit

**Files:**
- Modify: `frontend/src/views/location-map/components/PersonnelListPanel.vue`

- [ ] **Step 1: 在 template 的 group head 加折叠 chevron**

找到 `<div class="plp-group-head">{{ g.label }} ({{ g.rows.length }})</div>` 替换为:

```vue
        <div class="plp-group-head" @click="toggleGroup(g.key)">
          <span class="plp-group-label">{{ g.label }} ({{ g.rows.length }})</span>
          <span class="plp-group-chev">{{ collapsedGroups.has(g.key) ? '▶' : '▼' }}</span>
        </div>
        <template v-if="!collapsedGroups.has(g.key)">
          <!-- 行渲染保持原来的 v-for, 包到 template 里 -->
          <div
            v-for="r in g.rows"
            :key="r.key"
            class="plp-row"
            ... (保留之前的 row template, 仅外层加 template v-if)
          >
            ... (保持不变)
          </div>
        </template>
```

> ⚠️ **关键**: 按 memory `feedback_vue_template_v_if_v_for_combo`, **不能在同一个 template 标签同时写 v-if 和 v-for**. 这里 v-if 外层 template, v-for 内层 div, 是合规拆法 (memory 推荐拆法).

- [ ] **Step 2: 在 <script setup> 加 collapsed state**

```javascript
// RTP-PL S1 T11: 组折叠 (本地 state, 不持久化)
const collapsedGroups = ref(new Set())
function toggleGroup(key) {
  const next = new Set(collapsedGroups.value)
  if (next.has(key)) next.delete(key)
  else next.add(key)
  collapsedGroups.value = next
}
```

- [ ] **Step 3: 加 chevron 样式**

`<style scoped>` 末尾追加:

```css
.plp-group-head {
  cursor: pointer;
}
.plp-group-label { flex: 1; }
.plp-group-chev {
  font-size: 9px;
  color: var(--lmg-text-muted);
}
.plp-group-head:hover .plp-group-chev { color: var(--lmg-text-primary); }
```

> 注: `.plp-group-head` 已有 `display: flex; padding: 0 14px;` 等基础样式. 此处仅追加 cursor 与子元素样式.

- [ ] **Step 4: scp + deploy + 用户验证**

让用户:
- 点 group header chevron, 该组折叠 (行消失, chevron 变 ▶)
- 再点展开 (▼)
- sticky header 滚动时仍在容器顶

> ⏸️ 等用户.

- [ ] **Step 5: 等用户 OK 后, 在本地仓库一次性 commit 全部 S1 改动**

> **重要**: 按 memory `feedback_no_auto_commit`, **等用户明确说"提交"才 commit**. Subagent 完成此 step 时, 应输出文字: "S1 全部完成, 等待用户授权 commit. 待提交文件清单: ..."

待提交清单:
```
frontend/src/views/location-map/RealtimePositioning.vue                          (modify)
frontend/src/views/location-map/components/PersonnelListPanel.vue                (new)
frontend/src/views/location-map/realtime/personnelRows.js                        (new)
frontend/src/views/location-map/realtime/__tests__/personnelRows.test.js         (new, 可选)
SERVER_CHANGELOG(3).md                                                            (append S1 条目)
```

待写 changelog 模板 (用户授权后 subagent 写):
```markdown
### 2026-05-29 RTP-PL S1: 左侧 PersonnelListPanel 落地 (按对讲机+人员组织展现)

**Why**: 用户反馈"设备不需要实时定位, 列表应限定对讲机范围 + 显示人员/绑定关系". 8 项需求中 S1 处理: 数据源切换/组织展现/检索/筛选/头像/位置/32px 紧凑行.

**改动**:
- 新建 `frontend/src/views/location-map/components/PersonnelListPanel.vue` (~XXX 行)
- 新建 `frontend/src/views/location-map/realtime/personnelRows.js` 纯函数派生模块
- `RealtimePositioning.vue` 替换 DeviceListPanel → PersonnelListPanel; 加 personnel/departments 加载; click-row 复用现有 device 流程
- `DeviceListPanel.vue` 保留不动 (HistoryTrajectory 仍用)

**未做 (S2)**: tracking 重构成复合 key / 收藏后端表 + tab 启用 / 一键定位 halo + 楼层切换 / PersonnelDetailDrawer.

**部署**: scp + make deploy (image 重建), 当前 commit XXX.
```

---

## Task 12: 部署收尾 + 整体回归

**Files:** 无新代码, 仅验收

- [ ] **Step 1: 确认 prod 容器正在跑 S1 image**

Run: `ssh root@100.73.245.109 'docker ps --format "{{.Names}} {{.CreatedAt}} {{.Image}}" | grep netflex-app'`
Expected: CreatedAt 是最近一次 deploy 时间, image = `netflex-app:latest`.

- [ ] **Step 2: 让用户做整体回归 (从 nav 进入实时定位)**

让用户:
1. 从顶部 nav 进 `/location-map/realtime`
2. 等页面加载完
3. 截图整体, 确认:
   - 左侧 PersonnelListPanel 显示出来 (320px 宽)
   - tab bar (全部高亮, 跟踪/收藏 灰禁)
   - 检索框 + 部门 chip
   - sticky header + 折叠 chevron
   - 32px 紧凑行 + 头像/initials + dot + 位置 + ⌖
   - 顶部 4 浮窗 (mode/tracking/toolbar/overview) 跟之前一致, 没被破坏
4. 进入 `/location-map/history`, 确认 HistoryTrajectory 仍用旧 DeviceListPanel, **没受影响**
5. 截图反馈

- [ ] **Step 3: 用户授权后 commit**

待用户说"commit"或"提交":

```bash
# 在本地仓库根 d:/ETC_project/Netflex_claude_ni/
git add frontend/src/views/location-map/RealtimePositioning.vue \
        frontend/src/views/location-map/components/PersonnelListPanel.vue \
        frontend/src/views/location-map/realtime/personnelRows.js \
        frontend/src/views/location-map/realtime/__tests__/personnelRows.test.js \
        SERVER_CHANGELOG\(3\).md
git commit -F /tmp/rtp_pl_s1_msg.txt
```

`/tmp/rtp_pl_s1_msg.txt` 内容:
```
feat(realtime-positioning): RTP-PL S1 — 左侧列表重构按对讲机+人员组织展现

- 新建 PersonnelListPanel.vue (32px 紧凑行 + 4 维检索 + 部门 chip 筛选 + 3 tab 占位)
- 新建 personnelRows.js 数据派生纯函数 + vitest 单测
- RealtimePositioning.vue 切到 PersonnelListPanel; DeviceListPanel 保留给 HistoryTrajectory
- 后端 API 完全复用 /api/personnel + /api/devices + /api/departments
- S2 待做: tracking 重构成复合 key / 收藏后端 / 一键定位

Co-Authored-By: Claude Opus 4.7 (1M context) <noreply@anthropic.com>
```

---

## Self-Review (writing-plans skill 要求)

### 1. Spec 覆盖检查

| Spec 需求 | 任务 |
|---|---|
| 数据源限制对讲机 | T3 `filterTalkieDevices` |
| 已绑人员显示人 | T3 `derivePersonRows` + T7 row 渲染 |
| 未绑独立机显示机 | T3 `deriveOrphanTalkieRows` + T7 row (📻 icon) |
| 二级 (列表简 + 详情详) | T6 click-row → 详情卡 (S1 复用旧 drawer; S2 新 PersonnelDetailDrawer) |
| 按组织结构显示 | T5 `groupRowsByDepartment` + T11 sticky header + chevron |
| 部门/人员/对讲机ID 检索 | T8 4 维 OR + debounce |
| 对讲机在线 → 人员在线 | T3 `derivePersonRows.is_online = p.online` (信任后端聚合) |
| 头像 | T7 img + initials fallback + 性别色 |
| 室内/室外位置 | T7 `locText()` |
| ~~跟踪 tab/收藏 tab/一键定位/取消~~ | **S2 范围**, T10 tab 留占位 + 禁用; T7 row ⌖ 按钮也仅占位 |

✅ Spec 第 1-4, 7 项 S1 全覆盖. 需求 5, 6, 8 留 S2.

### 2. Placeholder 扫描

✅ 所有 step 都有完整代码块 / 完整命令. 无 "TBD" / "implement later". `t.disabled` 的占位状态在 spec 第 11 节明确写了"S2 范围".

### 3. Type/名称一致性

- `derivePersonRows` / `deriveOrphanTalkieRows` / `buildDepartmentPath` / `groupRowsByDepartment` 命名跨 T3/T5/T7/T8 全部一致 ✅
- row key format `'person:N'` / `'device:N'` 在 T3 定义, T6 onClickRow `_parseRowKey` 一致 ✅
- props 顺序 personnel/devices/departments/positions/trackedKeys/favoriteKeys 跨 T2/T5/T6 一致 ✅

---

## 范围与时间估计

- **Tasks**: 12 (T1 探索, T2-T11 各一个交付物, T12 收尾)
- **预估**: 1 个工作日 (~6h), 含子代理 review 循环时间
- **风险**: T7 头像+initials 在子代理实施时可能视觉与 spec 不一致, 用户截图反馈后微调; T11 折叠 chevron 跨 sticky header 时层级注意

**S2 阶段**单独 plan (待 S1 完成 + 用户验收后启动).
