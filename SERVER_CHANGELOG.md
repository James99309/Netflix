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

## 2026-05-12 0b4941b Sprint 5 室内楼层模式 + 区域横向比较 + 拓扑交互修复

**抓手**: 给项目大屏接入室内楼层模式 (新 1100 行单页), 把"区域横向比较"占位换 ECharts 实图, 同时彻底修拓扑长按/双击/聚合成员进二级三大交互坑.

### Sprint 5 室内楼层模式 (新建 IndoorView.vue + 路由)
| 模块 | 内容 |
|------|------|
| 入口 | 大屏顶栏"室内"按钮 → 镜头推进当前视口中心 + 渐黑; 大屏双击区域 polygon → polygon 高亮 + 同样镜头 + 渐黑 |
| 布局 | 100vw/100vh 全屏 (无 1920×1080 死框); 室外 AMap staticmap PNG blur 作背景; 左/中/右 三栏玻璃态 |
| 左栏 | 搜索+退出 (移左) / 区域 / 业态 / 楼层 三段可折叠 + 各段独立玻璃滚动条 |
| 楼层列 | 5 列 grid (楼层号/基准/业态首字色块/设备数/人员数), 0 也显示, 各列右对齐 |
| 业态 | 8 色板 chip 网格 (商业/办公/停车场/机房/公寓/大堂/餐饮/其他), hover 联动 + click 过滤 |
| 中央地图 | `.floor-orbit` (rotation, 轴心=视口中心) + `.floor-board` (pan/zoom) 双层 transform |
| 交互 | 左键 pan, 滚轮 zoom 0.3~5×, 中键 yaw+pitch (8px 主轴锁防上下抖); 复位 + zoom% |
| 模式 | 平面 / 透视 (二选一, 默认透视 30°); 图纸按 `floor.crop_polygon` CSS clip-path 裁切 |
| Marker | cap 悬空 + 立线 + 落地光晕; cap 加反向 transform billboard 永远面相机; preserve-3d 链路完整 |
| 搜索 | 顶栏 → 左栏顶部, `/api/devices/positionable?keyword=`, 点结果跳楼层+marker 5s 金色高亮 |
| 右栏 | Tabs 人员/设备列表, 表头 sticky, 点行 5s 高亮联动地图 marker |
| 角标 | 楼层右侧双胶囊 (设备 cyan / 告警 red 脉冲), 30s polling 刷新 |

### Overview 区域横向比较 (replace placeholder)
- **后端** 新端点 `GET /api/overview/area-compare/<pid>`: 每区域 `device_total / online_rate(%) / alarm_critical/high/medium/low/total / health_score / personnel_count`
- 健康度公式: `max(0, min(100, online_rate - critical*15 - high*8 - medium*3 - low*1))`
- **前端** ECharts 5 维度并排柱图 (设备/在线率/告警/健康度/人员), 动态适配区域数, 量纲归一化 + tooltip 显原值

### TopologyView 三大交互修复
| 问题 | 修复 |
|------|------|
| 双击近端机进二级被长按 timer 视觉污染 | 长按改两阶段: 400ms 豁免期 + 700ms 触发; 双击两次 mousedown 都在豁免期内, 无任何状态变化 |
| 聚合成员双击进不去二级 | 后端 `parent_node_id < 0` → `abs()` 作 device_id; 前端聚合成员 `parentNodeId = -dev.id`; 正负 namespace 隔离 |
| drillDown typeName 死匹配 "近端机" | 兼容多种命名: 近端机/近端/FRP/JFRP/回拉, console.warn 输出失配原因便排查 |

### 验证
- 室内: 大屏双击区域 → 进室内 → 查看楼层 → marker 立直面相机 → 双击设备/人员行 → marker 金色高亮 5s
- 区域横向比较: 大屏侧栏滚到底, 看到 5 色多柱并排, hover 显原值
- 拓扑: 双击普通近端机进二级; 长按 1.1s 聚合展开; 双击聚合成员进二级 (后端 autoLayout 自动建二级 canvas)

---

## 2026-05-01 0735bed Sprint H.7+ 设备管理迭代 — 别名身份 + 多 sheet IO + 操作记录

**抓手**: 把"设备身份"从 IP 单维升级为「项目内 (alias, IP) 双维」, 拉通产品库与白名单的 spec/description, 给白名单建立完整的导入/导出/操作记录闭环.

### 一、契约与数据层

#### 1.1 数据库迁移 (自动)
| 抓手 | 动作 |
|------|------|
| `uq_proj_ip` 软删除豁免 | 替换全表唯一约束为 `partial unique index WHERE deleted_at IS NULL AND device_ip IS NOT NULL` (复用 IP) |
| `uq_proj_alias` | 新增 `partial unique index ON devices(project_id, name) WHERE deleted_at IS NULL` |
| `devices.ble_uuid` | 新列 `VARCHAR(36)` (iBeacon UUID 8-4-4-4-12) |
| `device_op_logs` 表 | 新表: 时间/动作/对象/结果/操作人, 索引 `(project_id, created_at DESC)` |

#### 1.2 数据清洗
- 产品库 `product_types.name` 批量去尾部技术参数 (regex `\s+\d.*$`), **62 行更新**, 例: `DMR数字智能信道机 350MHz 25W` → `DMR数字智能信道机`
- 新增产品类型 `信标 / iBeacon-01` (capabilities=[ble_locator, fixed_position])

#### 1.3 类型校验放开
- `_validate_device_type` 改 no-op, 删硬编码 `ALLOWED_DEVICE_TYPES` 7 元枚举, 信任前端必选+产品库 distinct (避免新增类型受限)

### 二、API 新端点 / 改造

| 方法 | 路径 | 用途 |
|------|------|------|
| POST | `/api/devices/swap-ips` | 原子 IP 互换 (利用 partial index 临时 NULL 过桥) |
| GET  | `/api/devices/import-template` | **多 sheet** 模板, 每 product_type 一 sheet, capability-driven 必填红底 |
| POST | `/api/devices/import` | **多 sheet** 解析, sheet 名 = device_type, 别名优先校验, capability 必填校验, 冲突跳过+原因记录 |
| GET  | `/api/devices/export` | 当前白名单 xlsx (复用 list 过滤参数) |
| GET  | `/api/device-op-logs` | 操作记录时间倒序 (project_id / action / since 过滤) |
| PUT  | `/api/devices/<id>` | 加 `alias_conflict` / `ip_conflict` 结构化 409 (前端可识别走互换流程) |
| POST | `/api/devices` | 别名主动探测 + 恢复语义加 device_type 匹配 (防跨类型误恢复) |

### 三、前端改造

#### 3.1 DeviceDrawer.vue
- 字段顺序: **设备类型 → 产品型号 → 设备别名** (产品型号必选)
- 设备名称语义改为**设备别名** (项目内唯一, 区分同型号多台)
- 编辑模式 disabled: 类型/型号/别名 (NfSelect 加 `disabled` prop + `ctrl-input:disabled` 视觉)
- 移除字段: 状态 (运行时由网关闭环) / 位置描述 / 室内位置区 / 移动定位提示 / 备注
- 新增字段: BLE UUID (8-4-4-4-12 必填+格式校验, ble_locator), RSSI 默认 -56, 远端机 parent_id 下拉 (按近端机别名)
- 产品规格 / 产品描述 只读面板 (来源 productType.spec/description)
- 设置位置占位按钮 (转正流程改为蓝色提示框, 引导去详情设置)
- 互换 IP 流程: 编辑 PUT 收 `ip_conflict` 弹 confirm, 点确认调 `/swap-ips`

#### 3.2 DeviceDetailDrawer.vue
- 备注 → **产品规格 + 产品描述** 双行 (来源 productType, 与 DeviceDrawer 同源)
- 接 `productTypes` prop

#### 3.3 Devices.vue (列表)
- 工具栏: 操作记录 / 导出 / 导入模板 / 导入 4 按钮
- 表格列名: 设备名称 → **设备别名**
- 类型筛选改为基于 `allDevices` 的 computed (动态范围)
- DEVICE_TYPES_RAW 改 computed (从产品库 distinct 派生)
- 转正后通过 `whitelistIPs` 过滤, 已恢复设备从陌生列表自动消失
- 修复 `onDeviceSaved` 异步竞态 (await 前 capture pendingPromoteRecord)
- 两个新 dialog: **导入结果** (统计三色卡片 + 错误明细表), **操作记录** (动作 pill + 结果 pill + 时间倒序 200 条)

#### 3.4 ProductTypeDrawer.vue
- 脚部粘底修复: form 拆 `drawer-form` 包 `drawer-body`+`drawer-footer`, footer `flex-shrink:0`

#### 3.5 NfSelect.vue (基础组件)
- 加 `disabled` prop + onToggle guard + `select()` guard + `:class="{ disabled }"` 灰底视觉

#### 3.6 api/index.js
- 错误对象暴露 `err.status` + `err.data` (前端可识别后端结构化 409)

### 四、业务行为改变

| 场景 | 改前 | 改后 |
|------|------|------|
| 删除设备后同 IP 同类型再添加 | 409 IP 已存在 | 自动恢复软删除 (device_id 不变, 关联告警/录音/绑定连续) |
| 删除设备后同 IP 不同类型添加 | 误恢复 (bug) | 新建 (恢复仅在 type 也匹配时触发) |
| 编辑设备改 IP 命中其他活跃设备 | 500 | 结构化 409, 前端弹"是否互换" |
| 同项目同名设备 | 允许 (隐患) | 409 alias_conflict, 前端友好提示 |
| 转正后陌生列表 | 仍显示 | 自动隐藏 (基于 whitelistIPs 比对) |
| 楼层未标定 scale 写 indoor_pos | 400 阻塞 | 放开 (scale 仅影响地图显示) |
| 信道机/远端机/对讲机以外的产品类型 | 400 type enum 校验 | 放开 (信任产品库) |

### 五、操作记录覆盖埋点
- create_device → action=`create`, result=`success`
- create_device 恢复路径 → action=`restore`
- update_device → action=`update`
- delete_device → action=`delete`
- device_import 每行 → action=`import` (success / failed) 或 `import_skip` (conflict)
- 操作人通过 JWT 推导, edge_gateway 标注为 `edge_gateway`

### 六、产品类型库快照
- 导出当前 84 行到 `exports/产品类型库_20260501_092624.xlsx` (本地同步副本)

### 七、文件清单
- 新增: `app/models/device_op_log.py`
- 改动: `app/__init__.py` `app/models/device.py` `app/routes/devices.py` `frontend/src/api/index.js` `frontend/src/components/DeviceDrawer.vue` `frontend/src/components/DeviceDetailDrawer.vue` `frontend/src/components/NfSelect.vue` `frontend/src/components/ProductTypeDrawer.vue` `frontend/src/views/Devices.vue`

### 验证方式
- 浏览器: 编辑设备时 类型/型号/别名 三件灰底 + not-allowed 鼠标
- DB: `\d+ devices` 含 `ble_uuid`; `\d device_op_logs` 表存在; `\di uq_proj_alias` partial index
- API: `GET /api/device-op-logs` 返 200; `GET /api/devices/import-template` 多 sheet xlsx (每 product_type 一 sheet)
- 前端 bundle hash 与 dist 一致 (curl + md5sum 对比)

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

## 2026-05-12 11:55 — Sprint 3 B: 业务 5 卡接入真实 API

**改动**:
- 新增 `GET /api/overview/kpi-cards/<project_id>` 聚合接口 (app/routes/health.py 末尾)
  - 返回 5 卡数组: 在岗人员 / 今日巡更 / 今日工单 / 设备利用 / 通话统计
  - 每卡含 num/plan/ratio/trend(7d)/unit 字段, key 固定 (personnel/patrol/workorder/device_util/call)
  - 数据源: Personnel/PatrolTask/WorkOrder/Device+Alarm/Recording 表, 单次调用 5+5 个 group-by query
- 前端 OverviewScreen.vue:
  - 删除 `bizMock` 硬编码 5 卡数据
  - 新增 `bizCards` ref + `loadKpiCards()` + onMounted/refreshAll 注入
  - DEMO 角标改 '加载中…' (仅初始未加载时显示)
  - 删除 Sprint 后续接 patrol / workorder / 通话录音 聚合 API hint

**部署**: docker cp health.py → netflex-app + docker restart netflex-app + 前端 build dist → docker cp 全 dist + md5 三方验 9feab72…

**验证**:
- curl + JWT 调 /api/overview/kpi-cards/1 → 5 卡 JSON OK
- Playwright 大屏 → 5 卡渲染 (当前数据多为 0, DB 现状符合)

**回退**: cp /tmp/health.py.bak → app/routes/health.py 重启即可

## 2026-05-12 12:05 — Sprint 3 C: Loca PolygonLayer 3D 区域光幕

**改动**:
- frontend/index.html 新增 `<script src='https://webapi.amap.com/loca?v=2.0.0&key=...'>` (同 AMap key)
- OverviewScreen.vue:
  - SEVERITY_STYLE 重构: top/sideTop/sideBottom 三色用于 3D 渐变
  - map pitch 20° → 35° 让 3D 拔起墙更明显
  - initMap 后创建 `loca = new Loca.Container({ map })`
  - drawAreas 用 GeoJSONSource + Loca.PolygonLayer 替换 AMap.Polygon
  - altitude 按 severity 阶梯: critical=80m / high=60 / medium=45 / 其他=30
  - 降级路径保留: Loca SDK 未就绪自动回到 AMap.Polygon
  - fitMapToAreas 改从 areas.value[].boundary_polygon 直接读 bbox (Loca 没 getPath API)
  - polygons 全局数组移除, markers 数组保留 (顶部 label 仍 AMap.Marker)
  - onUnmounted 销毁 polygonLayer + loca

**部署**: scp + build dist + docker cp + md5 三方一致 12dfd39…

**验证**:
- window.Loca / Loca.Container / Loca.PolygonLayer 全部就绪
- Playwright 截图: 3D 拔起墙体明显, 顶亮底暗渐变, normal severity 全 cyan

**回退**: index.html 删 loca script + OverviewScreen.vue git revert

## 2026-05-12 12:32 — Sprint 3 C 修正: 光幕墙正确实现 + 3D ControlBar

**问题反馈** (用户): 第一版 Loca PolygonLayer 看起来像盖子盖在区域上, 而光幕应是围墙从地面向上延伸逐渐透明, 还有无法操作转换视角

**诊断**:
- 用 RGB 三色 (top:红/sideTop:绿/sideBottom:蓝) 部署测试, 发现**只有顶面红色渲染**, 侧墙绿/蓝完全不出现
- 根因: `hasSide:true` 放在 PolygonLayer constructor 不生效, 必须放在 setStyle() 里才激活侧墙渲染
- 视角不能转: 用户不知 AMap 默认是右键拖拽/Ctrl+左键拖拽旋转俯仰

**修复**:
- OverviewScreen.vue:
  - `hasSide: true` 从 constructor 移到 setStyle 里 → 侧墙正常拔起渲染
  - SEVERITY_STYLE 改为 top=完全透明 + sideTop=完全透明 + sideBottom=实色 → 拔地而起逐渐渐隐效果
  - altitude 按 severity 75-130m (`critical 130/high 110/medium 95/low 85/normal 75`)
  - 加 dragEnable/zoomEnable/keyboardEnable 显式启用所有交互
  - 加 AMap.ControlBar 插件 (3D 罗盘控件), 位置 left:90/top:90 避开顶部 brand header + 左侧模式栏
    - 含 pitchUp/pitchDown/rotateLeft/rotateRight/罗盘 6 个交互按钮

**部署**: 多轮 scp + build + docker cp

**验证**:
- Playwright 截图: 拔地而起 cyan 光幕墙清晰可见, 底实色顶完全消散
- ControlBar DOM 验证: 6 按钮全部存在 (pitchUp/pitchDown/rotateLeft/rotateRight + 2 pointers)
- setPitch/setRotation API 调用生效, pitch 50→40, rotation 0→21

**踩坑沉淀**: `Loca.PolygonLayer` 选项分两层 - constructor (cullface/acceptLight/zIndex), setStyle (colors/altitude/hasSide). hasSide 必须 setStyle 才生效, 这是反直觉的设计

## 2026-05-12 13:30 — Sprint 3 C 收尾: 描边回退 + 图纸叠加 + 立体 marker

**最终方案 (经多轮迭代沉淀)**:

### 区域呈现
- **放弃 Loca 3D 光幕墙**: 闭合/顶盖/透明问题搞不定, 用户决定回退
- AMap.Polygon (2D 描边) + 半透明填充 by severity, 保留 3D 地图视角 (pitch 50°)

### 楼层图叠加 (T4c)
- 数据: GET /api/areas 拿 layerTransform (sw/ne/rotate) + floors[], GET /api/floors/<basis_id>/image 拿图纸 blob
- 选基准层: is_basis=true 优先 → floor_num=1 → 首个
- **图纸 → AMap.ImageLayer 原生地面图层** (AMap 2.0 默认加载, 替代废弃的 GroundImage), 3D 视角自动透视
- **Canvas 预处理**:
  1. clip 按 boundary_polygon (地理 → 像素映射 by sw/ne) → 图外 alpha=0
  2. translate(W/2, H/2) → rotate(layerTransform.rotate deg) → translate(-W/2, -H/2) → drawImage → 还原图纸地图视觉朝向
  3. canvas.toBlob('image/png') 喂给 ImageLayer
- 释放: rawUrl revoke, clippedUrl 在 onUnmounted revoke
- 关键踩坑: lucide-vue-next 的 Map icon 遮蔽 JS 全局 Map → new globalThis.Map() (memo 沉淀)

### 立体 marker (T4d)
- marker content 三层结构: 胶囊 (顶) + 1.5px 细针 56px (中) + 12px 脉冲光晕 (底)
- offset Y=-82 让光晕中心贴在 polygon center
- 落地光晕 1.8s pulse 动画, 胶囊 cyan 外发光 + 黑投影显悬浮

**部署**: 7+ 轮 scp+build+docker cp 迭代, 最后 md5 5631b59b

## 2026-05-12 14:25 — Sprint 3 F: SSE 实时推送

**新增**:
- app/services/sse_hub.py: 内存 pub-sub Hub (project_id 分 channel, Queue 模型)
- app/routes/realtime.py: GET /api/realtime/stream?project_id=X&jwt=<token>
  - text/event-stream, 15s 心跳 ping
  - EventSource 不支持自定义 header → token 走 query (flask_jwt_extended locations=['headers','query_string'])
- app/routes/alarms.py:
  - batch_report_alarms: 新告警插入时 hub.publish(project_id, 'alarm.new', alarm dict)
  - handle_alarm: commit 后 publish 'alarm.handled'
- frontend OverviewScreen.vue:
  - EventSource 客户端, onMounted connectSSE, onUnmounted disconnectSSE
  - 5s 断线重连 (locked 时停)
  - 收到 alarm.* 事件刷 activeAlarms / alarmStats / topAlarms / kpiCards

**架构**: 单进程内存方案. 上多 gunicorn worker 要换 Redis pub-sub.

**部署**: docker cp 4 文件 + restart + curl 验  OK
前端 md5 9ccb967a, 后端通过 ast.parse 语法校验

**待补**:
- 设备 alarm_value=0 恢复时 publish 'alarm.cleared' (现仅 inserted 触点)
- 后续 SSE 也用于人员位置实时推送 (待定位引擎落地)

## 2026-05-12 14:50 — Sprint 3 E: 1920×1080 自适应

**改动**: frontend/src/views/OverviewScreen.vue
- 整体 transform: scale 方案 (代码改动最小)
- 设计基准: 1920×1080, scale = Math.min(W/1920, H/1080) 等比不变形
- root 容器固定 1920×1080 + JS 算 top/left 居中
- transform-origin: 0 0 让 top/left 像素值跟 scale 解耦
- body/html 黑色背景兜底, 缩放留边不漏

**代价**: 地图也跟随 GPU scale, 非 1:1 时有插值模糊 (4K 多见). 后续可分离地图全屏 + UI 单独 scale.

**部署**: md5 8c64d9d5
