# 前端表格规范 (frontend-table-spec)

> Sprint H.7+ 沉淀。所有数据表格 (whitelist/列表/详情子表) 必须遵循本规范。
> 新加表只需挂 `v-data-table` 即享列宽拖拽 + 溢出 tooltip + localStorage 持久化。

---

## 一、三层结构

```html
<div class="nf-table-wrap">
  <table v-data-table="'unique-key'" class="...">
    <thead><tr><th>列名</th>...</tr></thead>
    <tbody><tr><td>...</td></tr></tbody>
  </table>
</div>
```

| 层 | 职责 |
|----|------|
| `.nf-table-wrap` | 容器, `overflow-x: auto` 接住列宽溢出, 不允许 padding 干扰 |
| `<table v-data-table>` | 数据表本体, directive 注入 resize + tooltip + 持久化 |
| `<th>` / `<td>` | 列头与单元格 |

---

## 二、CSS 契约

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
  table-layout: auto;       /* 内容驱动列宽; 严禁 fixed */
  border-collapse: collapse;
}
```

**禁止**: `table-layout: fixed`, `table { width: 100% }` 单独使用 (会强制总宽固定, 拖列只能压缩其他列)。

---

## 三、列宽行为

| 场景 | 行为 |
|---|---|
| 初始渲染 | 列按内容自适应; 总宽 ≤ 容器 → 无横向滚动条 |
| 用户拖宽某列 | `th.style.width = px` → 总宽变大 → **容器自动出现横滚条**; 其他列宽度不变 |
| 用户拖窄某列 | 同上反向 |
| 刷新页面 | 应用 localStorage 中保存的列宽 (如挂了 key) |

---

## 四、v-data-table 用法

### 4.1 基础

```html
<table v-data-table>...</table>             <!-- 仅 resize+tip, 不持久化 -->
<table v-data-table="'devices-whitelist'">  <!-- 持久化, key 全局唯一 -->
```

### 4.2 修饰符

| 修饰符 | 作用 |
|---|---|
| `.no-resize` | 关闭列宽拖拽 |
| `.no-tip` | 关闭溢出 tooltip |

### 4.3 持久化 key 命名

格式 `<模块>-<场景>`, 全小写 + 连字符:
- `devices-whitelist`, `devices-stranger`, `devices-aux`
- `drivers`, `product-types`, `systems-gateways`
- `org-personnel`, `org-bind`, `gateway-detail`
- `project-management`

存储路径: `localStorage["nf-table-cols/<key>"] = { 列名: 像素宽度 }`

---

## 五、单元格策略

```html
<!-- 短文本: 直接放 -->
<td>{{ value }}</td>

<!-- 长文本 + ellipsis: wrapper 控制 -->
<td><div class="cell-ellipsis">{{ longText }}</div></td>
```

`directive` 自动在 `mouseover` 检测 `scrollWidth > clientWidth` → 设 `td.title = textContent`, 不溢出则不挂 title。

**全局 CSS** 已配:
```css
.nf-table-wrap td, .nf-table-wrap th { white-space: nowrap; }
.nf-table-wrap td.cell-wrap { white-space: normal; }   /* 个别需换行 */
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
| 列分隔线 hover | 蓝色 `#93c5fd` 6px 拖拽条 |
| 列分隔线拖拽中 | 实心蓝 `#2563eb` |
| th 拖拽中 | 浅蓝底 `#eff6ff` |

---

## 八、新表接入清单

新加一张数据表时:
1. 用 `<div class="nf-table-wrap">` 包裹
2. `<table v-data-table="'<unique-key>'">`
3. 不要写 `table-layout: fixed`
4. 列默认靠内容自适应, 想限制最大宽用 `<div class="cell-ellipsis">`
5. 用 `<NfPagination>` 管理分页
6. 在本规范"持久化 key 命名"小节追加 key 备案

---

## 九、规范覆盖现状 (Sprint H.7+)

| 视图 / 表 | key | 备注 |
|---|---|---|
| Devices.vue 设备白名单 / 陌生访问 (4 张) | `devices-whitelist` / `devices-aux` | dev-tbl + ir-table |
| Drivers.vue | `drivers` | drv-tbl |
| ProductTypes.vue | `product-types` | pt-tbl |
| SystemsGateways.vue | `systems-gateways` | gw-tbl |
| ProjectManagement.vue | `project-management` | data-table |
| OrgTreeTab.vue 人员 / 绑定 (3 张) | `org-personnel` / `org-bind` | data-table + bind-table |
| GatewayDetail.vue 驱动子表 | `gateway-detail` | t |

---

## 十、变更约束

- 修改本规范需要在 SERVER_CHANGELOG(2).md 沉淀
- 新增表必须在 §九 备案 key, 否则不允许 merge
- `v-data-table` directive 改动需向后兼容 (old key 仍可读)
