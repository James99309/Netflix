# SERVER_CHANGELOG

服务器 (192.168.2.69 / 100.73.245.109) 上的所有改动按时间倒序记录. 每次 `make deploy` 完成必更新.

格式:
```
## YYYY-MM-DD <commit-sha-short> <一句话标题>
- 动了什么
- 为什么动
- 验证方式
```

---

## 2026-04-28 23b3ef0 设备管理模块 Sprint A→D 全量上线

**抓手**: 围绕"capability 标签系统"重构设备管理, 把后端字段、前端展示、设备生命周期 (待确认 → 转正) 拉通对齐.

### 提交清单 (按时间)

| commit | 内容 |
|--------|------|
| `fcd89fb` | A.1 schema: Device.source / gateway_id / last_seen_at / BLE 字段 (major/minor/tx_power/mac) + DeviceTypeDict 字典表 + ProductType.capabilities JSON + 12 capability 字典 |
| `6750590` | A.2-A.4 路由扩展 + capability 字段动态校验 (mobile_position 拒 indoor_pos / fixed_position 必带 indoor_pos / ble_locator 必带 major+minor) |
| `c353464` | A.6 产品库 PageLayout + Drawer 抽屉化 + frequency_range / transmit_power 结构化字段回填 |
| `364cb1d` | A.7 产品库 4 列拆分 (位置/蓝牙/通信/绑定) + 筛选 8 项 |
| `56de1c3` | A.8 产品库 4 项 bug 修复 (来源列 + col-cap-grp width + 删搜索) — 部分被 A.9 反推 |
| `c2dbd01` | A.9 真 bug 修复: `.cap-cell { display: flex }` 加 td 上破坏布局 + 双重分页改前端独立切片 |
| `431c84c` | A.10 搜索框加回 (因 A.9 拉全量, 改纯前端过滤) |
| `a27f07c` | B.1 设备列表加来源/能力两列 + 来源筛选 + 后端 source/capability filter |
| `415bd88` | B.2 抽屉化 DeviceDrawer.vue + capability 驱动动态字段显隐 + LEGACY_DEVICE_FIELDS 加 BLE |
| `9c259c7` | C.1 后端: pending list / match-suggestions / confirm / reject 4 端点 + POST 改 edge_gateway 默认 edge_pending |
| `3402f89` | C.2 PendingDevices.vue 待确认设备页 + 智能推荐 chip + 手选 picker (合并了 C.3 wizard) |
| `23b3ef0` | D 历史轨迹: GET /api/devices/<id>/trajectory + Trajectory.vue + AMap polyline + 时间轴 + 1×~16× 倍速 |

### 数据库迁移 (`_auto_migrate` 自动执行)
1. `devices` 表:
   - `source VARCHAR(20) DEFAULT 'manual_managed'`
   - `gateway_id INTEGER FK gateways.id`
   - `last_seen_at DATETIME`
   - `major / minor INTEGER` (BLE 信标)
   - `tx_power INTEGER` (RSSI@1m)
   - `mac_address VARCHAR(17)`
2. `product_types` 表:
   - `capabilities JSON DEFAULT '[]'`
   - `frequency_range VARCHAR(100)`
   - `transmit_power VARCHAR(50)`
3. 新表 `device_type_dict` (12 条字典: 信道机/对讲机/...)
4. 历史回填:
   - 86 个产品按名称模式自动打 capability 标签
   - frequency_range / transmit_power 从 spec 文本 regex 抽取

### API 新端点
| 方法 | 路径 | 用途 |
|------|------|------|
| GET | `/api/capabilities` | 12 capability 字典 |
| GET | `/api/device-types` | 设备类型字典 |
| GET | `/api/product-types?capability=&page_size=9999` | capability 过滤 + 全量拉取 |
| GET | `/api/devices?source=&capability=` | 来源 + 能力过滤 |
| GET | `/api/devices/pending` | 待确认设备列表 |
| GET | `/api/devices/<id>/match-suggestions` | 智能推荐型号 |
| POST | `/api/devices/<id>/confirm` | 转正 (要求 product_type_id) |
| POST | `/api/devices/<id>/reject` | 拒收 (软删) |
| GET | `/api/devices/<id>/trajectory?from=&to=&limit=` | 历史轨迹 |

### 前端新页面 / 组件
- `views/Trajectory.vue` 历史轨迹回放
- `views/PendingDevices.vue` 待确认设备
- `components/DeviceDrawer.vue` 设备抽屉 (capability 驱动动态字段)
- `components/ProductTypeDrawer.vue` 产品抽屉
- `views/ProductTypes.vue` 重写为 PageLayout + 抽屉 + 全量拉取 + 8 项筛选

### 部署踩坑 (写入记忆)
1. **A.7/A.8 上线时容器是 prod 模式 (镜像 baked-in dist), `make build-fe` 改 dist 不进容器** — 必须 `make deploy` rebuild image. 用户连续两次反馈"修复没生效". 沉淀: `feedback_deploy_verify.md`
2. **MainLayout 加 import 时正则误生 `Network,,` 双逗号** — vite 编译挂. 修复后已通. 沉淀提醒: 用 regex 改语法节点要兜底 trailing comma
3. **A.6 .cap-cell { display: flex } 加 td 上破坏 table 布局** — A.7 拆 5 列后忘删, 用户看到"chip 堆一团". 沉淀: `feedback_ui_class_with_css.md` 已记

### 已知留尾 (待用户提供具体反馈后处理)
- B.1 用户视觉反馈"还有问题", 用户表示"放在后面统一解决", 待具体内容
- 0 台产品有 `ble_locator` capability — A 期 backfill 规则未覆盖蓝牙信标, 待补
- DB 现有 1 台 `source='edge_confirmed'` 设备 (edge 同步的老数据), 不在新 SOURCE_OPTIONS 下拉里, B.1 暂归"手动"桶
- Sprint E (Dashboard) 跳过 — 用户未明确要做, 留待后续

### 验证证据
- 所有 sprint 部署后 `make deploy` smoke (beacons 200 + app create OK) 全通过
- 测试数据: id=10837 测试对讲机 + 60 个圆周轨迹点 (西安钟楼附近)
- 端点功能验证: pending list 1 条 / match-suggestions 推 1 个对讲机型号 / trajectory 60 点

---
