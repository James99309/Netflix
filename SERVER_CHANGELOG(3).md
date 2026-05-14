# SERVER_CHANGELOG vol 3

承接 `SERVER_CHANGELOG(2).md`(vol2 已封卷,130KB)。本卷起记:**G-016 通信日志去重根治** + **G-017 驱动关联与陌生设备通路多网关化**。两个工单都跨平台 + 边缘双仓库,涉及 schema 改动 + 历史数据迁移。

时间:2026-05-14

---

## G-016 通信日志(comm_logs)去重根治 + 真实时间戳 + retention

### 背景

`comm_logs` 表 665,914 行,**30%(197,921 行)按 5 元组重复**。3 个根因叠加:
1. 边缘 `comm_log_uploader._tick`:`push 成功才标 uploaded_at` → 网络超时(平台已 commit 但 ack 丢)下次又上传
2. 平台 `batch_ingest`:`ts = now()` 覆盖边缘真实事件时间,且**无 UNIQUE / 无 ON CONFLICT / 无 dedupe key**
3. 边缘业务层快速重复 PATCH(本质合法,不在工单范围)

### A-F 阶段完整改造

| 阶段 | 改动 |
|---|---|
| A 平台 schema | `comm_logs` 加 `client_id VARCHAR(32)` + `ix_comm_logs_client_id`;`app/__init__.py` ALTER 守护 |
| A 平台 batch_ingest 重写 | `pg_insert + on_conflict_do_nothing(index_where=client_id IS NOT NULL)`;保留 `item['ts']`(不再 now());`device_id` 用 `device_code` 反查不信任 client;`payload_size` 用 `len(payload)` 校准;空 `source/target/direction` reject 该行(不再 `'unknown'` fallback) |
| B 边缘 schema | `comm_log` 加 `client_id VARCHAR(32)` UNIQUE;**Python backfill 35w 老行 → SQL 一次性 UPDATE LIMIT 5000 分批**(避免内存炸);ALTER `ts DATETIME(6)` 微秒精度 |
| B 边缘 `_tick` 改"取出即占位" | 先 mark `uploaded_at=now()` commit,再 push;失败这批放弃(网络抖动丢日志 ≤ 200 条,可接受);**强幂等保证** |
| D 历史清理 | `DELETE WHERE ts < NOW() - 24h`,分批 50k × 13 批,删 **640,455 行**;剩 27,499 行(24h 内) |
| E partial UNIQUE | `CREATE UNIQUE INDEX CONCURRENTLY uq_comm_logs_dedupe ON comm_logs (edge_sa_id, client_id) WHERE client_id IS NOT NULL`;`on_conflict_do_nothing` 必须带 `index_where` 匹配 partial 谓词,否则 PG 不识别约束(中途踩坑) |
| F retention | TimescaleDB `add_job('comm_logs_retention', INTERVAL '1 hour')` + 存储过程 `DELETE WHERE ts < NOW() - 24h`;`app/__init__.py` 启动时幂等注册 |

### 时间显示修复

- 平台 `CommLog.to_dict` 输出 `ts.isoformat() + 'Z'`(显式标 UTC)
- 前端 `CommLogPanel.formatTs` 用 `Intl.DateTimeFormat(timeZone='Asia/Shanghai')` **强制按服务器时区显示**,不随浏览器变

### P1-P6 渡粒度数据质量

| 项 | 改动 |
|---|---|
| P1 空字段 reject | batch_ingest 收到 `source/target/direction` 空 → 跳过该行(数据质量优先) |
| P2 retention | (上 F) |
| P3 query OR null | 中途撤回 — 发现 `driver_name IS NULL` 不只是 hook 行,还包括边缘 sync 大量"网关整体活动",过滤会让通信日志页面消失大半 |
| P4 PATCH by-code self-heal | 接受 `body.device_ip` fallback,跟 `/params` 端点对齐 |
| P5 业务防抖 | 跳过 — 业务真实多次 PATCH 是合法事件(`client_id` 不同) |
| P6 边缘 ts DATETIME(6) | (上 B) |

### dabb174... 幽灵设备清理

定位:边缘 `device id=153`(IP/dev_id/sn/mn 全 NULL,9 天前创建,**驱动反复 push,平台 404 累积 22.9w 行**)。根因:边缘 `sync_log` 表 21,000 条 dabb 死循环 retry(8 条 pending + 20,903 dead)。**真正源头不是设备表,是 sync_log 死任务**。

清理:
- 边缘 `device id=153` 硬删 + `device_param` 16 条
- 边缘 `sync_log` 删 dabb 全部 + 后续硬删 133 行软删 device 残留(重构前废旧数据)+ 133 行 dead 历史
- 边缘 `device` active 39 → 真实 channel_machine 3 个,无 unknown,无软删残留

### 新增 `orphan_reconcile` worker

[netflex-edge-gateway/app/services/orphan_reconcile.py](netflex-edge-gateway/app/services/orphan_reconcile.py) — 每 24h 一次 reconcile:拉云端 `/api/devices`(full)→ 对比边缘 active codes → 差集 = 孤儿 → 软删 + 清对应 sync_log。**三重防误清**:云端不可达跳过 / 云端返 0 跳过 / 孤儿比 >50% 拒绝。

### 网关 UI 系列修复(独立 sprint,同日完成)

- 列表行加红色"删除"按钮(后端 DELETE 路由已有,只缺前端入口)
- 列表 5s 静默轮询 + 加载占位仅首次显示(消除整表闪烁)
- 详情页 3s 静默 reload(以前是 `onMounted` 只 call 一次,导致 `last_used_at` 不刷新 → 详情误判"网络不稳")
- 删标题旁重复的在线状态 span
- 新建 [utils/gatewayStatus.js](frontend/src/utils/gatewayStatus.js) 公共函数,详情/列表统一 4 态判定(在线/网络不稳/离线/长时间离线)+ 状态阈值动态读 config
- 列表 CSS 加 warn/warn2/err 配色,跟详情视觉一致
- 新建 [components/GatewayStatusHelp.vue](frontend/src/components/GatewayStatusHelp.vue) AlertCircle 叹号 + **Teleport `<body>`** hover 弹层显示阈值规则(原方案被表格 overflow 截断,Teleport 绕开)

---

## G-017 驱动 ↔ 设备类型显式关联 + 陌生设备通路多网关化

### 背景

- **Q1**:`driver_versions.device_models` JSON 字段已存(`["Mark1000 MAX"]` 等产品型号),但平台 `GET /api/devices` 给 edge 时**没用这个反向过滤** → 边缘收到全 project 设备
- **Q2-B**:`GATEWAY_BASE_URL` 硬编码 `host.docker.internal:5000`,**多网关不支持**
- **Q2-C**:5 个 `proxy_*` 路由实时调边缘 ops,边缘**离线时 UI 看不到该网关历史**

(Q2-A promote 死锁实际不存在 — 前端 `Devices.vue` 已经"先 POST /api/devices 后 PATCH status='promoted'")

### 改动总览

| 文件 | 改动 |
|---|---|
| 新建 `app/models/cached_rejected_attempt.py` | mirror 表 model,UNIQUE `(edge_sa_id, edge_attempt_id)` |
| `app/models/__init__.py` | 注册 `CachedRejectedAttempt` |
| `app/__init__.py` | 新表 `create_all` 守护 |
| `app/routes/devices.py` | **Q1** `list_devices` is_edge 加 JOIN(`DriverTarget → DriverVersion.device_models → ProductType.name/.model`)过滤;**Q2-C** 新增 `POST /api/edge-rejected-attempts/batch` 接收边缘 push;**Q2-B** 5 个 proxy 路由重写为读写 mirror + 按 `service_account.last_used_ip` 透传(撤销 `GATEWAY_BASE_URL`)|
| `netflex-edge-gateway/app/services/cloud_uplink.py` | `push_rejected_attempts` 方法 |
| 新建 `netflex-edge-gateway/app/services/rejected_attempt_uploader.py` | 60s 全量 push worker |
| `netflex-edge-gateway/app/__init__.py` | 注册 uploader |
| `netflex-edge-gateway/app/services/device_sync.py` | 撤回 `_own_device_types()` strip 协议前缀策略(脆弱),改 unknown-only 兜底 |

### Q1 关键点

```python
# is_edge 分支
edge_models = set()
for dt in DriverTarget.query.filter_by(edge_sa_id=sa_id, is_active=True).all():
    dv = db.session.get(DriverVersion, dt.applied_version_id or dt.version_id)
    if dv and dv.device_models:
        edge_models.update(dv.device_models)  # 例: {"Mark1000 MAX"}
matched_pt_ids = [r[0] for r in db.session.query(ProductType.id).filter(
    ProductType.deleted_at.is_(None),
    or_(ProductType.name.in_(edge_models), ProductType.model.in_(edge_models))
).all()]
q = q.filter(Device.device_type_id.in_(matched_pt_ids))
#                  ↑ DB 列名 device_type_id (legacy rename), API to_dict 输出别名是 product_type_id
```

**踩坑**:
1. Python local scope — 同函数下游 `from app.models.device import ProductType` 让整个函数视它为 local → UnboundLocalError 在 Q1 块崩溃。删 local import 修复。
2. `AttributeError: Device has no attribute 'product_type_id'` — Device 模型字段名是 `device_type_id`(legacy rename 兼容 NetFlex30),`to_dict` 才输出 `'product_type_id'` 别名。

### Q2-C mirror 流程

```
边缘 RejectedAttempt INSERT (SQLAlchemy)
  ↓ 60s
edge rejected_attempt_uploader push 全量 → POST /api/edge-rejected-attempts/batch
  ↓
平台 pg_insert.on_conflict_do_update(['edge_sa_id', 'edge_attempt_id'])
  ↓
mirror 表 (cached_rejected_attempts) 含全部网关聚合视图
  ↓
前端 GET /api/edge-rejected-attempts → 直接读 mirror (不再 ProxyCall)
  ↓
PATCH/DELETE → 写 mirror + 异步透传到 sa.last_used_ip:5000
  ↓
边缘下一轮 push 以真实 status 覆盖 mirror (最终一致)
```

### Q2-B 多网关代理

`_passthrough_to_edge(sa_id, method, sub_path, json_body)`:按 `ServiceAccount.last_used_ip` 拼 URL,`host.docker.internal` 处理(172.x / 127.0.0.1 时 fallback),timeout 5s 失败不阻塞前端响应。

### 业务规则

项目 → 多系统 → 每系统 1 网关(`service_account.system_id`)。陌生设备 promote 流程在前端已闭环:点"加入白名单" → 弹 device 创建对话框(`product_type_id / system_id / project_id` 表单)→ POST /api/devices 创建 → PATCH `/api/edge-rejected-attempts/<mirror_id>/status` `{status: 'promoted'}` → 30s 后边缘 device_sync 拉到。

### 端到端验证

- 模拟一台陌生设备(SQLAlchemy INSERT)→ 60s 内 mirror 表收到 ✅
- HEX 验证字符串正确 UTF-8(`E6 9C AC ...` 单层编码)
- 前端点 DELETE → mirror 行删除 + `_passthrough_to_edge` 调 `192.168.2.69:5000` DELETE → 边缘 `rejected_attempts` 表也删 ✅
- Q1:`device_sync: {'fetched': 3, 'updated': 3, 'unrelated': 0}` — 平台只发了匹配 `device_models=["Mark1000 MAX"]` 的 3 个 channel_machine 设备 ✅

### 后续单独跟踪

- 边缘下线场景 UI 提示"该网关已离线 X 分钟"
- driver_types ↔ device_types 显式 schema(用 `device_models` 已能间接关联,显式 JSON 字段是更彻底但本工单不涉及)

---

## 改动文件清单(双仓库)

### 平台(`/root/Netflex_claude/Netflex`)

| 状态 | 文件 |
|---|---|
| M | `app/__init__.py` |
| M | `app/models/__init__.py` |
| M | `app/models/comm_log.py` |
| M | `app/routes/comm_logs.py` |
| M | `app/routes/devices.py` |
| M | `frontend/src/components/CommLogPanel.vue` |
| M | `frontend/src/views/GatewayDetail.vue` |
| M | `frontend/src/views/SystemsGateways.vue` |
| ?? | `app/models/cached_rejected_attempt.py` |
| ?? | `frontend/src/components/GatewayStatusHelp.vue` |
| ?? | `frontend/src/utils/gatewayStatus.js` |

### 边缘(`/root/Netflex_claude/netflex-edge-gateway`)

| 状态 | 文件 |
|---|---|
| M | `app/__init__.py` |
| M | `app/models/comm_log.py` |
| M | `app/routes/compat.py` |
| M | `app/services/cloud_uplink.py` |
| M | `app/services/comm_log_uploader.py` |
| M | `app/services/device_sync.py` |
| ?? | `app/services/orphan_reconcile.py` |
| ?? | `app/services/rejected_attempt_uploader.py` |

---

## 验证终态

| 指标 | 数值 |
|---|---|
| `comm_logs` 总行数 | ~27k(24h retention 自动维护)|
| `comm_logs` 重复率(client_id 部分)| **0** |
| 边缘 `comm_log` 35w 老行 client_id 填充率 | 100% |
| 平台 timescale `add_job` `comm_logs_retention` | scheduled,1h interval,last_run Success |
| 边缘 `device` active | 3 行(纯 channel_machine,无 unknown)|
| 边缘 `sync_log` | 236 行全 success(无 pending/dead 历史包袱)|
| 边缘 `rejected_attempts` | 0 |
| 平台 `cached_rejected_attempts` mirror | 0(端到端 DELETE 验证后清干净)|

---

## Memory 更新指引(给后续会话)

- `server_changelog.md` 当前活跃卷 → `SERVER_CHANGELOG(3).md`(vol2 已封卷)
- 新增 `g017_orphan_reconcile_design.md`(待写):reconcile 三重防误清原则
- 已踩坑沉淀(写过):
  - `feedback_windows_tmp_edit_path.md` Edit tool D:\tmp 与 bash /tmp 不一致
  - `feedback_sqlalchemy_text_json.md`(已存在)
  - 新需补 `feedback_python_local_scope_import.md`:函数内 local import 让全局变量被识为 local
