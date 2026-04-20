# 告警系统实施计划

**日期：** 2026-04-11
**依赖：** `docs/plans/2026-04-11-project-conventions.md`
**角色：** 告警是第一个按新规范落地的样板模块，同时是**云-边两层架构**里第一个需要和旧 Gateway 对接的数据管道。
**原则：** **先满足旧版本已有能力，再在不破坏兼容的前提下做现代化改造。**

---

## 0. 来源与事实依据

本计划基于对 NetFlex.old 的实际代码审阅，**不做发明**。关键事实如下：

### 0.1 旧 Gateway 侧（Java / MySQL，边缘）

**`alarm` 表**（`entity/Alarm.java` + `AlarmMapper.xml`）：

| 列 | 类型 | 含义 |
|---|---|---|
| `id` | INTEGER PK | |
| `dev_id` | INTEGER | 设备 id |
| `alarm_type` | VARCHAR | 告警类型编码（对应 `drive_alarm.alarm_code`） |
| `alarm_times` | INTEGER | **告警次数**（去重计数器） |
| `status` | VARCHAR | **只有两态：`"0"` 未处理 / `"1"` 已处理** |
| `create_time` | TIMESTAMP | |
| `update_time` | TIMESTAMP | |

**`drive_alarm` 表**（字典表，每个驱动发布的告警码）：

| 列 | 类型 | 含义 |
|---|---|---|
| `id` | PK | |
| `alarm_name` | VARCHAR | 告警类型名称 |
| `alarm_code` | VARCHAR | 告警类型编码 |
| `drive_id` | INTEGER | 所属驱动 |

**`sync_logs` 表**（通用推送队列，告警/录音共用）：

| 列 | 含义 |
|---|---|
| `type` | `0`=通信录音 / `1`=告警 |
| `foreign_id` | 关联外键（到 `recording_file_info` 或 `alarm`） |
| `state` | `0`=未推送 / `1`=成功 |
| `num` | 已推送次数 |
| `info` | 第三方返回信息 |

### 0.2 旧云端侧（Laravel / MySQL）

**`alarm_logs` 表**（`create_alarm_logs_table.php`）：

```php
$table->unsignedBigInteger('device_id')->default(0);
$table->unsignedInteger('system_id')->default(0);
$table->unsignedTinyInteger('type')->default(0);          // 告警类型
$table->unsignedTinyInteger('status')->default(0);        // 0-待处理 1-已处理
$table->unsignedInteger('order')->default(50);
$table->unsignedInteger('alarm_time')->nullable();
$table->string('tag')->default('');
$table->timestamps();
```

云端也是 **2 态** status。

### 0.3 告警码词典

**`config/alarm_type.php` 共 30 个告警码**（不是 41；之前记忆有误，已修正），全部是 **PDT/DAS 无线电台基站**领域的硬件告警：

```
1 风扇告警            2 掉电告警           3 功放电压上限告警   4 功放电压下限告警
5 驻波告警            6 过温告警           7 发射功率下线告警   8 联网告警
10 下行输入过功率告警  11 上行输出过功率告警 12 收无光告警       14 收无光告警
16 发无光告警         18 发无光告警         20 模组故障         21 离线告警
22 光口0断开          23 光口1断开          24 光口2断开         25 光口3断开
29 下行输出过功率告警  31 上行ALC告警        32 下行ALC告警       35 欠功率告警
36 欠压告警           37 电压低告警          38 温度过高告警      39 温度过低告警
40 电压过高告警        41 电压过低告警
```

注意：**编码不连续**（跳过 9、13、15、17、19、26~28、30、33~34），有**两组重名**（收无光 12/14、发无光 16/18），这是旧系统的真实情况，**按原样入库，不重新编号**。

### 0.4 旧去重 & 状态机逻辑（`DriveConnectServiceImpl`）

```java
// 同设备 + 同 alarm_type 未找到记录 且 上报值 "1"
if (alarm == null && paramValue.equals("1")) {
    insert(new Alarm{alarm_type, alarm_times=1, dev_id, status="0"});
    insert(new SyncLogs{type=1, foreign_id=alarm.id, state=0, num=0});
}
// 已存在记录 且 再次上报 "1"
else if (alarm != null && paramValue.equals("1")) {
    alarm.alarm_times++;
    alarm.status = "0";
    alarm.update_time = now();
    update(alarm);
}
// 已存在记录 且 上报 "0"（告警解除）
else if (alarm != null && paramValue.equals("0")) {
    alarm.status = "1";
    update(alarm);
}
```

**关键约定：**
- **告警设备上报值自动切换 status**：值 `"1"` 代表告警出现（→status=0 未处理），值 `"0"` 代表告警恢复（→status=1 已处理）。status 本质上是"**当前是否仍在告警态**"，不是"**人工是否已确认**"。
- **去重靠复合唯一键** `(dev_id, alarm_type) WHERE status='0'`：只要当前有一条活动告警，重复上报只增 `alarm_times`，不新建行。
- **没有时间窗口**：旧版是"告警持续期间始终累加"，没有 5 分钟/15 分钟的滑窗概念。先按实际实现写，不发明窗口。

### 0.5 旧推送管线（`SystemsIsOnlineTask.sendCall`）

每个配置周期（由 `third.send.cron` 控制，默认约 30s）：
1. 扫 `sync_logs WHERE state=0 AND num < thirdSendNum`
2. 对每条记录，按 `type` 分派：`type=1` 取告警详情，`POST thirdAlarmUrl` 带字段 `id/dev_name/type_code/alarm_name/alarm_type/alarm_value/create_time`
3. 成功 → `state=1`；失败 → `num++`

**关键点：**
- 推送 payload 里有 `alarm_value`：`"0".equals(status) ? 1 : 0`，即 **status=0（活动）→ alarm_value=1**、**status=1（恢复）→ alarm_value=0**，供第三方区分"出现/恢复"事件。
- 同一条 `alarm` 记录在生命周期内会被推送**两次**：出现一次、恢复一次。云端必须能幂等接收。

### 0.6 旧前端 3 页（Vue2 + Element UI）

| 页面 | 路径 | 数据差异 |
|---|---|---|
| **实时告警** | `RealTimeAlarm/index.vue` | 查询带 `real_time: 1` 参数，只显示当前活动告警（status=0） |
| **历史告警** | `HistoryAlarm/index.vue` | 不带 `real_time`，显示全部，额外展示"告警完结时间" |
| **告警规则** | `AlarmRules/index.vue` | 4 组设备类型（信道机/近端机/远端机/合路器）每组一套勾选式规则 |

三页共享同一份设备类型下拉（信道机/近端机/远端机/天线/对讲机/分路器/双工器/合路器）和同一套过滤条件（设备类型、SN、时间范围）。

**AlarmRules 页面**有一个关键观察：**旧版这页是"前端勾选 + 后端存配置"，但存哪没看到控制器实现**。可以认为旧版实际没落地到表，前端 POST 到一个空端点。**新版我们补一张 `alarm_rules` 表把它做真。**

---

## 1. 范围与非范围

### MVP 范围

- `alarms` 表 schema（兼容旧字段 + 现代化扩展）
- 30 个告警码 seed + `alarm_codes` 字典表
- `alarm_rules` 表 + 规则编辑 API（新做，旧版空洞补齐）
- API：列表 / 详情 / 处理 / stats / **批量上报** / 规则 CRUD
- 前端 3 页：`AlarmsRealtime.vue` / `AlarmsHistory.vue` / `AlarmRules.vue`
- Dashboard 卡片：未处理数量 + 最近 N 条
- 去重：**同 `(device_id, alarm_type) WHERE status='pending'` 唯一**，重复上报只递增 `alarm_times`
- 与旧边缘推送协议对齐的**批量上报端点**（等未来边缘网关开发时可直接对接）

### 明确不做

- **人工创建告警 UI**（旧版没有；只保留一个受保护的 POST 端点用于测试和边缘注入）
- **巡更任务自动生成告警**（旧版是 PDT 基站告警，没有巡更概念；新版巡更超时走巡更任务自身状态，不走告警）
- 告警升级 / 短信 / 邮件 / 微信通知
- 告警升级规则引擎（多条件组合）
- 告警统计报表（按类型/时段/处理时长分析）
- 多人并发处理锁
- 游标分页（与旧版 page/limit 协议对齐，用传统分页）

---

## 2. 数据模型

### 2.1 `alarm_codes` 字典表（30 条 seed）

```python
# app/models/alarm.py
class AlarmCode(db.Model):
    __tablename__ = 'alarm_codes'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)   # "1" / "21" / "41"
    name = db.Column(db.String(100), nullable=False)               # "风扇告警"
    level = db.Column(db.String(10), default='medium')             # critical/high/medium/low
    icon = db.Column(db.String(100))                                # 旧版 /icon/5.png
    # 无 deleted_at：告警码是 seed 数据，由运维/驱动维护

    def to_dict(self):
        return {
            'id': self.id, 'code': self.code, 'name': self.name,
            'level': self.level, 'icon': self.icon,
        }
```

**Seed 来源：** `app/utils/alarm_codes.py`（从 `config/alarm_type.php` 移植，**保留原始不连续编码和重名**）：

```python
# app/utils/alarm_codes.py
ALARM_CODES = [
    {'code': '1',  'name': '风扇告警',           'level': 'medium'},
    {'code': '2',  'name': '掉电告警',           'level': 'critical'},
    {'code': '3',  'name': '功放电压上限告警',    'level': 'high'},
    {'code': '4',  'name': '功放电压下限告警',    'level': 'high'},
    {'code': '5',  'name': '驻波告警',           'level': 'high'},
    {'code': '6',  'name': '过温告警',           'level': 'high'},
    {'code': '7',  'name': '发射功率下线告警',    'level': 'medium'},
    {'code': '8',  'name': '联网告警',           'level': 'critical'},
    {'code': '10', 'name': '下行输入过功率告警',  'level': 'high'},
    {'code': '11', 'name': '上行输出过功率告警',  'level': 'high'},
    {'code': '12', 'name': '收无光告警',         'level': 'high'},
    {'code': '14', 'name': '收无光告警',         'level': 'high'},
    {'code': '16', 'name': '发无光告警',         'level': 'high'},
    {'code': '18', 'name': '发无光告警',         'level': 'high'},
    {'code': '20', 'name': '模组故障',           'level': 'critical'},
    {'code': '21', 'name': '离线告警',           'level': 'critical'},
    {'code': '22', 'name': '光口0断开',          'level': 'high'},
    {'code': '23', 'name': '光口1断开',          'level': 'high'},
    {'code': '24', 'name': '光口2断开',          'level': 'high'},
    {'code': '25', 'name': '光口3断开',          'level': 'high'},
    {'code': '29', 'name': '下行输出过功率告警',  'level': 'high'},
    {'code': '31', 'name': '上行ALC告警',        'level': 'medium'},
    {'code': '32', 'name': '下行ALC告警',        'level': 'medium'},
    {'code': '35', 'name': '欠功率告警',         'level': 'high'},
    {'code': '36', 'name': '欠压告警',           'level': 'high'},
    {'code': '37', 'name': '电压低告警',         'level': 'medium'},
    {'code': '38', 'name': '温度过高告警',       'level': 'high'},
    {'code': '39', 'name': '温度过低告警',       'level': 'medium'},
    {'code': '40', 'name': '电压过高告警',       'level': 'high'},
    {'code': '41', 'name': '电压过低告警',       'level': 'medium'},
]
```

**level 字段的来源：** 旧版 `alarm_type.php` **没有 level**，只有 icon。新版的 level 是**我们新增的现代化字段**，目前按业务经验打档（掉电/联网/模组/离线为 critical，其它过压/过温/过功率为 high）。**打档结果不是权威，开工前需要业务方确认一遍。**

### 2.2 `alarms` 表

```python
class Alarm(db.Model):
    __tablename__ = 'alarms'

    id = db.Column(db.Integer, primary_key=True)

    # —— 旧版兼容字段（来自 entity/Alarm.java）——
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))
    alarm_type = db.Column(db.String(20), nullable=False)        # 对应旧 alarm_type / alarm_code
    alarm_times = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(10), nullable=False, default='pending')
    # status: 'pending'（对应旧 "0" 未处理） / 'handled'（对应旧 "1" 已处理）
    # 映射函数：status_to_legacy = {'pending':'0','handled':'1'}

    # —— 现代化扩展 ——
    alarm_name = db.Column(db.String(100))          # 冗余字段，入库时从 alarm_codes 拷过来，便于告警码改名不影响历史
    system_id = db.Column(db.Integer, nullable=True, default=0, index=True)  # 多系统分组；0=默认系统；待 systems 字典表建立后再加 FK
    location_desc = db.Column(db.String(200))       # 位置快照
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'))
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'))
    position_lng = db.Column(db.Float)
    position_lat = db.Column(db.Float)

    # —— 人工处理审计（旧版没有，新增，不破坏兼容）——
    handled_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    handled_at = db.Column(db.DateTime)
    handle_note = db.Column(db.Text)

    # —— 时间戳 ——
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    # 无 deleted_at：告警走状态机，不软删除（与 conventions §1.3 一致）

    def to_dict(self, device_map=None, user_map=None):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'system_id': self.system_id,
            'alarm_type': self.alarm_type,
            'alarm_name': self.alarm_name,
            'alarm_times': self.alarm_times,
            'status': self.status,
            'location_desc': self.location_desc,
            'area_id': self.area_id,
            'floor_id': self.floor_id,
            'pos': [self.position_lng, self.position_lat] if self.position_lng else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'handled_at': self.handled_at.isoformat() if self.handled_at else None,
            'handled_by': self.handled_by,
            'handle_note': self.handle_note,
            'device_name': device_map[self.device_id].name if device_map and self.device_id in device_map else None,
            'device_type': device_map[self.device_id].device_type if device_map and self.device_id in device_map else None,
            'handled_by_name': (user_map[self.handled_by].realname or user_map[self.handled_by].account) if user_map and self.handled_by in user_map else None,
        }
```

**字段对照表：**

| 旧版 `alarm` 列 | 新版 `alarms` 列 | 备注 |
|---|---|---|
| `dev_id` | `device_id` | 改成 snake_case 全称 |
| `alarm_type` | `alarm_type` | **保留原名**，值对应 `alarm_codes.code` |
| `alarm_times` | `alarm_times` | **保留原名、原语义**（去重计数器） |
| `status` | `status` | **两态**，`"0"`/`"1"` → `'pending'`/`'handled'` |
| `create_time` | `created_at` | 按 conventions §1.1 |
| `update_time` | `updated_at` | 同上 |
| — | `alarm_name` | 新增：入库时 snapshot alarm_codes.name |
| — | `system_id` | 新增：多系统分组（对齐旧云端 `alarm_logs.system_id`），默认 0 |
| — | `area_id / floor_id / pos` | 新增：地理位置 |
| — | `handled_by / handled_at / handle_note` | 新增：人工处理审计 |

### 2.3 索引

```python
# _auto_migrate 里建
db.session.execute(text("""
  CREATE UNIQUE INDEX IF NOT EXISTS uq_alarms_active_per_device
  ON alarms (device_id, alarm_type) WHERE status = 'pending'
"""))
db.session.execute(text("CREATE INDEX IF NOT EXISTS idx_alarms_status_created ON alarms (status, created_at DESC)"))
db.session.execute(text("CREATE INDEX IF NOT EXISTS idx_alarms_device_created ON alarms (device_id, created_at DESC)"))
db.session.execute(text("CREATE INDEX IF NOT EXISTS idx_alarms_system_created ON alarms (system_id, created_at DESC)"))
```

**为什么：**
- **`uq_alarms_active_per_device` partial unique** 是去重逻辑的 DB 兜底，复刻旧版"每个 (dev_id, alarm_type) 在活动状态下只有一条"的隐式约束。
- `(status, created_at DESC)` — 实时告警页常见查询。
- `(device_id, created_at DESC)` — 设备详情页"该设备告警历史"。
- `(system_id, created_at DESC)` — 未来多系统分组查询时不必全表扫。

### 2.4 `alarm_rules` 表（新，补旧版前端-only 空洞）

```python
class AlarmRule(db.Model):
    __tablename__ = 'alarm_rules'

    id = db.Column(db.Integer, primary_key=True)
    device_type = db.Column(db.String(50), nullable=False)     # 信道机/近端机/远端机/合路器 ...
    alarm_code = db.Column(db.String(20), nullable=False)      # 对应 alarm_codes.code
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    threshold = db.Column(db.JSON)                              # 例如 {"high": 35, "low": 10}，各告警码自定义
    notify_roles = db.Column(db.JSON)                           # ["admin","operator"]

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (db.UniqueConstraint('device_type', 'alarm_code', name='uq_alarm_rules_type_code'),)
```

**用途：** 让 `AlarmRules.vue` 页面保存的勾选/阈值持久化。旧版前端把规则 POST 到一个空端点，没落库。新版做真。

---

## 3. API 设计

### 3.1 路由清单

```
# 读
GET    /api/alarms                       # 列表，支持 status/device_type/alarm_type/sn/since/until/page/page_size
GET    /api/alarms/<int:aid>             # 详情
GET    /api/alarms/stats                 # Dashboard 卡片

# 写（人工处理）
POST   /api/alarms/<int:aid>/handle      # 手动标记已处理（旧版没有，新增）

# 写（上报，对接边缘网关 / 测试注入）
POST   /api/alarms/batch                 # 批量上报：边缘网关一次推多条告警事件
POST   /api/alarms/clear                 # 批量解除：边缘网关推告警恢复事件

# 告警码 & 规则
GET    /api/alarm-codes                  # 读字典
GET    /api/alarm-rules                  # 读规则
PUT    /api/alarm-rules                  # 批量覆盖保存（匹配旧版 AlarmRules 页面整页提交的交互）
```

**注意：**
- 不提供 `DELETE /api/alarms/<id>`。告警不删除。
- 不提供 `POST /api/alarms`（单条人工创建 UI 不做；测试需要时走 `batch` 注入一条）。

### 3.2 列表端点（传统分页，与旧版协议对齐）

旧版用 `NOP` / `limit` 参数（见 `RealTimeAlarm.data()`），新版用 `page` / `page_size`，返回信封：

```python
@bp.route('/api/alarms', methods=['GET'])
@login_required
def list_alarms():
    q = Alarm.query

    # —— 旧版兼容筛选 ——
    real_time = request.args.get('real_time') in ('1', 'true')
    if real_time:
        q = q.filter(Alarm.status == 'pending')
    elif request.args.get('status'):
        q = q.filter(Alarm.status.in_(request.args['status'].split(',')))

    if request.args.get('alarm_type'):
        q = q.filter(Alarm.alarm_type == request.args['alarm_type'])
    if request.args.get('device_id'):
        q = q.filter(Alarm.device_id == int(request.args['device_id']))
    if request.args.get('system_id'):
        q = q.filter(Alarm.system_id == int(request.args['system_id']))

    # —— 通过设备 SN / 设备类型筛选 ——
    sn = request.args.get('sn')
    device_type = request.args.get('device_type')
    if sn or device_type:
        sub = Device.query
        if sn:
            sub = sub.filter(Device.sn == sn)
        if device_type:
            sub = sub.filter(Device.device_type == device_type)
        ids = [d.id for d in sub.all()]
        q = q.filter(Alarm.device_id.in_(ids)) if ids else q.filter(db.false())

    # —— 时间范围 ——
    if request.args.get('since'):
        q = q.filter(Alarm.created_at >= request.args['since'])
    if request.args.get('until'):
        q = q.filter(Alarm.created_at <= request.args['until'])

    # —— 分页（传统）——
    page = max(int(request.args.get('page', 1)), 1)
    page_size = min(int(request.args.get('page_size', 20)), 200)
    total = q.count()
    alarms = q.order_by(Alarm.created_at.desc()) \
               .offset((page - 1) * page_size).limit(page_size).all()

    # —— 批量 join 防 N+1 ——
    device_ids = {a.device_id for a in alarms if a.device_id}
    user_ids = {a.handled_by for a in alarms if a.handled_by}
    device_map = {d.id: d for d in Device.query.filter(Device.id.in_(device_ids)).all()} if device_ids else {}
    user_map = {u.id: u for u in User.query.filter(User.id.in_(user_ids)).all()} if user_ids else {}

    return jsonify({
        'items': [a.to_dict(device_map, user_map) for a in alarms],
        'total': total,
        'page': page,
        'page_size': page_size,
    })
```

**为什么用信封而不是裸数组？**
- 旧版分页交互保留「共 N 条 / 第 X 页」显示（旧 `RealTimeAlarm.vue` 里就这么用）。
- 与 conventions §2.4 的冲突记入 §6 回写清单：**告警列表是裸数组规则的一处 legacy 兼容例外**，不推广。

### 3.3 批量上报端点（对接边缘网关）

**核心：** 复刻旧 `DriveConnectServiceImpl` 的去重/递增/解除逻辑。

```python
@bp.route('/api/alarms/batch', methods=['POST'])
@role_required('admin', 'service')
def batch_report_alarms():
    """
    边缘网关批量上报。payload 格式兼容旧版 sendCall 的推送契约：
    {
      "events": [
        {
          "device_id": 123,                 // 云端已知的 device.id
          "system_id": 1,                   // 可选，默认 0；多系统场景由边缘网关传
          "alarm_type": "21",               // alarm_codes.code
          "alarm_value": 1,                 // 1=出现 / 0=恢复
          "occurred_at": "2026-04-11T10:00:00Z",
          "extra": { ... }                  // 可选
        },
        ...
      ]
    }
    """
    data = request.get_json() or {}
    events = data.get('events', [])
    if not events:
        return jsonify({'error': '缺少 events'}), 400

    code_map = {c.code: c for c in AlarmCode.query.all()}
    result = {'inserted': 0, 'updated': 0, 'cleared': 0, 'ignored': []}

    for ev in events:
        device_id = ev.get('device_id')
        alarm_type = str(ev.get('alarm_type', ''))
        alarm_value = int(ev.get('alarm_value', 1))
        if not device_id or not alarm_type or alarm_type not in code_map:
            result['ignored'].append(ev)
            continue

        # 查找当前活动告警（同设备 + 同类型 + pending）
        existing = Alarm.query.filter_by(
            device_id=device_id, alarm_type=alarm_type, status='pending'
        ).first()

        if alarm_value == 1 and existing is None:
            # 新告警
            code = code_map[alarm_type]
            alarm = Alarm(
                device_id=device_id,
                system_id=ev.get('system_id', 0),
                alarm_type=alarm_type,
                alarm_name=code.name,
                alarm_times=1,
                status='pending',
            )
            _snapshot_location(alarm, device_id)
            db.session.add(alarm)
            result['inserted'] += 1

        elif alarm_value == 1 and existing is not None:
            # 重复告警 → 递增计数
            existing.alarm_times += 1
            existing.updated_at = datetime.now(timezone.utc)
            result['updated'] += 1

        elif alarm_value == 0 and existing is not None:
            # 告警恢复（旧版自动 status="1"，无人工介入）
            existing.status = 'handled'
            existing.handle_note = '设备上报恢复'
            existing.updated_at = datetime.now(timezone.utc)
            result['cleared'] += 1

        else:
            # alarm_value=0 但无活动告警：旧版直接忽略
            result['ignored'].append(ev)

    db.session.commit()
    return jsonify(result)


def _snapshot_location(alarm, device_id):
    dev = Device.query.get(device_id)
    if not dev:
        return
    alarm.area_id = dev.area_id
    alarm.floor_id = dev.floor_id
    alarm.location_desc = dev.location_desc
    alarm.position_lng = dev.position_lng
    alarm.position_lat = dev.position_lat
```

**为什么：**
- **批量端点**匹配旧 `sendCall` 一次推一条的节奏（实际也可 batch=1 调用），并支持未来边缘网关做真批量以降低往返。
- **`alarm_value=1/0` 语义对齐旧版**：1 出现、0 恢复。前端 API 文档明确标注，不得混淆成"状态值"。
- **必须 `@role_required('admin', 'service')`**：边缘网关用 service 账号 token 调。普通 operator 不能注入告警。

### 3.4 人工处理端点

**旧版没有**这个概念（status 只由设备上报驱动），**新版新增**供云端值班员主动关闭孤立告警：

```python
@bp.route('/api/alarms/<int:aid>/handle', methods=['POST'])
@login_required
def handle_alarm(aid):
    alarm = Alarm.query.get_or_404(aid)
    if alarm.status == 'handled':
        return jsonify({'error': '告警已处理'}), 409
    data = request.get_json() or {}
    alarm.status = 'handled'
    alarm.handled_at = datetime.now(timezone.utc)
    alarm.handled_by = int(get_jwt_identity())
    alarm.handle_note = data.get('note', '')
    db.session.commit()
    return jsonify(alarm.to_dict())
```

### 3.5 Stats 端点

```python
@bp.route('/api/alarms/stats', methods=['GET'])
@login_required
def alarm_stats():
    status_counts = dict(
        db.session.query(Alarm.status, db.func.count(Alarm.id))
        .group_by(Alarm.status).all()
    )
    since_24h = datetime.now(timezone.utc) - timedelta(hours=24)
    last_24h = Alarm.query.filter(Alarm.created_at >= since_24h).count()
    return jsonify({
        'pending': status_counts.get('pending', 0),
        'handled': status_counts.get('handled', 0),
        'last_24h': last_24h,
    })
```

### 3.6 告警规则端点

```python
@bp.route('/api/alarm-rules', methods=['GET'])
@login_required
def list_alarm_rules():
    rules = AlarmRule.query.all()
    return jsonify([{
        'device_type': r.device_type, 'alarm_code': r.alarm_code,
        'enabled': r.enabled, 'threshold': r.threshold,
        'notify_roles': r.notify_roles,
    } for r in rules])

@bp.route('/api/alarm-rules', methods=['PUT'])
@role_required('admin')
def save_alarm_rules():
    """
    整页覆盖保存 + 级别更新：匹配 AlarmRules 页面的交互（前端一次 PUT 全量规则 + 改动的 level）。
    Payload:
      {
        "codes": [{"code": "1", "level": "medium"}, ...],   // 只传改动过的 alarm_codes.level
        "rules": [{"device_type","alarm_code","enabled","threshold","notify_roles"}, ...]  // 全量
      }
    """
    data = request.get_json() or {}

    # 1) 更新告警码级别（全局）
    code_updates = data.get('codes', [])
    if code_updates:
        code_map = {c.code: c for c in AlarmCode.query.all()}
        for cu in code_updates:
            c = code_map.get(cu.get('code'))
            if c and cu.get('level'):
                c.level = cu['level']

    # 2) 整页覆盖 alarm_rules
    rules_in = data.get('rules', [])
    AlarmRule.query.delete()
    for r in rules_in:
        db.session.add(AlarmRule(
            device_type=r['device_type'], alarm_code=r['alarm_code'],
            enabled=r.get('enabled', True),
            threshold=r.get('threshold'), notify_roles=r.get('notify_roles'),
        ))
    db.session.commit()
    return jsonify({'codes_updated': len(code_updates), 'rules_saved': len(rules_in)})
```

---

## 4. 前端实现

### 4.1 路由与入口

```js
// router/index.js
{ path: '/alarms/realtime', name: 'AlarmsRealtime', component: () => import('../views/AlarmsRealtime.vue') }
{ path: '/alarms/history',  name: 'AlarmsHistory',  component: () => import('../views/AlarmsHistory.vue') }
{ path: '/alarms/rules',    name: 'AlarmRules',     component: () => import('../views/AlarmRules.vue') }
```

侧边栏菜单「告警中心」一级项展开为 3 个子项，与旧版导航一致。图标 `AlertTriangle`（lucide）。

### 4.2 `AlarmsRealtime.vue`

- 顶部筛选条：设备类型 NfSelect / SN 输入 / 时间范围
- 数据表：级别徽章 / 告警名称 / 告警次数 / 设备 / 位置 / 创建时间
- 行操作：「标记已处理」→ NfConfirm 确认 → POST `/api/alarms/<id>/handle`
- 分页：传统 `page / page_size = 20`，底部分页条
- 查询参数固定带 `real_time=1`

**骨架严格按 conventions §3.2**。State 命名按 §3.3 推荐名（`items`/`loading`/`selected`），不用 legacy 变量名。

### 4.3 `AlarmsHistory.vue`

- 与 Realtime 页**共用 90% 模板**，抽到 `components/AlarmTable.vue` 复用
- 差异：不加 `real_time=1`；状态列显示 pending/handled；新增"处理时间"/"处理人"列
- 允许筛选 status（多选）

### 4.4 `AlarmRules.vue`

- 4 个 tab / 分组：信道机 / 近端机 / 远端机 / 合路器（从设备类型字典读）
- 每组渲染该设备类型下可用的告警码（从 `alarm_codes` 读 + 叠加 `alarm_rules`）
- 每行可编辑项：
  1. **level 级别下拉**（critical/high/medium/low）——直接写回 `alarm_codes.level`，是**全局的**，不跟 device_type 绑定
  2. **enabled 勾选** + **threshold JSON** + **notify_roles** ——写回 `alarm_rules`，按 (device_type, alarm_code) 绑定
- 底部「保存全部」→ 一次 PUT 带两段 payload（见下）
- **只 admin 可编辑**，operator 只能看

**保存 payload：**
```json
{
  "codes": [{"code": "1", "level": "medium"}, ...],  // 只传改动过的
  "rules": [{"device_type": "channel_machine", "alarm_code": "1", "enabled": true, "threshold": {...}, "notify_roles": [...]}, ...]
}
```

后端 `PUT /api/alarm-rules` 需拆成两段处理：先 update `alarm_codes.level`，再整页覆盖 `alarm_rules`。见 §3.6。

### 4.5 级别 & 状态视觉映射（写进 constants）

```js
// frontend/src/utils/constants.js
export const ALARM_LEVELS = [
  { value: 'critical', label: '严重', color: 'var(--danger)',  bg: 'var(--danger-bg)' },
  { value: 'high',     label: '高',   color: '#e07a2e',        bg: 'rgba(224,122,46,0.1)' },
  { value: 'medium',   label: '中',   color: 'var(--warning)', bg: 'var(--warning-bg)' },
  { value: 'low',      label: '低',   color: '#3b82b6',        bg: 'rgba(59,130,182,0.1)' },
]

export const ALARM_STATUSES = [
  { value: 'pending', label: '未处理', color: 'var(--danger)' },
  { value: 'handled', label: '已处理', color: 'var(--success)' },
]

export const DEVICE_TYPES_FOR_ALARM = [
  { value: 'channel_machine',  label: '信道机' },
  { value: 'proximal_machine', label: '近端机' },
  { value: 'remote_machine',   label: '远端机' },
  { value: 'antenna',          label: '天线' },
  { value: 'walkie_talkie',    label: '对讲机' },
  { value: 'splitter',         label: '分路器' },
  { value: 'duplexer',         label: '双工器' },
  { value: 'combiner',         label: '合路器' },
]
```

### 4.6 Dashboard 卡片

`views/Dashboard.vue` 加「告警概览」：

```vue
<div class="alarm-overview">
  <div class="num-big" :class="{ danger: stats.pending > 0 }">
    {{ stats.pending }}
  </div>
  <div class="label">未处理告警</div>
  <div class="recent-list">
    <div v-for="a in recent" :key="a.id" class="alarm-row" @click="$router.push(`/alarms/realtime?id=${a.id}`)">
      <span class="level-badge" :style="levelStyle(a.level)">{{ levelLabel(a.level) }}</span>
      <span class="title">{{ a.alarm_name }} × {{ a.alarm_times }}</span>
      <span class="time">{{ formatRelative(a.created_at) }}</span>
    </div>
  </div>
</div>
```

拉取：

```js
const [stats, recentEnv] = await Promise.all([
  api.get('/api/alarms/stats'),
  api.get('/api/alarms?real_time=1&page=1&page_size=10'),
])
stats.value = stats
recent.value = recentEnv.items
```

---

## 5. 实施步骤

### Phase 0 — 基础设施（先于本模块，对应 conventions §6.4 P0）

- [ ] `frontend/src/utils/formatDate.js` — `formatDate(iso, fmt)` / `formatRelative(iso)`
- [ ] `frontend/src/utils/constants.js` — `ALARM_LEVELS` / `ALARM_STATUSES` / `DEVICE_TYPES_FOR_ALARM`
- [ ] `frontend/src/composables/useDeleteFlow.js` — 虽然告警不删除，但 Rules 页保存流程也能复用这个确认-提交模式
- [ ] 验收：告警页能直接 import 使用

### Phase 1 — 后端数据模型 + seed

- [ ] `app/models/alarm.py` — `AlarmCode` / `Alarm` / `AlarmRule` 三个模型
- [ ] `app/models/__init__.py` — 导出
- [ ] `app/utils/alarm_codes.py` — 30 条 `ALARM_CODES` 字典
- [ ] `app/__init__.py::_auto_migrate()` — 建 3 张表 + 3 个索引 + seed `alarm_codes`
- [ ] `flask shell` 验证：`AlarmCode.query.count() == 30`

### Phase 2 — 后端 API（读）

- [ ] `app/routes/alarms.py` — Blueprint 注册
- [ ] `GET /api/alarms` 列表 + 筛选 + 分页
- [ ] `GET /api/alarms/<id>` 详情
- [ ] `GET /api/alarms/stats`
- [ ] `GET /api/alarm-codes`
- [ ] `GET /api/alarm-rules`
- [ ] 手动 curl 验证

### Phase 3 — 后端 API（写）

- [ ] `POST /api/alarms/batch` 复刻旧去重逻辑
- [ ] `POST /api/alarms/<id>/handle`
- [ ] `PUT /api/alarm-rules`
- [ ] 手动构造 batch 测试：
  - 首次 value=1 → 新插入，alarm_times=1
  - 再次 value=1 → alarm_times=2，不新建
  - value=0 → status=handled
  - 孤立 value=0 → 忽略
- [ ] partial unique 索引在并发下的验证（两次同时首次上报，DB 兜底而非应用层崩溃）

### Phase 4 — 前端 AlarmsRealtime 页

- [ ] `views/AlarmsRealtime.vue` 骨架 + 筛选 + 传统分页
- [ ] `components/AlarmTable.vue` 抽出（为 History 预备复用）
- [ ] 菜单入口
- [ ] 手处理流程：NfConfirm → POST handle → 刷新
- [ ] 使用 NfToast.error 做错误提示（conventions §4 新模块强制）

### Phase 5 — 前端 AlarmsHistory 页

- [ ] `views/AlarmsHistory.vue` 复用 AlarmTable
- [ ] 状态列 + 处理人/处理时间列
- [ ] 筛选 status 多选

### Phase 6 — 前端 AlarmRules 页

- [ ] `views/AlarmRules.vue` 4 组 tab
- [ ] 读 `alarm-codes` + 读 `alarm-rules` 合并渲染
- [ ] 每行 level 下拉（写回 alarm_codes.level）
- [ ] 每行 enabled / threshold / notify_roles 编辑（写回 alarm_rules）
- [ ] 「保存全部」一次性 PUT（payload 含 codes + rules 两段）
- [ ] admin 可编辑，operator 只读

### Phase 7 — Dashboard 卡片

- [ ] `views/Dashboard.vue` 加告警概览
- [ ] 点击跳转

### Phase 8 — 回写规范

- [ ] conventions §2.4 例外记一条：**告警列表走信封分页**（与裸数组主线相反，原因：旧版兼容 + 需要显示总数）
- [ ] conventions §6 legacy 清单追加：**alarm_codes.code 保留旧系统不连续编号和重名**
- [ ] conventions §4 NfToast 普及度从「1/12」刷新为「4/12」（加 3 个告警页）

---

## 6. 测试清单

### 后端（手工）

- [ ] 30 条 alarm_codes 已 seed
- [ ] `POST /api/alarms/batch` 首次上报：`inserted=1`, 数据库 `alarm_times=1, status=pending`
- [ ] 再次上报同 `(device_id, alarm_type)`：`updated=1`, `alarm_times=2`
- [ ] 上报 `alarm_value=0`：`cleared=1`, `status=handled`
- [ ] 再上报同 `(device_id, alarm_type)` `value=1`：**应新建**（前一条已 handled，不再活动）
- [ ] 带 `system_id=1` 上报 → 数据库 `system_id=1`
- [ ] `GET /api/alarms?system_id=1` 只返回该系统的告警
- [ ] 并发首次上报（同 device_id+alarm_type）→ DB `uq_alarms_active_per_device` 报错，一条成功一条失败
- [ ] `GET /api/alarms?real_time=1` 只返回 pending
- [ ] `GET /api/alarms?status=pending,handled` 多选
- [ ] 分页 `page=2&page_size=20` 正确
- [ ] `GET /api/alarms?device_type=channel_machine` 过滤
- [ ] `POST /api/alarms/<id>/handle` 写入 handled_by/at
- [ ] `POST /api/alarms/<id>/handle` 对已 handled 的告警返回 409
- [ ] 非 service/admin 调 `/batch` 返回 403
- [ ] 非 admin 调 `/alarm-rules` PUT 返回 403
- [ ] N+1 检查：列表 50 条的 SQL 查询数 ≤ 4（alarms + devices + users + count）

### 前端（手工）

- [ ] AlarmsRealtime 默认只显示 pending
- [ ] 筛选设备类型 / SN / 时间范围生效
- [ ] 分页切换不丢筛选
- [ ] 处理按钮 → NfConfirm 弹窗 → 确认后列表刷新
- [ ] AlarmsHistory 显示 handled 列和处理人
- [ ] AlarmRules 4 组 tab 正确渲染 30 条告警码的勾选状态
- [ ] AlarmRules 改 level 后保存，刷新页面级别徽章颜色同步变化
- [ ] AlarmRules 保存后刷新页面数据仍在
- [ ] Dashboard 卡片数字与 `/api/alarms/stats` 一致
- [ ] 暗色模式切换无崩
- [ ] 401 跳转登录

---

## 7. 风险与折中

| 风险 | 影响 | 缓解 |
|---|---|---|
| 批量上报端点在高频场景下 commit 慢 | 边缘网关超时 | MVP 接受；将来按 events 数量分片 commit，或用 COPY / bulk_insert_mappings |
| partial unique 索引与应用层 select-then-insert 有 TOCTOU | 同 device+type 并发首次上报可能一方失败 | 用 DB 兜底（失败方重试走 update 分支）；Phase 3 测试项覆盖 |
| level 字段是新增、打档主观 | 分档可能不符合业务期望 | admin 可通过 AlarmRules 页面实时改 `alarm_codes.level`，无需后端改代码；默认值按 §2.1 seed |
| AlarmRule 表「整页覆盖」写法不支持并发编辑 | 两个 admin 同时保存会互相覆盖 | 接受；加 updated_at 版本号可解，留给后续 |
| 告警码存在两组重名（收无光 12/14、发无光 16/18） | 前端筛选时用户困惑 | 前端列表直接显示 `[code] name`，例如 `[12] 收无光告警`、`[14] 收无光告警`，视觉区分 |
| 旧版没有"告警自动恢复后重新激活"逻辑——若告警恢复后立即又告警，新旧系统都会建新行 | 可能产生高频 alarm 记录 | 接受旧版行为；真成问题时引入 cooldown 窗口 |
| 与 conventions §2.4「裸数组」约定冲突 | 模块之间不一致 | 在 conventions §6 明确记一条例外，不扩散 |

---

## 8. 已定决策（2026-04-11）

| # | 决策 | 结论 |
|---|---|---|
| 1 | **level 字段打档** | 默认按本计划 §2.1 seed 的分档落地；**后端可随时 UPDATE `alarm_codes.level` 调整**；**AlarmRules 页面 admin 可视化编辑**（§4.4），前端改完 PUT 写回字典表。无需开工前业务方评审。 |
| 2 | **告警码重名** | **保留原始不连续编号和重名**（12/14 收无光、16/18 发无光）。前端统一显示为 `[code] name`（例：`[12] 收无光告警`）区分。 |
| 3 | **batch 端点权限** | `@role_required('admin', 'service')`：service 账号供边缘网关，admin 便于运维手动注入测试。operator 无权。 |
| 4 | **AlarmRule.threshold** | **先自由 JSON**，无固定 schema。实施 §4.4 AlarmRules 页面时按实际 UI 需要回写 `alarm.py` 注释。 |
| 5 | **边缘网关 token** | **JWT**（复用 `service` 角色）。待未来真正开工边缘网关时，若需独立 API Key 再拆。 |
| 6 | **`system_id` 字段** | **引入**：`alarms.system_id INTEGER DEFAULT 0`（无 FK），对齐旧云端 `alarm_logs.system_id`。批量上报端点接收 `events[].system_id`，列表端点支持 `?system_id=N` 过滤。待多系统有更多需求时再补 `systems` 字典表和 FK。 |

**后续仍需开工时决定（但不是 blocker）：**
- `alarm_rules.threshold` 的 schema（等 AlarmRules 页面 UI 设计出来再定）
- `systems` 字典表是否单独建（等真的有第二个系统接入时）

---

## 附录 A：字段对照总表

| 新版 `alarms` 列 | 旧版 Gateway `alarm` | 旧版云端 `alarm_logs` | 来源 |
|---|---|---|---|
| id | id | id | 保留 |
| device_id | dev_id | device_id | 重命名 |
| alarm_type | alarm_type | type | 保留（值对齐 code） |
| alarm_name | — | — | **新增** snapshot |
| alarm_times | alarm_times | — | 保留 |
| status | status (0/1) | status (0/1) | 映射 pending/handled |
| area_id / floor_id / pos | — | — | **新增** 地理 |
| handled_by / _at / note | — | — | **新增** 审计 |
| created_at | create_time | created_at | 重命名 |
| updated_at | update_time | updated_at | 重命名 |
| system_id | — | system_id | **引入**（对齐旧云端，默认 0，无 FK） |
| — | — | order | **不引入**（旧版似未使用） |
| — | — | tag | **不引入**（语义不明） |

## 附录 B：旧推送 payload → 新 `/api/alarms/batch` payload 对照

旧 `SystemsIsOnlineTask.sendCall` 推送字段：
```json
{"id", "dev_name", "type_code", "alarm_name", "alarm_type", "alarm_value", "create_time"}
```

新 `/api/alarms/batch` 接收字段：
```json
{
  "events": [
    {"device_id", "alarm_type", "alarm_value", "occurred_at", "extra"}
  ]
}
```

**迁移说明：**
- `dev_name` / `type_code` / `alarm_name` 在云端从 device + alarm_codes 查得，不再依赖边缘传
- `create_time` → `occurred_at`（服务端仍以 `created_at = now()` 为准，`occurred_at` 仅供 extra 记录）
- `alarm_value` 语义**一致保留**：1=出现、0=恢复

---

## 附录 C：与 conventions 的冲突点记录

实施过程中若发现与 `docs/plans/2026-04-11-project-conventions.md` 的约定冲突，记入本附录，实施结束时统一回写规范。

- **§2.4 分页**：本模块列表用信封分页而非裸数组（旧版 `NOP/limit` 显示总数必须保留）。回写为例外。
- **§3.3 变量命名**：`items` 取代任何 `allAlarms`/`alarmList`（与 legacy 12 view 无关，新模块直接用推荐名）。
- **§4 NfToast**：本模块 3 页全量使用 NfToast.error/success，不用 formError。普及度从 1/12 → 4/12。
