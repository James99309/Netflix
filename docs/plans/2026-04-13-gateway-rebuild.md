# 边缘网关重建计划（NetFlex Edge Gateway v1.0）

**日期：** 2026-04-13
**依赖：**
- `docs/plans/2026-04-11-project-conventions.md`（项目通用规范）
- `docs/migration/udp_channel_machine.md`（驱动剖析与移植路线图）
- `docs/migration/netflex30-devices.md`（旧设备模型审计）
- `docs/plans/2026-04-11-alarm-system.md`（告警通道契约，云端已落地）

**角色：** 重建老 Java 网关 (`networks-management`) 的等价物，用 Python 实现。**云端 NetFlex 已就绪，本计划是把"老驱动 ←→ 新云端"之间最后一跳打通**。

**核心原则：**
1. **老驱动一字节不动** — 阶段 A 全程不允许反编译/重打包任何驱动 ZIP
2. **先兼容、再优化** — 先用反代 + Flask 实现老接口契约，让设备数据能流到新云端；协议 Python 化、AMBE sidecar 等放阶段 B/C
3. **云端 API 不为网关让步** — 网关侧做翻译层，把老驱动 form-urlencoded 调用映射到新云端 REST/JWT；不允许在云端加 `/connect/*` 这种历史端点

---

## 0. 来源与事实依据

本计划基于：
- 反编译产物 `/Users/nijie/Documents/netflex.old/Drive-decompiled/`（4 个驱动家族，约 4500 行 .java）
- 老网关 `/Users/nijie/Documents/netflex.old/Gateway/networks/`（Spring Boot Java 源码完整可读）
- 10 个驱动 ZIP 的 `application.properties` + `.class` 字节码硬编码 URL 实测（详见驱动文档第 7 / 11 节）
- 新云端代码 `app/routes/{alarms,recordings,devices,notifications,workorders}.py`

### 0.1 老驱动行为的"已知事实"

| 项 | 事实 | 来源 |
|---|---|---|
| 网关地址 | **全部驱动写死 `http://localhost:9009`** | 10 ZIP 抽查实测 |
| Spring 端口 | 每驱动各异（8019/8029/8039/8049/8059/8069/8091） | `application.properties` |
| 协议端口 | 各驱动自管（信道机 UDP 30000 写死，火警走串口） | 反编译 `NettyServer.java:36`、`HyFireCenterApplication.java` |
| 网关→驱动 | 仅 `POST /operation/modify`（信道机/座充等）；火警驱动无入站 API | 反编译 controller |
| 驱动→网关 | 10 个 HTTP 端点 + form-urlencoded + JSON-as-string body | 反编译各 `Update*.java` thread 类 |

### 0.2 新云端"已落地"的可用接收面

| 资源 | 已有端点 | 是否需要边缘网关推 |
|---|---|---|
| 设备 CRUD | `POST/PUT /api/devices` (JWT 保护) | ✅ 设备首注册时 |
| 告警 | `POST /api/alarms`（待复核入参） | ✅ 火警/温度/驻波告警实时推 |
| 录音 | `POST /api/recordings` + 文件上传 | ✅ 通话结束生成 MP3 后推 |
| 通知 | `notifications.py` | ✅（若云端要主动 push 给值班端） |
| 设备状态 | 沿用 `Device.status / is_online` | ✅ 心跳判定结果 |

> ⚠️ **未确认：** `POST /api/alarms` 与 `POST /api/recordings` 当前是否接受外部（边缘）写入，还是只允许前端 JWT 调用。**阶段 A 第 1 周需要确认并开通"边缘写入凭证"**（建议给网关分配独立 service account + JWT）。

---

## 1. 总体架构

```
┌────────────────────────────────────────────────────────────────────┐
│  云端 NetFlex (Flask + PG，已就绪)                                  │
│    /api/devices  /api/alarms  /api/recordings  /api/notifications  │
└────────────────────────▲───────────────────────────────────────────┘
                         │ HTTPS + JWT (service account)
                         │ POST 单向上行 (网关→云)
┌────────────────────────┴───────────────────────────────────────────┐
│  边缘网关  edge-gateway/  (Python 3.11 + Flask + MySQL，新写)        │
│  ──────────────────────────────────────────────────────────────────│
│  · /connect/* + /synchronous/* + /operation/modify  ← 老驱动契约   │
│  · 设备/驱动 CRUD（前端不必有，本地管理）                            │
│  · 驱动生命周期：subprocess 启停 ZIP                                 │
│  · 上云适配：把 form-urlencoded 翻译成云端 REST/JWT                  │
│  · 本地缓存（MySQL）：device_param、drive_alarm、sync_logs           │
└────────────────────────▲───────────────────────────────────────────┘
                         │ HTTP loopback :9009  (走 nginx 反代)
                         │
┌────────────────────────┴───────────────────────────────────────────┐
│  老 Java 驱动 ZIP（一字节不动）                                      │
│    udp_channel_machine / udp_smart_charge / hy_fire_center / ...   │
│    各自 UDP/TCP/串口 直连硬件                                       │
└────────────────────────▼───────────────────────────────────────────┘
                         │ UDP 30000 / TCP / RS-232
                         ▼
                 信道机 / 座充 / 对讲机 / 火警主机
```

**部署形态：** 单台边缘机（Linux），跑 `nginx + edge-gateway + N 个 driver JVM`。每场地一台。

---

## 2. 阶段划分

| 阶段 | 目标 | 工期估算 | 风险 | 驱动改动 |
|---|---|---|---|---|
| **A** | 让老驱动数据能流到新云端，跑通端到端"真机→云端"链路 | 2-3 周 | 低 | **零** |
| **B** | 协议层 Python 化（信道机优先），逐步替换 Java 驱动；保留 AMBE 解码 Java sidecar | 4-6 周 | 中 | 渐进替换 |
| **C** | 整套云-边一致的 SDK / OTA / 远程诊断 | 后续 | 高 | —— |

**本计划详细覆盖阶段 A**；B/C 列出方向不展开。

---

## 3. 阶段 A 详细任务

### 3.1 仓库与骨架（Day 1-2）

**新建独立仓库** `netflex-edge-gateway`（不混入云端 monorepo）：

```
edge-gateway/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── extensions.py        # SQLAlchemy / requests session / jwt client
│   ├── config.py            # 环境变量
│   ├── models/
│   │   ├── driver.py        # 驱动元数据（ZIP 路径、状态、PID）
│   │   ├── device.py        # 本地设备缓存（与云端同步）
│   │   ├── device_param.py  # 参数值最近一次
│   │   ├── alarm_code.py    # 告警码字典
│   │   └── sync_log.py      # 上云推送队列
│   ├── routes/
│   │   ├── compat.py        # 10 个 /connect/* + /synchronous/* + /operation/modify
│   │   ├── drivers.py       # 驱动管理 (上传 ZIP / 启停)
│   │   ├── devices.py       # 本地设备 CRUD（运维用）
│   │   └── ops.py           # 健康检查、metrics
│   ├── services/
│   │   ├── driver_runtime.py    # subprocess 管理
│   │   ├── xml_parser.py        # device-xml.xml → DriveAlarm/DeviceParam
│   │   ├── cloud_uplink.py      # 异步推送队列
│   │   └── translator.py        # 老驱动入参 ↔ 云端入参
│   └── utils/
│       └── jwt_client.py    # service account JWT 续期
├── nginx/
│   └── localhost-9009.conf  # 反代到 :5000
├── tests/
├── docker-compose.yml       # mysql + nginx + gateway
└── pyproject.toml
```

**技术栈固化：**
- Flask 3.x + SQLAlchemy 2.x（对齐云端代码风格）
- MySQL 8（边缘侧标准，对齐 `MEMORY: 云-边架构`）
- requests（同步 HTTP，足够，无需异步）
- APScheduler（替代 Spring `@Scheduled`）

### 3.2 兼容层端点实现矩阵（Day 3-7，**核心**）

实现 `app/routes/compat.py`，10 个端点：

| # | 端点 | 调用方 | 入参（form-urlencoded） | 处理逻辑 | 响应 |
|---|---|---|---|---|---|
| 1 | `POST /connect/getDriveParamAlarmInfo` | 信道机/座充/远端机/HTTP 摩托家族 | `ip`, `type` | 按 ip 找到本地设备 → 拼 `ConnectDriveResp{devCodeList, devParamList, devAlarmList}` | `{errorNo:"0", data: {...}}` JSON-as-string |
| 2 | `POST /connect/getAllDevIds` | 同上 | `models` | 按型号过滤本地设备列表 → `[{ip, code}]` | JSON 数组 |
| 3 | `POST /connect/updateDriveStatus` | 同上 + 心跳判定 | `devStatusList`（JSON 字符串） | 解析 → 更新 `device.is_online` → 写 `sync_log` | `OK` |
| 4 | `POST /connect/updateDriveInfo` | 信道机/座充家族 | `devParamValDto`（JSON 字符串） | 写 `device_param` 表 → 上云 | `OK` |
| 5 | `POST /connect/updateDeviceBasicInfo` | 信道机家族 | `devBasicInfoDto`（JSON 字符串） | 更新 `device.sn / mn` → 上云 | `OK` |
| 6 | `POST /connect/updateRecordInfo` | 信道机家族 | `recordInfoDto`（JSON 字符串） | 写 `recording` 元数据 | `OK` |
| 7 | `POST /connect/updateTalkieReportInfo` | 信道机家族 | `talkieReportInfoDto`（JSON 字符串） | 写 `talkie_report` | `OK` |
| 8 | `POST /connect/sendMsg` | **火警驱动专用** | `event`（EventDto JSON 字符串） | 解析 → 转告警 → 上云 | `OK` |
| 9 | `POST /synchronous/synRecordingFile` | 信道机家族（云端镜像） | 同 #6 | **直接转推云端 `/api/recordings`** | `OK` |
| 10 | `POST /synchronous/talkieReportInfo` | 信道机家族（云端镜像） | 同 #7 | **直接转推云端** | `OK` |

**实现风格示例**（仅说明结构，不抄进代码）：
```python
@bp.route('/connect/getDriveParamAlarmInfo', methods=['POST'])
def get_drive_param_alarm_info():
    ip = request.form['ip']
    dtype = request.form['type']
    dev = Device.query.filter_by(ip=ip, device_type=dtype).first()
    if not dev:
        return jsonify({'errorNo': '-1', 'errorInfo': 'device not found'})
    resp = build_connect_drive_resp(dev)  # 拼 devCodeList/devParamList/devAlarmList
    return jsonify({'errorNo': '0', 'data': json.dumps(resp)})
```

> ⚠️ **响应格式陷阱：** 老驱动反序列化用 `JSONArray.parseObject(result, ConnectDriveResp.class)`，**`data` 字段必须是 JSON 字符串而非嵌套对象**。这一点必须用真实驱动验证，不能想当然。

### 3.3 驱动生命周期管理（Day 8-10）

**模型：**
```python
class Driver(db.Model):
    id          # PK
    name        # 'udp_channel_machine'
    version     # '1.0.0'
    zip_path    # 解压根目录
    main_class  # 'com.cn.cz.connection.middleware.UdpChannelMachineApplication'
    spring_port # 8049 (从 application.properties 读出)
    status      # stopped/starting/running/error
    pid         # 子进程 PID
    last_started_at
```

**接口：**
- `POST /api/drivers/upload` — 上传 ZIP，解压到 `drivers/{name}-{version}/`，读 `application.properties` 入库
- `POST /api/drivers/{id}/start` — `subprocess.Popen([./bin/start.sh])`，记 PID
- `POST /api/drivers/{id}/stop` — 调 `./bin/shutdown.sh` 或 `os.kill(pid)`
- `GET /api/drivers/{id}/status` — 检查进程存活 + 端口监听
- `GET /api/drivers/{id}/logs?tail=200` — 流 `*.log`

**复用老脚本：** ZIP 内 `bin/start.sh` 和 `bin/shutdown.sh` **完全可用**，不要重写。

### 3.4 device-xml.xml 解析（Day 11）

写 `services/xml_parser.py`，把 `udp_channel_machine-1.0.0/xml/device-xml.xml` 解析成本地表数据：

| 输入字段 | 落地表 |
|---|---|
| `<drive>{name, code, uniqueKey, port, driveType}` | `driver` 表元数据 |
| `<deviceParam><param>` 列表 | `device_param_def`（参数名/编码/单位/取值范围/读写权限） |
| `<deviceModel><model>` | `device.model` 字段允许值 |
| `<alarm>`（部分驱动有） | `alarm_code` 表 |

驱动上传时一次性解析入库；运行时不再读 XML。

### 3.5 上云适配层（Day 12-14）

**核心目标：** 把"老驱动语义"翻译成"新云端 REST"。

写 `services/cloud_uplink.py`：
```python
class CloudUplink:
    def __init__(self, base_url, jwt_provider):
        self.session = requests.Session()
        self.base_url = base_url
        self.jwt = jwt_provider

    def push_alarm(self, alarm_dict):
        # 老驱动给的字段 → 新云端 Alarm 入参
        payload = translator.alarm_old_to_new(alarm_dict)
        return self._post('/api/alarms', payload)

    def push_recording(self, record_dict, mp3_path):
        # multipart 上传 MP3 + 元数据
        ...

    def push_device_status(self, code, online: bool):
        return self._patch(f'/api/devices/by-code/{code}', {'is_online': online})

    def _post(self, path, body):
        headers = {'Authorization': f'Bearer {self.jwt.get()}'}
        r = self.session.post(self.base_url + path, json=body, headers=headers, timeout=10)
        if r.status_code == 401:
            self.jwt.refresh(); return self._post(path, body)
        return r
```

**重试策略：**
- 失败入 `sync_log` 表（同老网关），后台 worker 5 秒间隔重试，指数退避，最大 24h
- 网络持续断开时本地落盘不丢

### 3.6 nginx 反代（Day 15）

`nginx/localhost-9009.conf`：
```nginx
server {
    listen 127.0.0.1:9009;
    location /connect/   { proxy_pass http://127.0.0.1:5000; }
    location /synchronous/ { proxy_pass http://127.0.0.1:5000; }
}
```

驱动 ZIP 一字节不动，照常打 `localhost:9009`，nginx 透明转发到 Flask。

> 💡 **可选：** 若部署机不希望多一层 nginx，Flask 也可直接监听 `:9009`。但 nginx 方案下后续可加 TLS / 限流 / 切流灰度，更值。

---

## 4. 阶段 B 概览（不展开）

参考 `docs/migration/udp_channel_machine.md` 第 12 节。重点：
- 协议层（`SZBUtil.decodeRes/getSCommand/CRC`）翻译为 Python，每个驱动家族单独立项
- AMBE 解码独立成 Java sidecar 微服务
- 信道机驱动 Python 化后，老 Java 信道机驱动从生产摘除，但兼容层端点保留 6 个月（防回滚）

---

## 5. 阶段 C 概览（不展开）

- 网关 OTA：云端推驱动 ZIP，边缘自动升级
- 远程诊断：云端可拉边缘日志/dump
- 边-边互备：双网关心跳，主备切换

---

## 6. 技术债登记（必须在阶段 B 处理）

| ID | 描述 | 影响范围 | 触发条件 | 处理方式 |
|---|---|---|---|---|
| GW-DEBT-01 | 老驱动 5 处 `.class` 内硬编码 `http://localhost:9009/...` | 信道机/座充/远端机/HTTP 摩托家族 | 想把网关移到非 9009 端口 / 非 loopback | 反编译 5 个 thread 类，URL 抽到 properties，重新打包 ZIP；阶段 A 用 nginx 反代规避 |
| GW-DEBT-02 | 火警驱动 `hy_fire_center` 完全无配置文件，URL `http://localhost:9009/connect/sendMsg` 100% 写死 | 火警驱动 | 同上 | 反编译 `UpdateDevParam.class` 重打包 |
| GW-DEBT-03 | 信道机驱动 UDP 端口 30000 写死在 `NettyServer.java:36` | 信道机驱动 | 同机多实例 | 同上 |
| GW-DEBT-04 | 老驱动响应不读 / 超时无重试 / 同步阻塞 IO 线程 | 全部驱动 | 高吞吐场景 | 阶段 B Python 重写时彻底解决 |
| GW-DEBT-05 | 老驱动状态全在静态 HashMap，无锁，进程重启全丢 | 全部驱动 | 大流量并发 / 频繁重启 | 同上 |
| GW-DEBT-06 | `device-xml.xml` 中 `YYBM_2[60..]` 出现重复值 `703N`，疑似厂商笔误 | 信道机数字语音码翻译 | 实际命中该码段 | 与厂商核对原始码表 |

**阶段 A 期间这些条目**：仅记录、不动手。任何"反编译/重打包驱动"的 PR **必须在阶段 B 启动后才允许提交**。

---

## 7. 联调计划（与新云端对接）

### 7.1 前置（联调 W-1）

- [ ] 云端为边缘网关创建 service account（`role=edge_gateway`，独立 JWT）
- [ ] 云端确认 `POST /api/alarms`、`POST /api/recordings` 接受 service account JWT，并返回 `device_id` 用于后续关联
- [ ] 云端文档化"边缘上行入参合约"（一份 `docs/migration/edge-uplink-contract.md`）
- [ ] 准备一台边缘测试机（Ubuntu 22.04，装好 OpenJDK 11 + Python 3.11 + MySQL 8 + nginx）

### 7.2 联调里程碑

| 里程碑 | 验收标准 | 周次 |
|---|---|---|
| **M1** 兼容层 9 端点单测通过 | 本地用 curl 模拟驱动调用，10 个端点 200 OK，DB 正确落记录 | W2 |
| **M2** 信道机驱动跑通 | 在边缘机起信道机驱动 ZIP，无报错日志，nginx access_log 看到 4 个端点周期性命中 | W3 |
| **M3** 真机入网 | 接入 1 台 Mark1000 MAX，能在网关本地 DB 看到 `devId` 注册、心跳、参数上报 | W3 |
| **M4** 上云打通 | 真机数据从边缘→云端 `/api/devices` 可见；离线触发 → 云端状态翻转 | W4 |
| **M5** 火警告警端到端 | 火警驱动接串口主机，触发一次告警，30 秒内云端 `/api/alarms` 列表能看到 | W4 |
| **M6** 通话录音上行 | 信道机一通通话结束，MP3 自动上传到云端 `/api/recordings`，可下载播放 | W5 |

### 7.3 联调期问题分级

- **🔴 必须修复**：兼容层签名不对导致驱动崩溃；上云接口字段缺失
- **🟡 进入技术债**：性能、可观测性、错误处理优化项
- **🟢 记录待评估**：未来可能用到的优化

---

## 8. 验收清单（阶段 A 结束）

- [ ] 边缘网关代码通过 ruff/mypy
- [ ] 10 个兼容端点都有 pytest 覆盖（请求/响应字段对老驱动 DTO 验证）
- [ ] 至少 2 类驱动（信道机 + 火警）真机端到端跑通
- [ ] 云端 service account 凭证轮转流程文档化
- [ ] nginx 反代配置入仓 + Dockerfile 化
- [ ] 一份"边缘部署手册"（如何上一台新场地）
- [ ] `docs/migration/udp_channel_machine.md` 第 12 节阶段 A 章节状态从"待办"标为"已交付"

---

## 9. 不在范围内（明确划掉）

- ❌ 反编译/修改任何驱动 ZIP（推迟到阶段 B）
- ❌ 替换驱动的 UDP/串口协议（保留老 Java 驱动）
- ❌ 边缘侧前端 UI（运维通过 API + 简单 HTML 即可，不做 Vue）
- ❌ 跨边缘机器的协同（单机部署，多场地各自独立）
- ❌ 改云端任何 API 形状（云端为新设计而生，不为兼容老网关让步）

---

## 10. 第一周可启动的具体动作

1. **创建 `netflex-edge-gateway` 仓库**，落 Day 1-2 骨架
2. **抓 5 个真实样本** —— 在测试机起一台老网关 + 一个信道机驱动，把 4 个 URL 的真实请求/响应 dump 下来作为 pytest fixture（**唯一一次需要碰老网关的场景**）
3. **与云端确认 service account 机制** —— 决定 JWT 还是 API key，谁负责签发
4. **拉一份云端 `POST /api/alarms` 入参样本** —— 用作翻译层 mapping 表的源头

---

## 11. 边缘硬件配置要求

### 11.1 工作负载画像

| 组件 | 内存占用 | CPU | 磁盘 |
|---|---|---|---|
| 10~12 个 Java 驱动 JVM | ~3 GB（每个 250 MB） | 通话时满载(JMBE 解码) | 日志 |
| MySQL 8 本地库 | ~1 GB | 低 | 必须 SSD |
| Python Flask 网关 + APScheduler | ~300 MB | 低 | — |
| 录音文件落盘 | — | — | ~1 MB/分钟对讲,主要吃盘 |
| OS(Ubuntu Server LTS) + 预留 | ~1.5 GB | — | — |

**内存底线：16 GB 起；8 GB 塞不下 12 个 JVM。**

### 11.2 三档配置与价格

| 档位 | 适配场景 | CPU | 内存 | 磁盘 | 整机 + 配件(含税) |
|---|---|---|---|---|---|
| **入门** | 试点 / <20 台设备 | 4 核 x86_64(i3-10 / N100 级) | 16 GB DDR4 | 256 GB SSD + 1 TB HDD | **¥5,000 ~ ¥12,000** |
| **主流推荐** ⭐ | 常规交付,20~80 台设备 | 6~8 核(i5-12 / Xeon E 级) | 32 GB DDR4 ECC | 512 GB NVMe + 2 TB HDD | **¥12,000 ~ ¥25,000** |
| **大场景** | 多现场汇聚 / 化工能源等高可用 | 8 核+、ECC、冗余电源 | 64 GB ECC | 1 TB NVMe RAID1 + 4 TB HDD RAID1 | **¥28,000 ~ ¥60,000** |

**参考型号(不背书)：** 研华 ARK-1250L / UNO-2484G、华北工控 BIS-6630、戴尔 R250、联想 SR250 V2。

### 11.3 硬性约束(不可妥协)

1. **架构必须 x86_64** — JMBE 原生库是 x86 编译,ARM(树莓派/香橙派)**直接排除**,除非阶段 B 整套协议 Python 化
2. **至少双网口** — eth0 设备侧局域网(UDP 广播/组播)、eth1 云端上行;两网隔离,防止设备风暴污染上云
3. **至少 1 个串口 or USB-RS485 适配器** — 火警驱动 `hy_fire_center` 用 jSerialComm,物理串口必需;USB 转 485 必须选 FTDI 芯片工业级
4. **SSD 是强制项** — MySQL 跑 HDD 会在驱动启停时卡到不可用;录音归档可以用 HDD
5. **BIOS 必须支持"来电自启"** — 断电恢复后无需人工到现场
6. **工业级整机** — 无风扇或宽温风扇、带看门狗(死机自动重启)、7×24 运行认证

### 11.4 必加配件清单

| 配件 | 价格 | 用途 |
|---|---|---|
| USB-RS485 转换器(FTDI) | ¥80 ~ ¥300 | 火警驱动串口 |
| 双网卡(若主板单口) | ¥150 ~ ¥500 | 隔离设备网/上云网 |
| 小型 UPS(**强烈建议**) | ¥500 ~ ¥2,000 | 断电保护,防 MySQL 数据库损坏 |
| 4G/5G 工业路由器(可选) | ¥500 ~ ¥2,500 | 无固网现场上云 |
| 工业交换机(若无) | ¥300 ~ ¥1,500 | 设备侧 UDP 网络汇聚 |

**配件合计：¥1,500 ~ ¥6,000**

### 11.5 不建议的选择(采购避坑)

- ❌ **ARM 板卡 / 树莓派** — JMBE 原生库跑不起来
- ❌ **消费级 NUC 无 ECC** — MySQL 数据损坏风险
- ❌ **单网口** — 设备广播会污染上云通道
- ❌ **纯机械盘** — 驱动启停 + MySQL 写入会卡死
- ❌ **8 GB 内存** — 12 个 JVM 塞不下,一通话就 OOM
- ❌ **无 UPS** — 一次断电可能毁掉本地 MySQL

### 11.6 采购建议

- **试点期**：入门档即可,¥5k 验证业务跑通
- **正式交付**：强制主流档起步,**¥15k 左右是"坏一次现场就回本"的甜点**
- **甲方报价**：按主流档报价并说明理由;入门档仅作 POC 不承诺 SLA
- **整体预算**：相较老 Java 网关(¥8k~¥15k 工控机),新架构多 Python + MySQL 大约多吃 4 GB 内存,**预算上浮 20~30%**

---

## 12. 数据库 Schema 原则：**不兼容老 18 张表**

### 12.1 核心决定

> **边缘网关数据库为全新 schema,不保留/不兼容老 Java 网关的 18 张表。**
> 驱动只走 HTTP,schema 改动对驱动透明,因此无兼容性负担。

### 12.2 老表 → 新表映射(18 → 7,减 61%)

| 老表 | 新表处理 | 理由 |
|---|---|---|
| `device` + `dev_attr` + `dev_attr_val` + `dev_param` + `dev_param_val`(5 张) | 合并为 `device` + `device_param` | 老 schema "属性-属性值-参数-参数值" 四层抽象过度设计 |
| `drive_info` + `drive_model` | 合并为 `driver`(型号放 `device.model` 字段) | 减少不必要的关联 |
| `recording_file_info` | 改名 `recording` | 命名统一 |
| `drive_alarm` | 改名 `alarm_code` | 语义更准 |
| `sync_logs` | 改名 `sync_log`(单数) | 对齐 Python/SQLAlchemy 惯例 |
| `alarm` | ❌ 不建 | 告警全生命周期在云端 |
| `user`、`push_rule`、`push_rule_event`、`net_system`、`dictionary`、`pdt_send_obj`、`scheduled_task` | ❌ 不建 | 对应 §7 的"废弃"或"迁云端"决策 |

新建表(7 张):`driver` / `device` / `device_param` / `alarm_code` / `sync_log` / `recording` / `talkie_report`

### 12.3 命名 / 规范要求

所有新表必须遵循:
- **单数表名**(`device` 而非 `devices`)
- **下划线命名**(`device_param` 而非 `devParam`)
- **软删除**:有前端可删除能力的表必须有 `deleted_at`(对齐项目 `CLAUDE.md`)
- **UTC 时间戳**:`created_at` / `updated_at` 默认 `datetime.now(timezone.utc)`
- **外键显式命名**:`ForeignKey('device.id')` + 明确 `name` 约束

### 12.4 历史数据迁移策略

| 场景 | 处理方式 |
|---|---|
| **新现场部署** | 直接新建库,零历史包袱 |
| **老现场原地升级** | 写一次性 ETL 脚本做字段映射,跑完立即扔。**不保留老表、不做双写** |
| **告警/录音历史** | 云端是真源,边缘不回填 |
| **设备参数缓存** | 驱动启动会自动重新拉取(`/connect/getDriveParamAlarmInfo`),无需迁移 |

### 12.5 禁止事项

- ❌ 保留老表名做 "兼容层"
- ❌ 在新库建老表的视图别名
- ❌ 双写(新老表同时写)
- ❌ 从老库"在线同步"数据到新库

理由:这些做法都会把老 schema 的技术债带入新系统,抵消重建的收益。

---

**计划批准后**：开 GitHub project board，按本文 §3 拆任务，每个 issue 引用本文锚点。
