# 前端表格规范 (frontend-table-spec)

> Sprint H.7+ v4 沉淀。所有数据表格 (whitelist/列表/详情子表) 必须遵循本规范。
> 新加表只需挂 `v-data-table` 即享 **双态布局** + 列宽拖拽 + 溢出 tooltip + localStorage 持久化 + 自动 wrap 容器。

---

## 一、最小用法 (新表零负担接入)

```html
<!-- 模板里只需一行: -->
<table v-data-table="'unique-key'">
  <thead><tr><th>列名</th>...</tr></thead>
  <tbody><tr><td>...</td></tr></tbody>
</table>
```

**directive 自动**:
1. 把 `<table>` 包进 `<div class="nf-table-wrap">` (auto-wrap, 无需手写)
2. 给每个 `<th>` 注入 6px 拖拽手柄
3. mouseover 委托检测 cell 溢出 → 动态写 `td.title`
4. 拖拽后保存列宽到 `localStorage["nf-table-cols/<key>"]`, 刷新自动恢复
5. **首次拖拽时切换到「解锁态」** (见下文双态架构)

---

## 二、双态架构 (v4 核心)

### 🔒 锁定态 (默认 / 初始渲染)

- `table-layout: fixed; width: 100%`
- 表格 = 容器宽，**永不出横向滚动条**
- 内容超列宽 → 单元格 ellipsis 截断
- hover 单元格 → directive 动态写 `td.title` 显示完整内容

### 🔓 解锁态 (首次拖列后)

- directive `unlockTable()` 在 `startResize` 第一次触发时:
  1. 快照所有 `<th>` 当前实际宽度成 px 内联宽 (`style.width = "Npx"`)
  2. 给 `<table>` 加 `.nf-unlocked` 类
- 切到 `width: auto; min-width: 100%; table-layout: auto`
- **拖谁谁变, 兄弟列不动**, 总宽超容器 → 容器横向滚动条出现
- 持久化命中时 (`applyStoredWidths` 应用了 LS 中保存的宽度) **自动进入解锁态**

---

## 三、CSS 契约 (全局生效, 在 nf-data-table.css)

```css
.nf-table-wrap {
  width: 100%;
  overflow-x: auto;
  overflow-y: visible;
  box-sizing: border-box;
}

/* 🔒 锁定态 (默认): 表格铺满容器, fixed-layout, cell ellipsis 兜底 */
.nf-table-wrap > table {
  width: 100%;
  table-layout: fixed;
  border-collapse: collapse;
}

/* 🔓 解锁态 (首次拖列触发): th 显式 px, auto-layout, 拖谁谁变 */
.nf-table-wrap > table.nf-unlocked {
  width: auto;
  min-width: 100%;
  table-layout: auto;
}

/* 单元格默认 nowrap + ellipsis (锁定态依赖此截断) */
.nf-table-wrap td,
.nf-table-wrap th {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.nf-table-wrap td.cell-wrap,
.nf-table-wrap th.cell-wrap {
  white-space: normal;
  overflow: visible;
  text-overflow: clip;
}
```

**禁令**:
1. **视图层不得设置** `width: max-content` / `min-width: 100%` / `table-layout: *` (无论 fixed 还是 auto), 一律由全局 `.nf-table-wrap > table` 接管
2. v-data-table 的 `<table>` 不得有内联 `style="width: ..."` (会越过全局规则破坏锁定态)

---

## 四、列宽行为契约

| 场景 | 行为 |
|---|---|
| 初始渲染 | 表格 = 容器宽, **零横向滚动条**; 长内容 td 自动 ellipsis 截断 |
| hover 截断的 cell | directive 动态注入 `td.title`, 浮窗显示完整内容 |
| 用户首次拖某列 | directive 调 `unlockTable()` → 快照所有 th px 宽 → 加 `.nf-unlocked` 类 |
| 用户拖宽某列 | 仅该列变宽, **其他列尺寸不变**, 总宽超容器 → 容器横滚条出现 |
| 用户拖窄某列 | 仅该列变窄, 总宽减少 (总宽 < 容器时 `min-width: 100%` 兜底) |
| 刷新页面 | 命中 LS 持久化值 → 应用宽度后 **直接进入解锁态** |
| `<th>` 数量变化 (v-for) | MutationObserver 自动重注入手柄 |

---

## 五、修饰符

| 修饰符 | 作用 |
|---|---|
| `.no-resize` | 关闭列宽拖拽 (表格保持永远锁定态) |
| `.no-tip` | 关闭溢出 tooltip |
| `.no-wrap` | 关闭自动包 `.nf-table-wrap` (用户已手写容器时) |

---

## 六、单元格策略

```html
<!-- 短文本: 直接放, 锁定态自动 ellipsis -->
<td>{{ value }}</td>

<!-- 操作列等不希望被截断: 加 .cell-wrap -->
<td class="cell-wrap">
  <button>详情</button> <button>编辑</button> <button>删除</button>
</td>

<!-- 显式控制 max-width 的旧用法 (兼容保留): -->
<td><div class="cell-ellipsis">{{ longText }}</div></td>
```

---

## 七、分页器

统一使用 `<NfPagination>`:

| Prop | 默认 |
|---|---|
| pageSize | **15** |
| pageSizes | **[15, 30, 50, 100]** |

各视图 `const pageSize = ref(15)`。

---

## 八、视觉规范

| 元素 | 样式 |
|---|---|
| thead 背景 | `#f9fafb` |
| thead 文字 | `#6b7280` 加粗 500 |
| td border-bottom | `#f3f4f6` |
| 行 hover | `#f9fafb` |
| 列分隔线 hover | 蓝色 `#93c5fd` 6px |
| 列分隔线拖拽中 | 实心蓝 `#2563eb` |
| th 拖拽中 | 浅蓝底 `#eff6ff` |

---

## 九、持久化 key 命名

格式 `<模块>-<场景>`, 全小写 + 连字符。存储位置 `localStorage["nf-table-cols/<key>"]`。

---

## 十、规范覆盖现状 (Sprint H.7+ v4 终态, 全 11 个视图 / 16 张表)

| 视图 | 文件 | 表数 | key |
|---|---|---|---|
| 设备管理 — 白名单 | Devices.vue | 2 | `devices-whitelist` |
| 设备管理 — 辅助 (导入结果/操作记录) | Devices.vue | 2 | `devices-aux` |
| 驱动仓库 | Drivers.vue | 1 | `drivers` |
| 产品类型库 | ProductTypes.vue | 1 | `product-types` |
| 系统与网关 | SystemsGateways.vue | 1 | `systems-gateways` |
| 项目信息 | ProjectManagement.vue | 1 | `project-management` |
| 组织构建 — 人员 | OrgTreeTab.vue | 1 | `org-personnel` |
| 组织构建 — 设备绑定 | OrgTreeTab.vue | 2 | `org-bind` |
| 网关详情 — 驱动子表 | GatewayDetail.vue | 1 | `gateway-detail` |
| 网关 (独立页) | Gateways.vue | 1 | `gateways` |
| 用户管理 | Users.vue | 1 | `users` |
| 楼层批量向导 | FloorBatchWizard.vue | 1 | `floor-batch` |

**硬合规扫描** (CI/审计可复制):
```bash
# 1. 视图层不得设置 width: max-content
grep -rn 'width:\s*max-content' frontend/src/views/ frontend/src/components/ | grep -v '.bak'
# 期望: 0 行

# 2. 视图层不得设置 table-layout (任何值)
grep -rn 'table-layout:' frontend/src/views/ frontend/src/components/ | grep -v '.bak'
# 期望: 0 行

# 3. 所有 <table> 必有 v-data-table
grep -rn '<table' frontend/src/views/ | grep -v 'v-data-table'
# 期望: 0 行 (除注释/示例)
```

---

## 十一、变更约束

- 修改本规范需要在 `SERVER_CHANGELOG(2).md` 沉淀
- 新增表必须在 §十 备案 key, 否则违规
- `v-data-table` directive 改动需向后兼容 (旧 key 仍可读)

---

## 十二、附录: 工程文件位置

| 文件 | 用途 |
|---|---|
| `frontend/src/composables/nf-data-table.js` | directive (双态切换 + auto-wrap + resize + tip + 持久化) |
| `frontend/src/assets/nf-data-table.css` | 全局 CSS (`.nf-table-wrap` / `.nf-unlocked` / `.cell-ellipsis` / 拖拽视觉) |
| `frontend/src/main.js` | 全局注册 `app.directive('data-table', vDataTable)` |
| `frontend/src/components/NfPagination.vue` | 分页器, 默认 [15,30,50,100] |
