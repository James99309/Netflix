# 前端表格规范 (frontend-table-spec)

> Sprint H.7+ 沉淀。所有数据表格 (whitelist/列表/详情子表) 必须遵循本规范。
> 新加表只需挂 `v-data-table` 即享列宽拖拽 + 溢出 tooltip + localStorage 持久化 + 自动 wrap 容器。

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

---

## 二、CSS 契约 (全局生效, 在 nf-data-table.css)

```css
.nf-table-wrap {
  width: 100%;
  overflow-x: auto;
  overflow-y: visible;
  box-sizing: border-box;
}
.nf-table-wrap > table {
  width: max-content;       /* 总宽 = ∑th 宽度 */
  min-width: 100%;          /* 兜底铺满容器 */
  table-layout: auto;       /* 内容驱动列宽 */
  border-collapse: collapse;
}
```

**禁令**: `table-layout: fixed` 全项目禁用 (会强制总宽固定, 拖列只能压缩其他列)。

---

## 三、列宽行为契约

| 场景 | 行为 |
|---|---|
| 初始渲染 | 列按内容自适应; 总宽 ≤ 容器 → 无横向滚动条 |
| 用户拖宽某列 | `th.style.width = px` → 总宽变大 → **容器自动出现横滚条**; 其他列宽度不变 |
| 用户拖窄某列 | 同上反向 |
| 刷新页面 | 应用 localStorage 中保存的列宽 (key 命中时) |
| `<th>` 数量变化 (v-for) | MutationObserver 自动重注入手柄 |

---

## 四、修饰符

| 修饰符 | 作用 |
|---|---|
| `.no-resize` | 关闭列宽拖拽 |
| `.no-tip` | 关闭溢出 tooltip |
| `.no-wrap` | 关闭自动包 `.nf-table-wrap` (用户已手写容器时) |

---

## 五、单元格策略

```html
<!-- 短文本: 直接放 -->
<td>{{ value }}</td>

<!-- 长文本 + ellipsis: wrapper 控制 max-width -->
<td><div class="cell-ellipsis">{{ longText }}</div></td>
```

```css
.nf-table-wrap td, .nf-table-wrap th { white-space: nowrap; }
.nf-table-wrap td.cell-wrap { white-space: normal; }
.cell-ellipsis { max-width: 280px; overflow: hidden; text-overflow: ellipsis; }
```

---

## 六、分页器

统一使用 `<NfPagination>`:

| Prop | 默认 |
|---|---|
| pageSize | **15** |
| pageSizes | **[15, 30, 50, 100]** |

各视图 `const pageSize = ref(15)`。

---

## 七、视觉规范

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

## 八、持久化 key 命名

格式 `<模块>-<场景>`, 全小写 + 连字符。存储位置 `localStorage["nf-table-cols/<key>"]`。

---

## 九、规范覆盖现状 (Sprint H.7+ 终态, 全 11 个视图 / 16 张表)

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
# 1. 全局禁 fixed
grep -rn 'table-layout:\s*fixed' frontend/src/views/ frontend/src/components/ | grep -v '.bak'
# 期望: 0 行
# 2. 所有 <table> 必有 v-data-table
grep -rn '<table' frontend/src/views/ | grep -v 'v-data-table'
# 期望: 0 行 (除注释/示例)
```

---

## 十、变更约束

- 修改本规范需要在 `SERVER_CHANGELOG(2).md` 沉淀
- 新增表必须在 §九 备案 key, 否则违规
- `v-data-table` directive 改动需向后兼容 (旧 key 仍可读)

---

## 十一、附录: 工程文件位置

| 文件 | 用途 |
|---|---|
| `frontend/src/composables/nf-data-table.js` | directive 实现 (auto-wrap + resize + tip + 持久化) |
| `frontend/src/assets/nf-data-table.css` | 全局 CSS (.nf-table-wrap / .cell-ellipsis / 拖拽视觉) |
| `frontend/src/main.js` | 全局注册 `app.directive('data-table', vDataTable)` |
| `frontend/src/components/NfPagination.vue` | 分页器, 默认 [15,30,50,100] |
