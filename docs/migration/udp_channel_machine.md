# 老系统驱动剖析 · 信道机驱动 `udp_channel_machine`

> **目的：** 让接手新网关重构的开发同学，在不接触老系统、也不需要厂商文档的前提下，能完整理解这个驱动的工作原理、私有协议、依赖契约和设计陷阱。
>
> **来源：** `/Users/nijie/Documents/netflex.old/Drive/驱动打包/信道机最新驱动（电池蓝牙信息上报）/20240416/udp_channel_machine-1.0.0.zip`
> **反编译产物：** `/Users/nijie/Documents/netflex.old/Drive-decompiled/udp_channel_machine/`（CFR 0.152，37 个 `.java`，约 3600 行）
> **`device-xml.xml`：** 名为 *和源信道机驱动*，code `HY-CHANNEL-V1.0.0`
> **本文版本：** 2026-04-13

---

## 1. TL;DR

- **是什么**：一个独立的 Spring Boot + Netty 进程，把"信道机/对讲机"硬件接入老网关 `networks` (Spring，:9009)。
- **怎么跑**：`bin/start.sh` 启动 `java -classpath ... com.cn.cz.connection.middleware.UdpChannelMachineApplication`。
- **三个监听点**
  - **UDP 30000** — 收信道机上行报文（**协议端口，硬编码在 `NettyServer.java`**）
  - **TCP 8049** — Spring HTTP，暴露 `POST /operation/modify` 给老网关下发参数
  - HTTP 客户端，定时回调老网关 10 个 `/connect/*` 与 `/synchronous/*` 端点
- **核心价值**
  1. 信道机/对讲机 **私有 HEX-on-UDP 协议** 的解析与组帧（`SZBUtil`）
  2. AMBE 数字语音 → MP3 **录音落盘**（`JMBEUtil` + jmbe + java-lame）
  3. 心跳/参数/告警/电池/蓝牙 全口径上报与状态机管理
- **致命弱点**：所有线程都是 `Thread.run()` 假并发；同步 HTTP 跑在 Netty IO 线程上；状态全是无锁静态 HashMap；`localhost:9009` 写死。

---

## 2. 部署与配置

### 2.1 ZIP 包目录

```
udp_channel_machine-1.0.0/
├── bin/                 # 启停脚本
│   ├── start.sh
│   ├── shutdown.sh
│   ├── restart.sh
│   └── serverStatus.sh
├── classes/             # 编译产物（无源码）
│   └── com/cn/cz/connection/middleware/...
├── conf/
│   ├── application.properties
│   └── logback-spring.xml
├── lib/                 # 依赖 jar（约 80 个，含 jmbe/lame/netty/spring）
└── xml/
    └── device-xml.xml   # 设备能力描述（参数、单位、可选值）
```

### 2.2 `application.properties` 全字段

```properties
server.port=8049                              # Spring HTTP 端口
logging.config=classpath:logback-spring.xml
connect.time.cron=0 */2 * * * ?               # 配置同步 cron（2 分钟）
heart.beat.cron=0 */2 * * * ?                 # 心跳判定 cron（2 分钟）

dev.param.and.alarm.url=http://localhost:9009/connect/getDriveParamAlarmInfo
all.dev.ips.url=http://localhost:9009/connect/getAllDevIds
dev.status.off.or.on.url=http://localhost:9009/connect/updateDriveStatus
update.dev.param.value.url=http://localhost:9009/connect/updateDriveInfo

device.type=4                                 # 0=数字近端机 1=数字远端机 2=模拟近端机 3=模拟远端机 4=信道机 5=对讲机
xt.space=120                                  # 心跳超时阈值（分钟）
drive.models=Mark1000 MAX                     # 设备型号过滤
```

### 2.3 启动方式

```bash
cd udp_channel_machine-1.0.0/bin
./start.sh   # 内部走 nohup java -classpath ... com.cn.cz.connection.middleware.UdpChannelMachineApplication
```

Spring Boot 起来后，在 `UdpChannelMachineApplication.main()` 末尾 **额外另起一个 Java Thread** 跑 `NettyServer.serverStart()` 监听 UDP 30000。

> ⚠️ **重要事实**：UDP 端口 30000 **不在配置里**——它写死在 `NettyServer.java:36`。多实例部署必须改源码。

---

## 3. 端到端数据流

```
                ┌────────────────────────────────────────────────────┐
                │          老网关 networks  (Spring, :9009)            │
                │                                                    │
                │    /connect/getDriveParamAlarmInfo     ◄──────┐    │
                │    /connect/getAllDevIds               ◄──────┤    │
                │    /connect/updateDriveStatus          ◄──────┤    │
                │    /connect/updateDriveInfo            ◄──────┤    │
                │    /connect/updateDeviceBasicInfo      ◄──────┤    │
                │    /connect/updateRecordInfo           ◄──────┤    │
                │    /connect/updateTalkieReportInfo     ◄──────┤    │
                │    /synchronous/synRecordingFile       ◄──────┤    │
                │    /synchronous/talkieReportInfo       ◄──────┤    │
                └─────────┬──────────────────────────────────────────┘
                          │ POST /operation/modify         │ HTTP form-urlencoded
                          ▼                                │
                ┌────────────────────────────────────────────────────┐
                │          本驱动 (Spring :8049 + Netty :30000/UDP)    │
                │                                                    │
                │  ServerHandler.channelRead0(packet):               │
                │     SZBUtil.decodeRes(hex) → KV map                │
                │       devId / XT / HJ / talkie / V_GJZT_* / C_SBXX_*│
                │     → 启动多个 (.run()) 同步 HTTP 推送给网关          │
                │                                                    │
                │  SynchronizationTask (cron 2 min):                 │
                │     · DeviceInfoTask  → 拉网关参数 → 下发查询命令     │
                │     · heartBeat       → 比较 heartMap 判断在线/离线   │
                │                                                    │
                │  OperationMachineController (POST /operation/modify):│
                │     接收网关下发 → SZBUtil.getSCommand() → UDP 写回   │
                └─────────┬──────────────────────────────┬──────────┘
                          │ UDP 30000                    │ UDP
                          ▼                              ▼
                ┌────────────────┐              ┌────────────────┐
                │ 信道机 #1       │   ......     │ 信道机 #N       │
                │ Mark1000 MAX   │              │                │
                └────────────────┘              └────────────────┘
```

---

## 4. UDP 私有协议详解（**最重要的一节**）

### 4.1 报文整体结构

设备发上来的是 **HEX 字符串**，按空格分成单字节序列。`SZBUtil.decodeRes` 处理：

| 字节下标 | 含义 | 取值示例 |
|---|---|---|
| `[0]` | 帧头/魔数 | `48` （必须） |
| `[1]..[3]` | 协议固定 | `01 00 ??` |
| `[4]..[7]` | **devId**（4 字节） | `00 00 27 11` |
| `[8]` | **消息类型** | `22` / `31` / `F1` / `F2` / `10` / `81` |
| `[9]` | 子段 | 协议预留 |
| `[10..11]` | **载荷长度 cLng** | 2 字节 BE |
| `[12..12+cLng-1]` | **载荷字节** `arrVal[]` | 由消息类型决定切片规则 |

> 🔑 **校验首字节 `48` 不通过则整包丢弃**，整个驱动里没有 CRC 校验上行包（只在下行 `getCRC` 时用到）。

### 4.2 上行消息类型完整对照

| `[8]` | KV key 输出 | 含义 | 业务用途 |
|---|---|---|---|
| `22` + `arrVal[0]==0x00` | `devId` / `C_SBXX_SBID` / `C_SBXX_SBSN` / `C_SBXX_SBMN` | **首次注册**：设备 ID（4B 整数）+ SN（17B ASCII）+ MN（9B ASCII） | 触发驱动向网关取该设备的参数/告警定义 |
| `22` + `arrVal[0]!=0` | `V_SBPD/V_SXPL/V_XXPL/V_FSGL/V_XDLX/V_XYLX/V_SM/V_JSYYLX/V_JSYYZ/V_FSYYLX/V_FSYYZ/V_XDDK` | **参数值上报**（12 个字段） | 同步频率/功率/静噪/语音码 → 上报给网关 |
| `31` + `arrVal[0]==0x02` | `talkie`（11 字段，蓝牙模式） | 对讲机蓝牙信息 | 蓝牙地址、对端 ID 等 |
| `31` + `arrVal[0]==0x01` | `talkie`（11 字段，电池模式） | 对讲机电池信息 | 电池 ID、状态、电量 |
| `F1` + `arrVal[0]==1` | `V_GJZT_WDGJ=1` | **温度告警** | 主告警事件 |
| `F2` | `V_GJZT_ZBGJ`、`V_ZBB` | **驻波告警** + 驻波比 | 主告警事件 |
| `10` | `XT=0000` | **心跳** | 写 `heartMap[ip]=now` |
| `81` + `arrVal[21]==0x00` | （无 KV） | **通话开始** | 写 `startTimeMap[V_THBX]=now` |
| `81` + `arrVal[21]==0x01` | （无 KV） | **通话语音帧** | AMBE 字节追加到 `mAudioBytesMap[V_THBX]` |
| `81` + `arrVal[21]==0x02` | `HJ`（7 字段） | **通话结束** | jmbe 解码 → 落盘 MP3 → 上报录音元数据 |
| 其他 | 返回 `null` | 未识别帧 | 静默丢弃 |

#### 4.2.1 `22` 类型字段切片（参数上报）

```
arrVal index:  0   1     2..5      6..9      10  11  12  13  14  15  16  17  18
含义:          类  V_SBPD V_SXPL    V_XXPL    FSGL XDLX XYLX SM  JSYYLX JSYYZ FSYYLX FSYYZ XDDK
```

频率字段（`V_SXPL/V_XXPL`）做了 **`hex →int → /1,000,000` 转 MHz**。
语音码（`V_JSYYZ/V_FSYYZ`）按 `V_*YYLX` 分流到三张码表 `YYBM_0/1/2` 翻译成可读字符串。

#### 4.2.2 `31` 类型字段切片（对讲机上报）

```
共 22-30 字节 arrVal：
  [0]  PARAMTYPE   01=电池, 02=蓝牙
  [1]  SOURCE
  [2..9]  JHFSN        (8B)
  [10..13] ZJID        (4B 主叫 ID)
  [14..17] BJID        (4B 被叫 ID)
  [18] HJLX            呼叫类型
  [19] TXSX            通信时隙
  [20] REPLY           应答标志
PARAMTYPE=02 时:
  [21..]  BLUETOOTH    剩余字节为蓝牙地址
PARAMTYPE=01 时:
  [21..29] CELLID      电池 ID (9B)
  [30] SBSJ            前 4 bit = 状态码 (查 getCellStatus)，后 4 bit = 电量等级
```

#### 4.2.3 `81` 类型（通话）三段式

```
arrVal[0..1]   V_THBX     通话编号 (2B)
arrVal[2..9]   V_JHFSN    呼号 SN (8B)
arrVal[10..13] V_JHFID    主叫 ID (4B)
arrVal[14..17] V_JSFID    被叫 ID (4B)
arrVal[18]     V_HJLX     呼叫类型
arrVal[19]     V_THSX     时隙
arrVal[21]     ★ 子类型：00=开始, 01=语音帧, 02=结束

子类型 01:
  arrVal[24..]  每 9 字节为一个 AMBE 帧
                → JMBEUtil.setmAudioBytes(frame, V_THBX) 累积到 mAudioBytesMap

子类型 02:
  从 mAudioBytesMap 取出该通话的全部 AMBE 帧
  → JMBEUtil.decode()           AMBE → PCM float[]
  → JMBEUtil.recordMP3()        PCM → MP3 (16 kbps, VBR)
  → 落盘 /home/talkieVoice/YYYY/MM/DD/{主叫ID}_{被叫ID}_{HHmmss}.mp3
  → put("HJ", "{V_THBX},{V_JHFID},{V_JSFID},,{V_HJLX},{V_THSX},{file_path}")
```

### 4.3 下行命令组帧（`SZBUtil.getSCommand`）

```
帧头     48 01 00 01
设备ID   {devId}      (4 字节)
固定段   20 00 00 12
载荷     12 个参数 HEX 拼接：
         V_SBPD(1B) V_SXPL(4B) V_XXPL(4B) V_FSGL(1B)
         V_XDLX(1B) V_XYLX(1B) V_SM(1B) V_JSYYLX(1B)
         V_JSYYZ(1B) V_FSYYLX(1B) V_FSYYZ(1B) V_XDDK(1B)

频率字段需 *1,000,000 后转 4 字节 HEX
其余字段直接 intToHex(value, byte_length)
```

固定查询命令 `getQCommand()`：`48 01 00 08 00 00 27 10 21 00 00 01 01`

### 4.4 CRC16-CCITT (`SZBUtil.getCRC`)

```
多项式 POLYNOMIAL = 0x1021 (CCITT-FALSE 同款)
初值 CRC = 0
对每个字节，做 8 轮：
  word = CRC ^ (byte << 8)
  CRC <<= 1
  if (word & 0x8000) CRC ^= 0x1021
  byte <<= 1
最终取 CRC 低 16 bit，高低字节交换后输出（小端）
```

> ⚠️ **当前驱动里 `getCRC` 在 ServerHandler 接收路径上没有调用**——只在下行命令组帧的部分场景用。Python 移植可优先实现，并用 `crcmod.predefined.mkPredefinedCrcFun('xmodem')` 验证一致性。

### 4.5 真实测试样本（来自 `SZBUtil.main`）

```
48 01 00 89 00 00 27 11 31 00 00 1F 01 00 32 33
30 35 30 30 30 35 00 00 01 41 00 00 00 03 00 00
00 32 32 33 31 32 31 30 31 36 06
```
↑ 这是一个 `31` 类型、`PARAMTYPE=01`（电池模式）的对讲机上报，devId = `00 00 27 11`，载荷长度 `00 1F` = 31 字节。可以拿来作 Python 解析器的第一个金标用例。

---

## 5. 参数与码表（`CommonConstant`）

```java
DEVICE_PARAM = ["V_SBPD","V_SXPL","V_XXPL","V_FSGL","V_XDLX","V_XYLX",
                "V_SM","V_JSYYLX","V_JSYYZ","V_FSYYLX","V_FSYYZ","V_XDDK"]
```

**语音码表**（`V_JSYYLX` / `V_FSYYLX` 的取值决定查哪张表，下标用 `V_JSYYZ` / `V_FSYYZ` 的 hex int 值）

| 表 | 含义 | 长度 | 内容形态 |
|---|---|---|---|
| `YYBM_0` | CTCSS 模拟亚音频 | 51 | `"62.5", "67.0", … "254.1"` |
| `YYBM_1` | CDCSS 数字 I 系列 | 83 | `"023I", "025I", … "754I"` |
| `YYBM_2` | CDCSS 数字 N 系列 | 83 | `"023N", "025N", … "754N"`（注意 `503N` 后有重复 `703N`，疑似厂商笔误） |

**电池状态码表**（`SZBUtil.getCellStatus`）

| 4-bit | 含义 |
|---|---|
| `0000` | CELL_STATE_INVALID |
| `0001` | CELL_STATE_FAULT |
| `0010` | CELL_STATE_CAPLOW |
| `0011` | CELL_STATE_TEMPHIGH |
| `0100` | CELL_STATE_TEMPLOW |
| `0101` | CELL_STATE_VOLTHIGH |
| `0110` | CELL_STATE_VOLTLOW |
| `0111` | CELL_STATE_GOOD |
| `1001` | CELL_STATE_EXCELLENT |
| `1011` | CELL_STATE_COMMONLY |

---

## 6. 内存状态（`NettyConfig`）

```java
public class NettyConfig {
    public static ChannelGroup group;                              // 全部已连 channel
    public static Map<String,Channel> channelMap;                  // ip → channel
    public static Map<String,ChannelHandlerContext> chHanConMap;   // ip → ctx (用于回写)
    public static Map<String,DatagramPacket> datagramPacketMap;    // ip → 最近一包 (用于取 sender)
    public static Map<String,Date>   heartMap;                     // ip → 最近心跳时间
    public static Map<String,String> codeMap;                      // "ip/devId" → 设备 code
    public static Map<String,String> devIdMap;                     // ip → devId
    public static Map<String,List<byte[]>> mAudioBytesMap;         // V_THBX → AMBE 累积
    public static Map<String,Date>   startTimeMap;                 // V_THBX → 通话开始
    public static Map<String,Date>   endTimeMap;                   // V_THBX → 通话结束
}
```

**特征：**
- **全部静态 `HashMap`，无锁**——多线程下 `for-each` 期间被改会抛 ConcurrentModificationException
- **进程重启全丢**——必须等设备主动重发 devId 才能重建状态
- 设备掉线 (`channelInactive`) 会清理对应 ip 的所有条目，但 `codeMap` 用 `"ip/devId"` 作 key，devId 拿不到时会清错（注意此 bug）

---

## 7. 与老网关的 HTTP 接口契约

驱动**全部 HTTP 调用都是 form-urlencoded POST**，body 是单字段的 JSON 字符串。

| 调用方向 | URL | 调用点 | 入参字段 | 期望响应 |
|---|---|---|---|---|
| 驱动→网关 | `/connect/getDriveParamAlarmInfo` | `ServerHandler.channelRead0` (devId/HJ/talkie 收到时) `SynchronizationTask.DeviceInfoTask` | `ip`, `type` | `{errorNo:"0", data: ConnectDriveResp}`，含 `devCodeList`、`devParamList`、`devAlarmList` |
| 驱动→网关 | `/connect/getAllDevIds` | `SynchronizationTask.heartBeat` | `models` | JSON array of `DevIdsResp{ip, code}` |
| 驱动→网关 | `/connect/updateDriveStatus` | `UpdateDevOnlineStatusThread` | `devStatusList` (JSON 数组) | 任意（不读） |
| 驱动→网关 | `/connect/updateDriveInfo` | `UpdateDevParam` | `devParamValDto` (JSON 数组) | 任意 |
| 驱动→网关 | `/connect/updateDeviceBasicInfo` | `UpdateDevBasicInfo` | `devBasicInfoDto` (JSON 数组) | 任意 |
| 驱动→网关 | `/connect/updateRecordInfo` | `UpdateRecordInfo.run` | `recordInfoDto` (JSON 数组) | 任意 |
| 驱动→网关 | `/synchronous/synRecordingFile` | `UpdateRecordInfo.run1` | `recordInfoDto` (JSON 数组) | 任意（疑似云端） |
| 驱动→网关 | `/connect/updateTalkieReportInfo` | `UpdateTalkieReportInfo.run` | `talkieReportInfoDto` (JSON 数组) | 任意 |
| 驱动→网关 | `/synchronous/talkieReportInfo` | `UpdateTalkieReportInfo.run1` | `talkieReportInfoDto` (JSON 数组) | 任意（疑似云端） |
| 网关→驱动 | `POST /operation/modify` (端口 8049) | `OperationMachineController` | `OperationReq{type, devParamList}` JSON | `ReturnDataBean{errorNo, errorInfo}` |

> **新网关兼容老驱动只需实现这 9 个驱动→网关端点。** `synchronous/*` 看起来是云端直推备份，可以与 `connect/*` 复用同一处理函数。

---

## 8. 调度任务（`SynchronizationTask`）

| 任务 | Cron | 行为 |
|---|---|---|
| `DeviceInfoTask`（无 `@Scheduled`，可能漏注） | 配置 `connect.time.cron` 但实际未被调起 | 遍历 `NettyConfig.group`，向网关取 `ConnectDriveResp`，对每个有参数/告警的设备启 `MakeCodeAndSendThread` 下发查询命令 |
| `heartBeat` | `${heart.beat.cron}` 默认 2 分钟 | 拉网关 `getAllDevIds` 全设备列表，与 `heartMap` 对比 → 超过 `xt.space=120` 分钟无心跳判定离线 → 批量 `updateDriveStatus` |

> ⚠️ **`DeviceInfoTask` 未挂 `@Scheduled`** 是反编译看到的事实——可能是反编译丢了注解，也可能本来就需要外部触发。Python 重写时建议明确改成定时任务。

---

## 9. JMBE 音频解码（核心商业价值）

```java
Class<?> clz = Class.forName("jmbe.JMBEAudioLibrary");        // 反射加载
IAudioCodecLibrary lib = (IAudioCodecLibrary) clz.newInstance();
IAudioCodec codec = lib.getAudioConverter("AMBE 3600 x 2450");// AMBE 3600 bit/s 编码
for (byte[] frame : voiceBytes) {
    float[] pcm = codec.getAudio(frame);                       // 9 字节 AMBE → 160 个 float PCM
    audioBuffers.add(pcm);
}
MP3AudioConverter converter = new MP3AudioConverter(16, false); // 16 kbps, VBR
byte[] mp3 = converter.convertAudio(audioBuffers);
```

**为什么必须保留 Java 进程**：
- AMBE 是 DMR/P25 数字对讲行业标准，**专利受限**
- jmbe 是少数（且唯一开源）能解 AMBE 3600 x 2450 的实现
- Python/Node 生态没有等价库
- 自己实现需要 DSP 知识 + 数月工期 + 法律风险

**移植建议**：把这段独立成 sidecar（`audio-decoder-service`），HTTP 接受 `POST /decode`，请求体是 AMBE 字节，响应回 MP3 字节。新网关其他部分都用 Python，只这一个微服务保留 Java。

---

## 10. 反编译产物索引

| 文件 | 行数 | 你需要看的原因 |
|---|---|---|
| `UdpChannelMachineApplication.java` | 32 | 入口，看 Spring + Netty 启动顺序 |
| `netty/NettyServer.java` | 81 | UDP 端口写死处 (`port=30000`)、Netty Bootstrap 配置 |
| `netty/NettyConfig.java` | 39 | **全部静态共享状态在这里** |
| `netty/ServerHandler.java` | 285 | **核心调度器**，KV 收到后分发到各处理逻辑 |
| `common/SZBUtil.java` | **722** | **协议解析/组帧/CRC/MP3 落盘，最值钱的一个文件** |
| `common/CommonConstant.java` | 15 | 12 个参数码 + 三张语音码表 |
| `common/JMBEUtil.java` | 156 | AMBE → PCM → MP3 的胶水 |
| `common/InvokingThreeMethod.java` | 61 | 通用 HTTP 客户端（form-urlencoded） |
| `controller/OperationMachineController.java` | 31 | 网关 → 驱动 单一入口 `/operation/modify` |
| `service/Impl/OperationMachineServiceImpl.java` | 89 | 命令组帧 + UDP 回写 |
| `schedule/SynchronizationTask.java` | 134 | 心跳判定 + 配置同步 |
| `thread/MakeCodeAndSendThread.java` | 87 | 下发查询命令的"线程"（实际同步） |
| `thread/UpdateDevParam.java` 等 5 个 thread | 各 ~50 | 上报到老网关的 5 类 HTTP 推送 |
| `dto/*.java` (10 个) | 各 ~30 | 字段结构定义 |
| `request/*.java` (2 个) | 各 ~20 | controller 入参 |
| `response/*.java` (2 个) | 各 ~25 | 网关响应反序列化 |

---

## 11. 已知缺陷与设计警告（移植时**必须**修正）

| 编号 | 严重度 | 问题 | 文件:行 | 修正建议 |
|---|---|---|---|---|
| D-01 | 🔴 高 | `new XxxThread().run()` 而非 `.start()`，整段是同步 | `ServerHandler:180,232,266`、`SynchronizationTask:81,106,126` | Python 改用 asyncio Task / threadpool |
| D-02 | 🔴 高 | 同步 HTTP 调用嵌在 Netty IO 线程 | `ServerHandler:132,150,190` | 异步化 + 队列解耦 |
| D-03 | 🔴 高 | 全部状态裸露的静态 `HashMap`，无锁 | `NettyConfig.java` | 用 `dict` + `asyncio.Lock`；或 Redis |
| D-04 | 🟡 中 | UDP 端口 30000 写死，多实例必须改源码 | `NettyServer.java:36` | 改 `application.properties` 配置 |
| D-05 | 🟡 中 | 网关地址 `localhost:9009` 硬编码在多个 thread 类 | `UpdateDevParam.java:34` 等 5 处 | 抽到环境变量 |
| D-06 | 🟡 中 | `decodeRes` 字段切片靠硬下标，包变形即 OOB | `SZBUtil.decodeRes` 全篇 | 加长度校验、try/except |
| D-07 | 🟡 中 | `setmAudioBytes` 用 `ArrayList.addAll` 累积，长通话内存爆炸 | `JMBEUtil.java:36` | 流式写入临时文件，结束时再封 MP3 |
| D-08 | 🟡 中 | `channelInactive` 清理时 `codeMap` 的 key 是 `"ip/devId"`，但代码里只用 `ip` 删，永远清不掉 | `ServerHandler.channelInactive` | 索引修正 |
| D-09 | 🟢 低 | 大量 `System.out.println("中文")` 当日志，无级别 | 全文件 | 改 logging 模块 |
| D-10 | 🟢 低 | `DeviceInfoTask` 似乎缺 `@Scheduled` 注解 | `SynchronizationTask:69` | 显式定时 |
| D-11 | 🟢 低 | `YYBM_2[60..]` 出现 `503N` 后跟 `703N`，疑似厂商笔误 | `CommonConstant.java:13` | 与厂商核对 |
| D-12 | 🟢 低 | 录音落盘路径 `/home/talkieVoice/YYYY/MM/DD/` 写死，必须 root 可写 | `SZBUtil:612` | 配置化 |

---

## 12. Python 移植路线图

> **🔒 团队决定（2026-04-13）：阶段 A 期间老驱动 ZIP 一字节不动。**
> 与硬编码 URL 相关的所有改造（D-04、D-05、D-08、D-12 等）**全部推迟到阶段 B 之后**，以反向代理或重打包方式集中处理。短期靠"新网关 + nginx 反代占住 `localhost:9009`"实现零驱动改动，详见第 12.1 节。

### 阶段 A：快速兼容（1-2 天，零风险，**驱动零改动**）

**目标：** 让老驱动 ZIP 在新网关下原样跑起来，不动一行 .class，不动 `application.properties`。

**做法：**
1. 新网关用 Flask 暴露 9 个驱动→网关端点（form-urlencoded，JSON-as-string body），DTO/响应形状与第 7 节契约逐字段对齐
2. 新网关本身可以跑在任意端口（例如 `:5000`）
3. **在驱动机器上跑一个 nginx**：监听 `127.0.0.1:9009`，把 `/connect/*` 与 `/synchronous/*` 反代到新网关
4. 驱动 ZIP **不变**，启动后照常往 `localhost:9009` 推数据，nginx 透明转发

**为什么这么做（而不是直接改驱动 URL）：**
- 5 处 URL 是写死在 `.class` 里的（`UpdateDevParam.java:34`、`UpdateRecordInfo.java:32-33`、`UpdateTalkieReportInfo.java:32-33`、`UpdateDevBasicInfo.java:34`），改它们等于反编译重打包——会污染"老驱动只读参考"原则
- 反代方案下，新网关与老驱动**完全解耦演进**，新网关可以随时改端口、迁机器、加 TLS，老驱动毫无感知
- nginx 这一层后续也是天然的灰度开关——可以按驱动 IP 把部分流量分流到不同版本的网关

**验收：** 老驱动 ZIP 解压后 `./start.sh`，从 nginx access log 能看到 9 个端点都被命中，新网关侧能正常落库。

### 阶段 B：协议层 Python 化（3-5 天，中等风险）

1. **`drivers/channel_machine/protocol.py`** —— 翻译以下方法：
   - `decode_response(hex_str)` ← `SZBUtil.decodeRes`
   - `encode_set_command(values: list, dev_id: bytes)` ← `getSCommand`
   - `encode_query_command()` ← `getQCommand`（固定串）
   - `crc16_ccitt(data: bytes)` ← `getCRC`（用 `crcmod` 验证）
   - 内嵌 3 张码表 `YYBM_0/1/2`、`CELL_STATUS_MAP`、`DEVICE_PARAM`

2. **`drivers/channel_machine/server.py`** —— `asyncio.DatagramProtocol` 实现替代 NettyServer

3. **`tests/test_channel_protocol.py`** —— 至少：
   - 用 `SZBUtil.main` 里的样本 `48 01 00 89 ...` 跑通 `decode_response`
   - CRC 与 `crcmod.predefined.mkPredefinedCrcFun('xmodem')` 字节对字节相等
   - 频率字段 `123.4567 MHz ↔ 4B HEX` 双向 round-trip

### 阶段 C：音频微服务化（按需）

把 `JMBEUtil` + `MP3AudioConverter` 抽出来跑成 Java sidecar，新网关的 Python 协议层把 AMBE 帧攒齐后 HTTP POST 给 sidecar 解码。

---

## 13. 给接手同学的检查清单

阅读完本文后，你应当能回答：

- [ ] 设备发了一包 UDP，第几个字节决定消息类型？哪些类型已识别？
- [ ] `81` 通话三段式的子类型怎么区分？AMBE 帧怎么累积？
- [ ] 网关想下发新参数，会调驱动的哪个 HTTP 端点？驱动接到后怎么变成 UDP 包？
- [ ] 驱动需要老网关提供的 9 个端点分别返回什么数据？
- [ ] 心跳超时多久判离线？判定逻辑里设备的"地址"是用 ip 还是 devId？
- [ ] 如果新网关用 Python 重写，哪一段绝对不能 Python 化？
- [ ] 进程重启会丢哪些数据？如何最小化影响？

如果有任何答不上的问题，回去看本文对应章节；仍解决不了，去翻反编译产物索引（第 10 节）里指定的 `.java` 文件。
