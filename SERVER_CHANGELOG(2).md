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

## 2026-05-01 (pending) Sprint H.7+ — 全局表格规范统一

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
