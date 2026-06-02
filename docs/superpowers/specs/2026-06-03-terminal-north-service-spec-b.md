# 终端北向接入服务 (PNR2100 / P2) — Spec B（定位切片）

> 位置服务中台 v2 的 Spec B。承接 [[project-location-service-platform-v2]]。Spec A 已交付（P1/PNR2000 定位中台后端 + 实时室内集成，commit 链 9d8a886→2d4d479，prod）。本 spec 定义 PNR2100（P2）经 tcp2tcp 终端接入模块进入平台的**定位切片**。融合定位算法 = 后续 Spec C；巡更/工单/远控真实对接 = 后续 sprint。

**日期**：2026-06-03
**状态**：设计待 review

---

## 1. Context（为什么做这个）

PNR2100 对讲机是新一代终端，通过独立的**终端接入中间件**（`D:\ETC_project\Netflex_tcp2tcp`，南向 TCP 面向所有终端、北向面向平台）上报 GPS、蓝牙信标列表、电量等业务数据。中间件已生产就绪（v0.x，M0–M4 + 控制面 Phase1–4 完成），**北向契约 v1.0 已锁定并发布**（`docs/north_api/`），并提供 `mock_platform/` 作为平台侧参考实现。**平台侧对接服务尚未实现**——这是本 spec 的目标。

**关键调研结论（重构了"分流"问题）**：
- 北向**不是一条混合流**。中间件已把 PNR2100 的 59 种 TCP 报文**解复用成结构化契约**：~23 个独立 HTTP 端点（每个一种业务）+ 1 个 WebSocket（11 种 typed 下行推送）。**分流在模块北向已完成**，平台无需再对混合流做拆分。
- **平台是北向 HTTP 的服务端**，中间件是客户端：中间件把终端请求 POST **进**平台，并主动连平台的 WS 收下行推送。`mock_platform/` 就是平台该实现的行为基线。

**预期结果**：PNR2100 终端的 GPS / 蓝牙定位数据进入平台，复用 Spec A 的定位流水线，落到"当前携带终端的人"，在实时定位页与 P1 终端统一呈现。

---

## 2. Scope

### In（S6 定位切片）
- 新增独立 **FastAPI 服务 `netflex-terminal-north`**，实现北向契约中**定位必需子集**：
  - `GET /v1/health`、`GET /v1/version`
  - `POST /v1/terminal/init`（capability，返回 feature 校准）
  - `POST /v1/terminal/login`、`/login/qrcode`、`/login/qr_poll`、`/logout`
  - `GET /v1/terminal/user/info`
  - `POST /v1/terminal/report/gps`、`/report/bluetooth`、`/report/cell`、`GET /report/basic`
  - `POST /v1/terminal/feature/set/result`、`/feature/state/report`
  - `POST /v1/gateway/session/{online,offline,superseded,push_ack}`
  - `WS /v1/gateway/subscribe`（含心跳/ack/离线队列；下行主要 feature.set）
- netflex-app 新增**内部 API**（被 terminal-north 调用）：登录鉴权、会话生命周期、定位观测、user-info、feature-state、反向推送入队。
- **P2 定位 adapter**（在 netflex-app）：蓝牙列表（取最强 RSSI 信标）/ GPS / 电量 → 复用 Spec A `LocationEstimator` 三级回退 → `device_position_current` + SSE。
- **身份与归属**：SN → `Device.sn`；新增 `terminal_sessions` 表 + 归属解析器（登录绑定优先，回退 `device_bindings`）。
- **信标 major/minor → 信标点** 解析（含 R6 解码：`2A31028D46`=major`2A31`/minor`028D`/RSSI 取负），并对齐现场信标配置。

### Out（明确不做）
- 巡更 / 工单 / 远控 / 文件上传的**真实业务对接**——本期对这些北向端点返回**契约合法的最小 stub**（保证终端/中间件不崩），后续 sprint 接入现有 `app/routes/patrol.py`、`workorders.py`。
- **融合定位算法**（多信标 RSSI 加权 / 三边 / GPS+蓝牙融合）= Spec C。本期仅"取最强 RSSI 单信标"。
- **多平台北向分发**（模块未来能力）。
- 二维码登录的完整业务（本期 qrcode/qr_poll 可走最小实现或与密码登录共用鉴权后端）。

---

## 3. 架构

```
PNR2100 ──TCP/TLS──> [tcp2tcp 中间件]
                         │  north_api v1.0  (HTTP: 中间件→平台 ;  WS: 平台←中间件)
                         ▼
              ┌───────────────────────────────────────────┐
              │  netflex-terminal-north  (FastAPI, 新容器)   │
              │  · 终结北向契约: 23 端点子集 + WS            │
              │  · Bearer 鉴权 / 幂等 / 会话注册表 / 离线队列 │
              │  · 归一映射 (north JSON → 内部观测)          │
              │  · 业务大脑全部委托内部 API, 不 import app    │
              └───────────────┬───────────────────────────┘
                              │  内部 HTTP (X-Internal-Token)
                              ▼
              ┌───────────────────────────────────────────┐
              │  netflex-app (Flask, 大脑)                  │
              │  · /internal/terminal/*  鉴权·会话·user-info │
              │  · /internal/positioning/observe  P2 adapter │
              │      → Spec A LocationEstimator → 流水线      │
              │      → device_position_current + sse_hub 广播 │
              │  · terminal_sessions + 归属解析器            │
              └───────────────────────────────────────────┘
```

**为什么独立服务（而非主 app 内蓝图）**：
1. 北向 WS 是平台**服务端**长连接（心跳/离线队列/重放），异步事件驱动模型，FastAPI 原生 async 契合；Flask(WSGI)+flask-sock 需手工线程安全推送。
2. 北向鉴权（Bearer）、信封、幂等、重试自成一套，与平台内部 JWT/RBAC 解耦。
3. 可用性隔离：终端接入不随主 app 重部署中断（与现有 edge-gateway/edge-nginx 独立容器拓扑一致）。
4. 与中间件 `mock_platform` 同构（FastAPI），联调风险低。
5. **独立 ≠ 重造业务**：只做协议终结 + 身份归一，定位/鉴权/绑定大脑仍复用 netflex-app。

**为什么定位必须回到 app 进程跑**：`sse_hub` 在 netflex-app 进程内存里，独立进程发不进去。所以 `POST /internal/positioning/observe` 必须由 app 进程执行流水线 + 广播。这条缝是必需的。

---

## 4. 北向契约实现矩阵

| 端点 | 本期 | 平台行为 |
|---|---|---|
| `GET /v1/health`、`/version` | ✅ | 探活 / 版本协商，静态响应 |
| `POST /terminal/init` (capability) | ✅ | 记录固件/能力；回 `features` 校准（按设备应启用 gps/bluetooth 上报） |
| `POST /terminal/login`、`/logout` | ✅ | 内部 API 鉴权 → 发 token + 建/销登录会话绑定 |
| `POST /terminal/login/qrcode`、`/qr_poll` | ✅(最小) | 走与密码登录同一鉴权后端；二维码内容/轮询最小实现 |
| `GET /terminal/user/info` | ✅ | 内部 API 取当前登录人 user.info |
| `POST /report/gps`、`/bluetooth`、`/cell` | ✅ | 归一 → `POST /internal/positioning/observe`（cell 走电池遥测） |
| `GET /report/basic` | ✅ | 回 `next_second` 心跳间隔 |
| `POST /feature/set/result`、`/feature/state/report` | ✅ | 记录 feature 应用结果/快照（幂等 by set_id）；不匹配可触发新 feature.set |
| `POST /gateway/session/{online,offline,superseded,push_ack}` | ✅ | 置 `Device.status`(喂 presence) + 会话生命周期；push_ack 幂等 by event_id |
| `WS /gateway/subscribe` | ✅ | 平台 WS 服务端：心跳 30s、event/ack、离线队列+重放 |
| `patrol/*`、`orders/*`、`remote_action/result`、`upload/image` | 🟡 STUB | 返回契约合法最小响应（空列表 / `code:0`），不调内部 API |

**北向数据类型已归一**（中间件做的）：terminal-north 收到的是干净类型——`report/bluetooth`={beacons:[{major:int,minor:int,rssi:int,uuid?}]}，`report/gps`={points:[{lng:float,lat:float,altitude,speed,accuracy,satellite_count,valid:bool,captured_at:ms}]}，`report/cell`={cell_status,cell_level:int,cell_id}。

---

## 5. 身份与归属

### SN → 设备
- PNR2100 在**设备管理**里登记为 Device，SN 写 `Device.sn`。`product_type` 用新增类型（如 `'对讲机'` 子类或 `'PNR2100'`），与 P1 共用 Device/绑定/定位模型。
- terminal-north 收到 SN → 内部 API 按 `Device.sn` 查 `device_id`。未登记 SN → `device_not_registered`（北向 403）。

### `terminal_sessions` 表（新，_auto_migrate）
```
terminal_sessions(
  id, sn, device_id, personnel_id,
  token, login_at, logout_at, last_seen_at, status
)
```
- 终端登录成功 → 建 active session（`logout_at IS NULL`），记录登录人 personnel_id（来自鉴权用户 → 对应 Personnel）。
- 登出 / 会话 offline → 置 `logout_at` 结束。
- 幂等：同 SN 重复登录刷新；superseded 结束旧 session。

### 归属解析器（关键）
统一 helper `resolve_personnel_for_device(device_id)`：
1. 查活动 `terminal_sessions`（logout_at IS NULL）→ 用其 `personnel_id`（**登录绑定优先**）
2. 否则回退 `device_bindings`（unbound_at IS NULL）（**预设绑定**）
- Spec A 的 `personnel live_pos` 归属 + `presence_calculator` 改用此解析器，**不写/不污染** admin 预设的 `device_bindings`。
- 室内/实时页据此把 PNR2100 定位落到正确的人，与 P1 统一呈现。

---

## 6. P2 定位

### 流程
terminal-north `report/*` → 归一 → `POST /internal/positioning/observe`（payload: sn/device_id + 业务字段）→ netflex-app **P2 adapter**（`app/positioning/adapters/pnr2100.py`，新）构造 `Observation` → `pipeline.process(obs)` → `LocationEstimator` 三级回退 → `device_position_current` + `device_positions_ts` + `sse_hub` 广播（与 P1 完全同一条流水线/表/SSE）。

### S6 策略（融合留 Spec C）
- **bluetooth**：取列表中**最强 RSSI** 的信标 → major/minor 解析到信标点 → 复用/扩展 `nearest_beacon` 策略（单信标语义）。
- **gps**：`valid=true` → `gps_passthrough`。
- **cell**：电池遥测（写设备 telemetry，非定位）。
- 三级优先级沿用 Spec A `LocationEstimator`：bluetooth(最强信标) → gps → static_from_device_master。

### 信标 major/minor 解析（R6 依赖，关键路径）
- 需要 `(major,minor) → 信标设备/信标点(floor/area/x/y)` 的注册解析。
- 解码规范：蓝牙码 `2A31028D46` = major `0x2A31` + minor `0x028D` + RSSI 字节取负（`0x46`→ -70dBm）。
- **现场信标配置必须配齐 major/minor 并与硬件对齐**，否则蓝牙定位落不了点。S6 内含：信标 major/minor 字段核对 + 解析器；不齐的信标记日志可观测，不静默吞。

---

## 7. 内部 API 契约（netflex-app，新蓝图 `app/routes/internal_terminal.py`）

所有内部端点用 `X-Internal-Token`（共享 secret）保护，仅 terminal-north 调用。

| 端点 | 入参 | 出参/行为 |
|---|---|---|
| `POST /internal/terminal/login` | sn, username/password 或 qr 凭证 | 校验用户 + 查 Device(sn) + 建/刷新 terminal_session（登录绑定）→ {token, user_info} |
| `POST /internal/terminal/logout` | sn / token | 结束 active session |
| `POST /internal/terminal/session` | sn, kind(online/offline/superseded), 时间/peer | 置 Device.status(喂 presence) + session 生命周期 |
| `GET /internal/terminal/user-info` | sn 或 token | 当前登录人 user.info（job_number/real_name/role/project/department） |
| `POST /internal/positioning/observe` | sn, device_id, kind(gps/bluetooth/cell), payload, ts | P2 adapter → 流水线 → device_position_current + SSE；返回 next_second 建议 |
| `POST /internal/terminal/feature-state` | sn, features, trigger | 记录 feature 快照；返回是否需要下发 feature.set |
| `POST /internal/push`（反向） | target_sn, type(feature.set/…), body | app 要下推时调；terminal-north 入队/经 WS 投递 |

---

## 8. 数据模型变更（netflex-app，_auto_migrate 幂等）

> 迁移顺序遵循 [[migration-ordering-trap]]：加列/建表的 ALTER 必须排在依赖它的 SELECT/种子之前。

1. **新表** `terminal_sessions`（见 §5）+ 索引（device_id where logout_at IS NULL；sn）。
2. **Device**：确认 `sn` 唯一可查；如需新 `product_type='PNR2100'` 的识别，仅数据约定，无 schema 变更（沿用现有列）。
3. **信标 major/minor**：核对 beacon/信标设备是否已有 major/minor 字段（Spec A/MapManagement 信标）。若无 → 加列（int major/minor）+ 配置入口（后续小任务）；S6 至少保证演示信标可解析。
4. terminal-north **自身无平台 DB**（纯协议边，状态在内存：会话注册表/离线队列/幂等去重，单实例）。

---

## 9. WS 下行推送（terminal-north 作 WS 服务端）

- 单 gateway 连接：`/v1/gateway/subscribe`，校验 Bearer + `X-Gateway-Id`；重复 gateway_id → 409。
- 帧：`event`(平台→中间件 push)、`ack`(中间件→平台，5s 内)、`ping/pong`(30s)。
- **离线队列 + 重放**：SN 离线时缓存 push，`session/online` 后按策略重放（feature.set=缓存替换最新；其余 per 契约）。
- 定位切片**下行主要是 feature.set**（登录校准 / 控制 gps·bluetooth 上报开关与频率）。其余 push 类型（patrol/order/remote/device.status/user.updated）框架就位但本期不由平台主动产生。
- 两层 ack：WS ack（已转 TCP）+ `session/push_ack`（终端已处理，幂等 by event_id）。

---

## 10. 鉴权

- **北向 Bearer**（`NETFLEX_NORTH_TOKEN`，与中间件共享，逗号分隔支持轮换）：HTTP 全端点 + WS 升级都校验；失败 401。`NorthAuthError` 必须可观测（不静默）。
- **内部 secret**（`INTERNAL_API_TOKEN`）：terminal-north → netflex-app 内部 API。
- **终端 token**（`tk-…`）：平台登录时签发，terminal-north 缓存于会话注册表，注入后续 `/terminal/*` 请求的 `X-Terminal-Token`。

---

## 11. 部署

- docker-compose 新增服务 `netflex-terminal-north`：
  - prod：`docker-compose.bundle.yml` build 自 `terminal_north/`（独立 Dockerfile，uvicorn）。
  - dev：`docker-compose.dev.yml` 热挂 `terminal_north/` + `uvicorn --reload`。
  - 端口：北向 HTTP/WS 暴露（如 `18080`，与中间件约定）；不占用 app 的 5001/5003。
  - env：`NETFLEX_NORTH_TOKEN`、`INTERNAL_API_URL=http://app:5001`、`INTERNAL_API_TOKEN`、TLS 证书（Form C 时）。
- 中间件北向 URL/WS 指向本服务。
- Makefile 增 `make terminal-north-*`（build/up/logs）或并入现有 deploy 流程；**遵循 [[feedback-make-deploy-not-build-fe]]**：prod 容器源码 baked，改完 `make deploy` 重建对应镜像。
- 与 [[server-changelog]] 串行部署约定：服务器 prod 同一时刻只部署一个分支（见会话 git 讨论）。

---

## 12. 错误处理 / 幂等

- Bearer 失败 → 401；内部 API 不可达/5xx → terminal-north 回 5xx 让中间件按其重试策略（5xx 退避 3 次）重试；4xx 不重试。
- `positioning/observe` 失败 → 记日志、不影响会话/上报确认（定位是尽力而为）。
- ack 类端点（push_ack/feature.set.result/remote_action.result）幂等去重（event_id/set_id/action_id）。
- 信标无法解析（major/minor 未配）→ 该次 bluetooth 观测落 gps/static 回退或跳过 + 可观测日志（不静默，遵循 [[feedback-signal-negative-control]] 精神：缺数据先怀疑配置）。

---

## 13. 测试

- terminal-north：pytest 对每个实现端点做**契约一致性**测试，对照 `north_api/02_HTTP_ENDPOINTS.md` + `03_WS_PROTOCOL.md` 的 schema；可复用/对照中间件 `mock_platform` 的请求/响应向量做 diff（"mock=参考实现"契约）。
- 内部 API + P2 adapter：单测覆盖 SN→device、归属解析（登录优先/回退）、最强 RSSI 选点、major/minor 解析、三级回退。
- 联调：对真实 tcp2tcp 中间件回放抓帧（中间件已有 scenario runner / 抓帧能力），验证 login→report→定位落库→SSE→实时页呈现整链。
- 自测打中间值（遵循 [[feedback-plan-field-name-trust]]）：observe 后查 device_position_current + curl presence/snapshot。

---

## 14. 依赖 / 风险 / 后续

- **R6 信标配置**（major/minor 对齐现场硬件）在蓝牙定位关键路径上；不齐则只能靠 GPS。S6 内解决演示信标，现场全量配置可另起小任务。
- **融合定位（Spec C）**：多信标 RSSI 加权/三边、GPS+蓝牙融合、卡尔曼平滑——本期"取最强信标"为占位，Spec C 升级。
- **patrol/order/remote 真实对接**：后续 sprint，映射到现有 `app/routes/patrol.py`/`workorders.py`，复用本服务已建的 WS push + 内部 API 骨架。
- **多平台分发**：模块未来能力，平台侧无需预留。
- **并行开发**：本 spec 新增多为新文件（terminal_north/、internal_terminal.py、adapters/pnr2100.py、terminal_sessions 迁移）；与其它会话冲突热点仅 `app/__init__.py`(_auto_migrate)、`app/routes/__init__.py`(蓝图注册)——合并前在分支内先 merge master 解热点。

---

## 15. Sprint 切分提示（详细见后续 writing-plans）

- **S6.1** 服务骨架：FastAPI scaffold + Bearer + health/version + compose(dev/prod) + 契约测试基线 + mock_platform 对照。
- **S6.2** 身份与会话：internal login/logout/session + terminal_sessions 表 + 归属解析器 + Device.sn 查询 + init/login/qr/user_info 端点。
- **S6.3** 定位入链：report gps/bluetooth/cell → internal observe → P2 adapter + 最强 RSSI + major/minor 解析 + 接 Spec A 流水线 + cell 电池遥测。
- **S6.4** WS 下行：WS 服务端 + 心跳/ack/离线队列 + feature.set（登录校准 + 上报开关）+ feature 端点。
- **S6.5** stub + 联调 + 端到端：patrol/order/remote/upload stub；对真实中间件回放整链验证；presence/实时页 P1+P2 统一呈现。
