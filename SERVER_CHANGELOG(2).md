# SERVER_CHANGELOG (2)

服务器 (192.168.2.69 / 100.73.245.109) 上的所有改动按时间倒序记录. 每次 `make deploy` 完成必更新.

> 上一卷见 `SERVER_CHANGELOG.md` (截止 2026-05-01 H.7+ alias 身份 + 多 sheet IO + 操作记录).

格式:
```
## YYYY-MM-DD <commit-sha-short> <一句话标题>
- 动了什么
- 为什么动
- 验证方式
```

---

## 2026-05-01 eaf87aa v4 表格规范双态架构终态 (v4.0+v4.1+v4.2+v4.3)

**抓手**: v4.2 上线后用户反馈设备管理两表"操作列内容/表头没有左对齐, 列宽太宽"。审计确认 `.dev-tbl .col-ops { width: 15%; text-align: right }` 是元凶, 列宽 234px 单纯放 4 个文字按钮浪费空间, 且 `text-align: right` 让表头/单元格都右对齐, 与全表 left-align 风格不一致。

### 双表统一修法

```css
/* 之前 */
.dev-tbl .col-ops { width: 15%; text-align: right; }

/* 现在 */
.dev-tbl .col-ops { width: 11%; }     /* text-align 继承默认 left */
```

### 释放出的 4% 重新分配 (各表均维持 100%)

**白名单 12 列**:
- 设备别名 12 → 14 (内容信息密度高的列加宽)
- 能力 16 → 17 (chip 容器空间)
- 状态 6 → 7 (badge 适度加宽)

**陌生访问 9 列**:
- 来源 23 → 25 (edge-gateway · channel_machine 类长字串)
- 设备 IP 14 (微调)
- 处理状态 10 → 11 (badge 适度加宽)

### Playwright 实测验证

| 表 | 操作列宽改前 | 改后 | 对齐 |
|---|---|---|---|
| 白名单 | 234px (右) | **172px (左)** | ✅ "详情 编辑 位置 删除" 4 按钮左对齐 |
| 陌生访问 | 234px (右) | **172px (左)** | ✅ "转正 忽略 详情" 3 按钮左对齐 |

`text-align` computed 验证:
- `ops_th_align: "left"` ✓
- `ops_th_w: 172` (vs 之前 234, 缩 62px) ✓
- table_w: 1561 = 容器, 无横向滚动条 ✓

### 部署校验

`make build-fe` (1.17s) → `docker cp frontend/dist/. netflex-app:/app/frontend/dist/` → curl md5 vs disk md5 ✅ HASH MATCH。

### 文件清单

- `frontend/src/views/Devices.vue` (col-ops 删 text-align:right + 11%, 12/9 列 % 重分到 100)

---

## 2026-05-01 v4.2 显式 inline width — 解决拖列压缩兄弟列 + 子像素溢出

**抓手**: v4 上线后用户实测 (1) 设备白名单/陌生访问初始仍出横向滚动条, (2) 陌生访问复选框前有空列, (3) 拖宽某列时兄弟列被压缩。审计三级根因, 一次性闭环。

### 三个根因 + 三个修法

#### 根因 1: 子像素累积溢出

12 列 % 总和 100% 时, 浏览器 round 每列后总宽 = 1564px > 容器 1561px (溢出 3px), 触发 `overflow-x: auto` 出滚动条。

**修法**: `.nf-table-wrap` 默认 `overflow-x: hidden`, 解锁后切 `overflow-x: auto`。directive `unlockTable()` 给父级 wrap 加 `.nf-wrap-unlocked` 类。

```css
.nf-table-wrap { overflow-x: hidden; }                       /* 锁定: 子像素溢出全 hide */
.nf-table-wrap.nf-wrap-unlocked { overflow-x: auto; }        /* 解锁: 用户拖出滚动条 */
```

#### 根因 2: 陌生访问复选框前空列

`<th class="col-unread"></th>` 是"未读小红点"指示列, 但 thead 无文字 + 当前数据无未读 → 视觉 100% 空白。

**修法**: 删除 col-unread 列, 把 unread-dot 移到 col-ip-rej 单元格前缀:

```html
<!-- 之前 -->
<td class="col-unread"><span v-if="isUnread(r)" class="unread-dot" /></td>
<td class="col-ip-rej">{{ r.ip }}</td>

<!-- 现在 -->
<td class="col-ip-rej">
  <span v-if="isUnread(r)" class="unread-dot" />{{ r.ip }}
</td>
```

陌生访问从 10 列减为 9 列, 百分比重新分配到 100% (ip-rej 11→13, source-rej 22→23, count 6→7, rej-status 9→10)。`.unread-dot` 加 `margin-right: 6px + vertical-align: middle` 适应内联前缀。

#### 根因 3: 拖列压缩兄弟列

`.nf-table-wrap > table.nf-unlocked { width: auto }` 在浏览器 layout 时被算成 "fit-content of parent" (= 容器宽), 不是 "sum of children"。即使 ths 设了 inline px 宽, table 总宽仍被锁定 1561, 拖某列变宽 → 浏览器主动压缩兄弟列腾空间。

**修法**: directive **显式给 table 设 inline `style.width = ∑ths`**, 绕开 `width: auto` 的 shrink-to-fit 行为。

```js
function unlockTable(table) {
  let total = 0
  table.querySelectorAll('thead th').forEach(th => {
    if (!th.style.width) th.style.width = Math.max(40, Math.round(th.getBoundingClientRect().width)) + 'px'
    total += parseInt(th.style.width, 10)
  })
  table.style.width = total + 'px'             // ← 关键: 显式总宽
  table.classList.add(UNLOCK_CLASS)
  table.parentElement?.classList.add('nf-wrap-unlocked')
}
function syncTableWidth(table) {
  let total = 0
  table.querySelectorAll('thead th').forEach(t => total += parseInt(t.style.width, 10) || 0)
  if (total > 0) table.style.width = total + 'px'
}
// onMove 末尾调 syncTableWidth(table) 实时跟随
```

#### 附带修复: LS key 污染

发现 Devices.vue 白名单和陌生访问表共用 `v-data-table="'devices-whitelist'"` 同一 key, LS 互相污染 (白名单解锁过, 陌生访问也命中同 LS 进解锁态)。分离为:
- 白名单: `'devices-whitelist'`
- 陌生访问: `'devices-stranger'`
- 操作记录: `'devices-op-log'` (从 `'devices-aux'` 拆出)

### Playwright 实测验证 (浏览器实景)

```
拖前 (锁定态):
  table_w=1561, wrap_overflowX=hidden, wrap_scrollW-clientW=3 (子像素 hide ✓)
  col-name w=187

拖 col-name +200px (mousedown→mousemove→mouseup):
  table_classes="dev-tbl nf-unlocked"
  wrap_classes="nf-table-wrap nf-wrap-unlocked"
  wrap_overflowX="auto"
  table_inline_w="1761px"          ← 显式总宽 = ∑列宽
  table_w=1761                     ← 真增长 200
  col-name w=387                   ← target +200 ✓
  兄弟列波动 ≤9px                  ← round 误差, 不再被强制压缩
  wrap_scrollW=1764, clientW=1561  ← 容器出滚动条 (溢出 203px) ✓
```

### 部署校验

`make build-fe` (1.16-1.22s) → `docker cp frontend/dist/. netflex-app:/app/frontend/dist/` → curl md5 vs disk md5 ✅ HASH MATCH。

### 文件清单

- `frontend/src/composables/nf-data-table.js` (v4.2 unlockTable + syncTableWidth + onMove)
- `frontend/src/assets/nf-data-table.css` (overflow-x:hidden 默认 + nf-wrap-unlocked 解锁)
- `frontend/src/views/Devices.vue` (col-unread 列删除 + unread-dot 前缀 + LS key 分离)
- 文档同步: `docs/frontend-table-spec.md` + 本地 `D:\ETC_project\Netflex_claude_ni\`

---

## 2026-05-01 v4 双态架构 — 锁定态零滚动条 + 解锁态拖谁谁变

**抓手**: 上一批次 (fa6d672) 落地后用户反馈"表格初始就有横向滚动条很丑, 而且拖列会压兄弟列"。审计根因 — `width: max-content` 让总宽 = ∑列宽, 内容总长一超容器就出滚动条, 与拖拽无关。这是策略层错误, 不是参数问题。

### 顶层重构: 双态架构

| 状态 | CSS | 触发 | 行为 |
|---|---|---|---|
| 🔒 **锁定态** (初始) | `width: 100%; table-layout: fixed` + cell ellipsis | 默认 | 表格 = 容器宽, 内容截断, **零横向滚动条** |
| 🔓 **解锁态** | `width: auto; min-width: 100%; table-layout: auto` + th 显式 px | directive `unlockTable()` 在首次 startResize / LS 命中时触发 | 拖谁谁变, 兄弟列不动, 总宽超容器出滚动条 |

### directive v4 关键改动

`nf-data-table.js`:
- 新增 `unlockTable(table)`: 快照所有 th 当前 `getBoundingClientRect().width` 成 px 内联, 加 `.nf-unlocked` 类
- `startResize` 入口先调 `unlockTable(table)`, 之后该列拖动只影响自己
- `applyStoredWidths` 命中持久化值时也调 `unlockTable(table)` (LS 恢复 ≈ 用户已拖过)

### 视图层 layout 规则全部移交全局

清理了 9 个视图共 10 处和全局规范冲突的局部 layout 规则:

| 文件 | 清理内容 |
|---|---|
| Devices.vue | `.dev-tbl { table-layout: auto; width: max-content; min-width: 100%; }` 整行删 |
| Drivers.vue | 同款 layout 行删 |
| FloorBatchWizard.vue | `.data-table { width:max-content; ...; table-layout: auto; }` → 仅留 `border-collapse: collapse` |
| Gateways.vue | `table-layout: auto;` 行删 |
| OrgTreeTab.vue | `.data-table` + `.bind-table` 各一行 layout 清理 |
| ProductTypes.vue | layout 行删 |
| ProjectManagement.vue | `.data-table` layout 清理 |
| SystemsGateways.vue | layout 部分剥离, 保留 `border-collapse / font-size / box-sizing` |
| Users.vue | layout 行删 |

清理后视图层 0 个 `width: max-content` / 0 个 `table-layout` 出现, 全局唯一权威。

### 硬合规扫描 (CI / 审计可复制)

```bash
# 1. 视图层不得设置 width: max-content (这是锁定态被破坏的根因)
grep -rn 'width:\s*max-content' frontend/src/views/ frontend/src/components/ | grep -v '.bak'
# 期望: 0 行
# 2. 视图层不得设置 table-layout (任何值, 全交全局接管)
grep -rn 'table-layout:' frontend/src/views/ frontend/src/components/ | grep -v '.bak'
# 期望: 0 行
# 3. 所有 <table> 必有 v-data-table
grep -rn '<table' frontend/src/views/ | grep -v 'v-data-table'
# 期望: 0 行 (除注释/示例)
```

执行均为 **0 行**, 全合规。

### 部署校验

按 feedback_deploy_verify 流程:
- `make build-fe` 构建 (1.18s, dist/index-SevtR0PP.css)
- `docker cp frontend/dist/. netflex-app:/app/frontend/dist/` 同步 (零 downtime)
- curl http://localhost:5003 vs disk md5 比对 → ✅ HASH MATCH (`bd36e316f06c961a4087d073a0da4eef`)
- 上线 CSS 含 `.nf-table-wrap > table { table-layout: fixed; width: 100% }` + `.nf-unlocked { table-layout: auto; ... }`

### 文件清单

- 改动: `frontend/src/composables/nf-data-table.js` (v4 unlockTable), `frontend/src/assets/nf-data-table.css` (双态), 9 个视图 layout 清理
- 文档大改: `docs/frontend-table-spec.md` 新增 §二 双态架构 + §三 CSS 契约 (含禁令), 并同步本地 `D:\ETC_project\Netflex_claude_ni\`

---

## 2026-05-01 fa6d672 严格合规修复 — auto-wrap + 全局 fixed 清零

**抓手**: 上一批次 (07a0209) 落地后审计发现两类合规漏洞: (1) 9 张表 0 个 `.nf-table-wrap` 容器 (只改了 CSS, HTML 结构层未改), (2) 4 个视图仍有 `table-layout: fixed` 残留 (OrgTreeTab/Gateways/Users/FloorBatchWizard).

### 底层修法升级

- **directive v3 auto-wrap**: `nf-data-table.js` 在 mounted 时检测 parent 是否 `.nf-table-wrap`, 没有则插入 div 包裹; unmounted 时还原。模板层 0 改动, 16 张表自动获得三层规范结构。
- **新增 `.no-wrap` 修饰符** 给已手写容器的场景留口子。

### 合规清单二次扩展 (从 9 张 → 16 张)

| 新加入 | 文件 | key |
|---|---|---|
| 网关 (独立) | Gateways.vue | `gateways` |
| 用户管理 | Users.vue | `users` |
| 楼层批量向导 | FloorBatchWizard.vue | `floor-batch` |
| OrgTreeTab `.bind-table` 第 3 张 | OrgTreeTab.vue | `org-bind` |

### 残留 fixed 全部清零

- OrgTreeTab.vue `.data-table` (line 1219) → auto + max-content
- OrgTreeTab.vue `.bind-table` (line 1403) → 同上
- Gateways.vue → 同上
- Users.vue → 同上
- FloorBatchWizard.vue → 同上

### 硬合规扫描 (供 CI / 审计直接 copy)

```bash
# 1. 全局禁 fixed
grep -rn 'table-layout:\s*fixed' frontend/src/views/ frontend/src/components/ | grep -v '.bak'
# 期望: 0 行
# 2. 所有 <table> 必有 v-data-table
grep -rn '<table' frontend/src/views/ | grep -v 'v-data-table'
# 期望: 0 行 (除注释/示例)
```

执行后均为 **0 行**, 全合规。

### 文档同步本地

将 `docs/frontend-table-spec.md` 与 `SERVER_CHANGELOG(2).md` 同步到本地 `D:\ETC_project\Netflex_claude_ni\` 路径供查阅。

### 文件清单

- 改动: `frontend/src/composables/nf-data-table.js` (v3 auto-wrap), `frontend/src/views/OrgTreeTab.vue` `Gateways.vue` `Users.vue` `FloorBatchWizard.vue`
- 文档: `docs/frontend-table-spec.md` 大改 §九 覆盖清单 + 新增 §十一 工程文件位置

---

## 2026-05-01 07a0209 Sprint H.7+ — 全局表格规范统一

**抓手**: 把 6 个表格各自为政的样式碎片化拉通到一份规范, 所有数据表底层共用同一套 directive + CSS 契约. 列宽手动调整 + 溢出 tooltip + localStorage 持久化, 规范文件 `docs/frontend-table-spec.md` 沉淀.

### 一、问题清单 → 根因 → 修复

| 现象 | 根因 | 修法 |
|---|---|---|
| 组织构建人员列表列宽不能调 | OrgTreeTab.vue 表格未挂 directive | 挂 `v-data-table` (3 张表) |
| 网关详情驱动列表列宽不能调 | GatewayDetail.vue 同上 | 挂 `v-data-table` |
| 系统与网关多余横滚条 | table 默认 width 100% + 容器无 box-sizing | width 改 max-content + box-sizing border-box |
| 驱动仓库列全显示也有横滚条 | 同上 | 同上 |
| 设备白名单/陌生访问拖列压缩其他列 | `table-layout: fixed` 强制总宽固定 | 全部改 `table-layout: auto` + max-content |
| 产品类型库分页档位错误 | NfPagination 默认 [20,30,50,100] | 改默认 [15,30,50,100] + default 15 |

### 二、底层组件升级 (`composables/nf-data-table.js` v2)

| 能力 | 实现 |
|---|---|
| 列宽手动调整 | th 自动注入 6px 拖拽手柄, mousedown→mousemove 写 `th.style.width` 像素 |
| 溢出 tooltip | mouseover 委托检测 scrollWidth > clientWidth 动态写 td.title |
| **localStorage 持久化** | `<table v-data-table="'unique-key'">` → 拖拽后保存到 `localStorage["nf-table-cols/<key>"]`, 刷新自动恢复 |
| MutationObserver | thead 子节点变化 (v-for 列数变) 自动重注入手柄 |
| 修饰符 | `.no-resize` 关 resize, `.no-tip` 关 tooltip |

### 三、CSS 契约 (`assets/nf-data-table.css`)

```css
.nf-table-wrap { width: 100%; overflow-x: auto; box-sizing: border-box; }
.nf-table-wrap > table { width: max-content; min-width: 100%; table-layout: auto; }
.nf-table-wrap td, .nf-table-wrap th { white-space: nowrap; }
.cell-ellipsis { max-width: 280px; overflow: hidden; text-overflow: ellipsis; }
```

**禁令**: 全项目不再写 `table-layout: fixed`. 已存在的 4 处全部替换为 `auto + width: max-content + min-width: 100%`.

### 四、覆盖范围 (9 张表 / 7 个视图)

| 视图 | key | 表数 |
|---|---|---|
| Devices.vue | `devices-whitelist` (×2) `devices-aux` (×2) | 4 |
| Drivers.vue | `drivers` | 1 |
| ProductTypes.vue | `product-types` | 1 |
| SystemsGateways.vue | `systems-gateways` | 1 |
| ProjectManagement.vue | `project-management` | 1 |
| OrgTreeTab.vue | `org-personnel` `org-bind` (×2) | 3 |
| GatewayDetail.vue | `gateway-detail` | 1 |

### 五、分页器统一

- `NfPagination.vue` 默认 `pageSize: 15`, `pageSizes: [15, 30, 50, 100]`
- 各视图 `pageSize = ref(20)` 改为 `ref(15)` (4 处: Devices/Drivers/ProductTypes/SystemsGateways)

### 六、其他 quirks 修复

- ProjectManagement 移除 `min-width: 1100px` 硬约束 (与 max-content 冲突)
- SystemsGateways 加 `box-sizing: border-box` 防 1-2px 误差产生横滚条

### 七、文档沉淀

- `docs/frontend-table-spec.md` 沉淀全套规范, 含三层结构、列宽契约、持久化 key 命名、视觉规范、新表接入清单
- 新加表必须在该文档 §九 "覆盖现状" 备案 key

### 验证方式

- 浏览器: 任意表拖列宽 → 容器横滚条出现, 其他列宽不变 → 刷新后保持
- bundle: `index-*.js` 含 `nf-col-resizer`, `nf-table-wrap` 全局 CSS 生效
- localStorage: `nf-table-cols/devices-whitelist` 等 key 写入

### 文件清单

- 改动: `frontend/src/composables/nf-data-table.js` `frontend/src/assets/nf-data-table.css` `frontend/src/components/NfPagination.vue` `frontend/src/views/Devices.vue` `frontend/src/views/Drivers.vue` `frontend/src/views/ProductTypes.vue` `frontend/src/views/SystemsGateways.vue` `frontend/src/views/ProjectManagement.vue` `frontend/src/views/OrgTreeTab.vue` `frontend/src/views/GatewayDetail.vue`
- 新增: `docs/frontend-table-spec.md` (规范文档), `SERVER_CHANGELOG(2).md` (本文件)
