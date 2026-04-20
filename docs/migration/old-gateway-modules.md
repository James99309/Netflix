# 老 Java 网关 `networks-management` 模块全景与保留判断

> **目的：** 系统盘点老 Spring Boot 网关 (`/Users/nijie/Documents/netflex.old/Gateway/networks/`) 的全部模块，逐项判断在新 Python 边缘网关里是 **保留 / 迁移到云端 / 废弃**。
> **方法：** 直接审阅 `controller/`、`service/`、`entity/`、`schedule/`、`activemq/` 全部源码。
> **配套：** `docs/plans/2026-04-13-gateway-rebuild.md`（实施计划）、`docs/migration/udp_channel_machine.md`（驱动剖析）。
> **本文版本：** 2026-04-13

---

## 1. Controllers（11 个）

| Controller | URL 前缀 | 关键端点 | 业务用途 |
|---|---|---|---|
| `DeviceController` | `/device` | `select` `addDevice` `updateDeviceById` `delete` `getParam` `updateParam` `uploadFile` `download` | 设备 CRUD + 参数配置 + Excel 导入导出 |
| `AlarmController` | `/alarm` | `select` `alarmTimes` `deviceAlarm` `updateDeviceAlarm` | 告警查询 + 处理 |
| `DriveController` | `/drive` | `upload` `list` `start` `stop` `restart` `getDrivers` `sendCode` `syncData` `checkExist` | 驱动上传/启停 + 调云端驱动库 + 短信验证 |
| `SystemController` | `/system` | `select` `create` `update` `delete` `getNameAndCode` | 系统/项目元数据 |
| `LoginController` | `/user` | `login`(RSA+MD5) `loginOut` | 本地用户登录、Redis 会话 |
| `DictionaryController` | `/dict` | `getDict` | 数据字典查询 |
| `PushRuleController` | `/pushRule` | `queryByPage` `add` `edit` `deleteById` `setMainSwitch` `getMainSwitch` | 告警推送规则 + Redis 总开关 |
| `DriveConnectController` | `/connect` | `getDriveParamAlarmInfo` `updateDriveStatus` `updateDriveInfo` `updateRecordInfo` `updateDeviceBasicInfo` `updateTalkieReportInfo` `sendMsg` `sendCharge` | **驱动 ↔ 网关回调入口（核心）** |
| `SynchronousCallController` | `/synchronous` | `operation` `checkOnline` `checkAlarm` `synRecordingFile` `talkieReportInfo` | 驱动 → 云端镜像通道 |
| `PdtSendObjController` | `/pdt` | CRUD | PDT 设备对象（小众） |
| `SyncLogsController` | `/syncLogs` | CRUD | 同步日志查询 |

## 2. Service 业务域

| 业务域 | Service 类 |
|---|---|
| 设备 | `DeviceService` `DriveConnectService` |
| 驱动 | `DriveService` |
| 告警 | `AlarmService` |
| 用户 | `LoginService` |
| 同步 | `SynchronousCallService` `SyncLogsService` |
| 基础数据 | `DictionaryService` `SystemService` `PushRuleService` |

## 3. 数据库表（18 张）

```
device · dev_attr · dev_attr_val · dev_param · dev_param_val
alarm · drive_alarm · recording_file_info
drive_info · drive_model · pdt_send_obj
net_system · dictionary · user
push_rule · push_rule_event · scheduled_task · sync_logs
```

## 4. 定时任务（4 个）

| 类 | Cron 配置项 | 用途 |
|---|---|---|
| `DeleteDeviceTask` | `${yun.delete.cron}` | 同步删除到云端 |
| `UpdateStatusTask` | `${update.alarm.cron}` | 检测信道机驻波比 → 自动告警 |
| `UpdateDriveTask` | `${update.status.cron}` | Shell 脚本检查驱动进程存活 |
| `SystemsIsOnlineTask` | `${third.token.cron}` `${third.send.cron}` | 第三方平台 token 续期 + 异步推送录音/告警 |

## 5. ActiveMQ

`QueueConsumerListener` / `TopicConsumerListener` 两个类**均处于注释/未启用状态**，相当于"预留通道但没用上"，盘点时可按"未使用"对待。

## 6. 基础设施

| 能力 | 实现 |
|---|---|
| 云端 API 调用 | HTTP + MD5 签名 + 时间戳（`MD5Util.encodeSign`） |
| 登录加密 | RSA 解密前端密码 + MD5 入库（`RSATools`） |
| 缓存 | Redis（会话 token、推送总开关） |
| Excel 导入 | EasyPoi |
| Excel 模板下载 | XSSFWorkbook |
| Shell 调用 | `RunScriptUtils.run()`（驱动启停、健康检查） |

---

## 7. 保留判断表（**最重要的一节**）

> 判断标准（基于 `2026-04-13-gateway-rebuild.md` 已确立的架构方向）：
> - **保留**：边缘侧本地必需（驱动管理、协议落点、本地缓存）
> - **迁移到云端**：与新云端 NetFlex 已有/即将有的功能重叠的（用户、组织/项目、告警 CRUD、统计、前端 API）
> - **废弃**：老前端专用、与新架构不兼容、无业务价值的过渡方案

| 模块 | 老 Java 实现 | 决策 | 理由 / 备注 |
|---|---|---|---|
| **驱动 ↔ 网关回调** (`/connect/*`) | `DriveConnectController` | ✅ **保留** | 阶段 A 兼容层的核心，10 个端点全部实现于新 Python 网关 |
| **驱动 → 云端镜像** (`/synchronous/*`) | `SynchronousCallController` | ✅ **保留** | 同上，2 个端点（录音 + 对讲机上报）合并入兼容层 |
| **驱动管理** (上传/启停/状态) | `DriveController` (upload/list/start/stop/restart) | ✅ **保留** | 边缘必需；新网关用 `subprocess` 重写 |
| **驱动状态健康检查** | `UpdateDriveTask` | ✅ **保留** | 新网关用 APScheduler 重做 |
| **设备参数缓存** | `DevParam` / `DevParamVal` 表 + 部分 Service | ✅ **保留** | 边缘本地缓存，离线可用 |
| **设备基本信息缓存** | `Device` 表 + 部分 `DeviceService` | ✅ **保留**（精简） | 只保"驱动需要的字段"（ip、code、devId、type、参数定义引用），其余全云端 |
| **告警字典** | `DriveAlarm` 表 | ✅ **保留** | 驱动启动时下发到设备需要 |
| **录音元数据 + MP3 文件** | `RecordingFileInfo` + JMBE 落盘 | ✅ **保留** | 文件落本地磁盘，元数据先入本地再上云 |
| **同步日志队列** | `SyncLogs` 表 + Service | ✅ **保留** | 上云失败的重试队列，必需 |
| **告警自动检测**（驻波比） | `UpdateStatusTask` | ⚠️ **保留但精简** | 边缘做检测+触发，不做告警全生命周期管理 |
| **告警 CRUD / 统计** | `AlarmController` (select/alarmTimes/...) | 🔄 **迁移云端** | 新云端 `app/routes/alarms.py` 已落地 |
| **设备 CRUD（前端用）** | `DeviceController` (select/add/update/delete/upload/download) | 🔄 **迁移云端** | 新云端 `app/routes/devices.py` 已落地，边缘只接收下发 |
| **系统/项目管理** | `SystemController` | 🔄 **迁移云端** | 新云端 `app/routes/org.py` 已覆盖 |
| **数据字典** | `DictionaryController` + `Dictionary` 表 | 🔄 **迁移云端** | 边缘按需 API 拉取 + 本地缓存 |
| **推送规则配置 UI** | `PushRuleController` + `PushRule` 表 | 🔄 **迁移云端** | 新云端通知模块覆盖 |
| **第三方平台推送（token+发送）** | `SystemsIsOnlineTask` | 🔄 **迁移云端** | 由云端统一对接外部系统，边缘不做出网调用 |
| **驱动库远程查询** | `DriveController.getDrivers/checkExist/syncData` | 🔄 **迁移云端** | 驱动包仓库归云端，边缘按需拉 |
| **本地用户登录** | `LoginController` | ❌ **废弃** | 新架构由云端 IAM + service account 统一发 JWT |
| **RSA 密码解密** | `RSATools` | ❌ **废弃** | 没有边缘登录，无需 |
| **Redis 会话 / 总开关** | `LoginController` / `PushRuleController` 中的 Redis 使用 | ❌ **废弃** | 边缘不再托管会话；推送开关上移云端 |
| **MD5 上云签名** | `MD5Util` | ❌ **废弃** | 新云端用 JWT，弃用老签名机制 |
| **PDT 对象管理** | `PdtSendObjController` + `PdtSendObj` 表 | ❌ **废弃** | 老业务残留，新架构不涉及 |
| **删除同步定时任务** | `DeleteDeviceTask` | ❌ **废弃** | 软删除统一在云端处理 |
| **ActiveMQ 监听** | `QueueConsumerListener` / `TopicConsumerListener` | ❌ **废弃** | 老代码未启用，无需移植 |
| **Excel 导入导出** | EasyPoi + XSSFWorkbook | ❌ **废弃** | 边缘网关无前端运营页面，导入/导出移到云端做 |

### 7.1 占比

- **保留 9 项** ≈ 36%（驱动通信 + 本地缓存 + 健康检查 + 重试队列）
- **迁移云端 7 项** ≈ 28%（用户/前端可见的所有 CRUD + 远程驱动库）
- **废弃 8 项** ≈ 32%（认证、签名、ActiveMQ、PDT、Excel 等）

---

## 8. 新 Python 边缘网关的"最小功能集"

将上表"保留"的项收敛成模块清单，对齐 `gateway-rebuild` 计划 §3.1 的目录结构：

| 新模块 | 对应"保留"项 | 计划文档锚点 |
|---|---|---|
| `routes/compat.py` | 驱动↔网关回调、驱动→云端镜像 | §3.2 |
| `routes/drivers.py` | 驱动上传/启停/状态 | §3.3 |
| `routes/devices.py` | 设备本地缓存查询（运维只读） | §3.1 |
| `services/driver_runtime.py` | 驱动 subprocess + 健康检查 | §3.3 |
| `services/xml_parser.py` | 驱动包 device-xml 解析 → 参数/告警字典入库 | §3.4 |
| `services/cloud_uplink.py` + `sync_log` 表 | 上云重试队列（替代老 `SyncLogs` + `SystemsIsOnlineTask`） | §3.5 |
| `services/alarm_detector.py` | 驻波比等本地阈值检测（精简版 `UpdateStatusTask`） | §3.5 |
| `models/device.py` `device_param.py` `alarm_code.py` | 边缘本地缓存表 | §3.1 |

> ⚠️ **不在新网关里做的（验收时要复核）：** 用户登录、组织管理、告警 CRUD、字典 CRUD、推送规则 UI、第三方对接、PDT、Excel——这些**任何代码痕迹都不应该出现**在新边缘网关仓库。

---

## 9. 给评审用的 5 道自检题

- [ ] 老网关 18 张表里，新边缘网关本地需要哪几张？（参考 §7 表）
- [ ] 老网关 11 个 Controller，哪些必须以 1:1 兼容形式存在于新网关？（答：仅 `/connect/*` 与 `/synchronous/*`）
- [ ] 老网关 4 个定时任务，哪些保留、哪些丢弃？（保 2 弃 2）
- [ ] 哪些"看起来重要但实际未启用"的代码？（ActiveMQ 两个 listener）
- [ ] 哪些是"边缘绝对不能再做"的？（用户认证、外部系统推送、Excel）
