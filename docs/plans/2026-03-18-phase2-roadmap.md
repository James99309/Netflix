# NetFlex Phase 2 开发路线图（基于旧系统业务逻辑）

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 基于旧版 NetFlex (Laravel/Vue2) 的真实业务逻辑，在新版 (Flask/Vue3) 上实现核心业务闭环。

**Architecture:** 延续现有 Flask + Vue 3 单体架构。旧版某些企业级特性（多项目、多通道通知、设备数据同步管线）做合理精简，但业务流程和状态机严格参照旧版。

**Tech Stack:** Python Flask, SQLAlchemy, PostgreSQL, Vue 3 (Composition API), Vite, AMap

---

## 旧系统关键发现 & 新版适配策略

| 旧版特性 | 旧版实现 | 新版策略 |
|----------|---------|---------|
| 工单分两类（维修/维保） | ServiceOrder type=0/1 | **保留双类型**，维修关联告警，维保关联设备巡检项 |
| 6 态状态机 + 验收流 | 待处理→执行中→待验收→验收通过/驳回→取消 | **完整保留**，这是核心业务流 |
| 工单审计轨迹 | ServiceOrderHistory 每次状态变更记录 | **完整保留** |
| 告警从设备数据同步触发 | SyncJob → AlarmMessageJob 管线 | **简化为 API 触发**（无设备网关），保留手动创建 |
| 告警关联工单 | ServiceOrderAlarmMap | **保留**，告警可发起维修工单 |
| 36 种告警类型 | config/alarm_type.php | **保留核心类型**，按设备类型分类 |
| 巡更异常上报 | PatrolExceptionReport + 拍照 | **新增**，当前新版缺失 |
| 巡更任务日志 | PatrolTaskLog (开始/结束/异常/打卡) | **增强现有 checkin 模型** |
| 录音管理 | 设备同步 + 元数据 + 回放 | **简化为上传/管理/播放** |
| 4 通道通知 | Push/SMS/Email/站内 | **先做站内通知**，预留扩展接口 |
| 多项目/多租户 | ProjectModel 隔离 | **不实现**，新版单项目 |

---

## 里程碑总览

| # | 里程碑 | 复杂度 | 核心价值 |
|---|--------|:------:|---------|
| **M1** | 告警系统 | 中 | 设备告警 → 工单的源头，必须先于工单 |
| **M2** | 服务工单系统 | 高 | 核心业务，含验收流、告警关联、审计轨迹 |
| **M3** | 巡更增强（异常上报） | 低 | 补齐巡更闭环的最后一环 |
| **M4** | 站内通知系统 | 中 | 告警/工单/巡更事件的统一通知 |
| **M5** | Dashboard 数据化 | 低 | 工作台展示真实运营数据 |
| **M6** | 导出功能 | 低 | 运营报表需求 |
| **M7** | 录音管理 | 低 | 通话录音存档和回放 |

**执行顺序**: M1 → M2 → M3 → M4 → M5 → M6 → M7

**理由**: 告警是工单的数据源（维修工单从告警发起），必须先建。工单依赖告警。通知系统依赖告警+工单事件。

---

## M1: 告警系统

> 旧版: `Modules/Alarm/` + `config/alarm_type.php` + `AlarmMessageJob`

### 业务逻辑（参照旧版）

**告警类型体系** — 旧版 36 种，新版按设备大类精简：

| 类别 | 告警类型 | 说明 |
|------|---------|------|
| 电源 | 掉电告警、欠压告警、过压告警 | 设备供电异常 |
| 温度 | 过温告警、温度过高/过低 | 环境或设备温度 |
| 射频 | 驻波告警、发射功率异常、ALC告警 | 信号质量 |
| 光口 | 收/发无光告警、光口断开 | 光纤连接 |
| 连接 | 离线告警、联网告警 | 设备在线状态 |
| 模组 | 模组故障 | 硬件故障 |
| 其他 | 风扇告警 | 散热异常 |

**状态**: `active`(活跃) → `resolved`(已解除)

**与工单的关系**: 活跃告警可被选入维修工单的 `alarm_items`，工单完成时自动解除关联告警。

### Task 1: AlarmType + AlarmLog 模型

**Files:**
- Create: `app/models/alarm.py`

```python
# 告警类型定义（配置表，预置数据）
class AlarmType(db.Model):
    __tablename__ = 'alarm_types'
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)   # e.g. 'power_loss'
    name = db.Column(db.String(100), nullable=False)               # e.g. '掉电告警'
    category = db.Column(db.String(50), nullable=False)            # power/temperature/rf/optical/connection/module
    severity = db.Column(db.String(20), default='warning')         # info/warning/critical
    device_types = db.Column(db.JSON, nullable=True)               # 适用设备类型列表, null=全部

# 告警日志（每次告警一条记录）
class AlarmLog(db.Model):
    __tablename__ = 'alarm_logs'
    id = db.Column(db.Integer, primary_key=True)
    alarm_type_id = db.Column(db.Integer, db.ForeignKey('alarm_types.id', ondelete='SET NULL'))
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))
    severity = db.Column(db.String(20))                            # 冗余存储，查询用
    message = db.Column(db.String(500))                            # 告警描述
    status = db.Column(db.String(20), default='active')            # active / resolved
    triggered_at = db.Column(db.DateTime, default=...)
    resolved_at = db.Column(db.DateTime, nullable=True)
    resolved_by = db.Column(db.String(100), nullable=True)         # 解除人
    remarks = db.Column(db.Text, nullable=True)                    # 解除备注（旧版有）
    created_at = db.Column(db.DateTime, ...)
```

### Task 2: Alarm CRUD + 统计 API

**Files:**
- Create: `app/routes/alarms.py`

**端点:**
| Method | Path | 说明 |
|--------|------|------|
| GET | `/api/alarm-types` | 告警类型列表（前端下拉用） |
| GET | `/api/alarm-logs` | 告警列表（筛选: status, severity, device_id, alarm_type_id, date_from/to） |
| POST | `/api/alarm-logs` | 创建告警（手动或 API 触发） |
| PUT | `/api/alarm-logs/<id>/resolve` | 解除告警（设 resolved_at + remarks） |
| GET | `/api/alarm-logs/stats` | 统计（活跃数/今日新增/本周趋势） |
| GET | `/api/alarm-logs/unresolved` | 未解除告警列表（工单创建时选择用，参照旧版 `getAlarmLogs`） |

**关键逻辑 — 未关联告警查询**（旧版 `OrderService.getAlarmLogs`）:
```python
# 返回 status='active' 且尚未被任何工单关联的告警
# 排除已在 work_order_alarm_items 中的 alarm_log_id
```

### Task 3: AlarmLogs.vue 页面

**参照旧版**: 两个 Tab — "实时告警"(active) / "历史告警"(resolved)

**UI:**
- Tab 切换 active/resolved
- 筛选栏: 告警类型、严重程度、设备、时间范围
- 表格: 告警名称、设备名、严重程度、触发时间、状态、操作
- 操作: "解除"按钮 → 弹窗输入备注 → PUT resolve

### Task 4: 种子数据 + auto-migrate

预置告警类型数据（参照旧版 `config/alarm_type.php` 精简版）。

---

## M2: 服务工单系统

> 旧版: `Modules/Service/Service/Order/OrderService.php` — 最复杂的模块

### 业务逻辑（严格参照旧版）

**工单类型:**
- **type=0 维修工单**: 从告警发起，关联 alarm_items，技术人员逐项修复
- **type=1 维保工单**: 从计划发起，关联 maintenance_items（设备清洁/巡检/指标检测/通话质量检测）

**6 态状态机**（旧版原样保留）:
```
待处理(pending/0) ──→ 执行中(in_progress/1) ──→ 待验收(inspecting/2)
                                                      │
                                                 ┌────┴────┐
                                                 │         │
                                            验收通过     验收驳回
                                           (done/4)   (rejected/3)
                                              ✓           │
                                                     返回执行中(1)
                                                     重新提交(2)
         └──────────────────→ 已取消(cancelled/5) ✓
```

**验收流程**（旧版核心，新版必须保留）:
1. 技术人员完成所有子项 → 提交验收 (status=2)
2. 管理员审核 → 通过(4) 或 驳回(3，需填写驳回原因 `audit_remarks`)
3. 驳回后技术人员重新处理 → 再次提交验收

**工单编号**: `GD` + `YYYYMMDD` + 3 位流水号（旧版: `GD20240315001`）

### Task 1: WorkOrder + 子项模型

**Files:**
- Create: `app/models/workorder.py`

```python
class WorkOrder(db.Model):
    __tablename__ = 'work_orders'
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(20), unique=True, nullable=False)  # GD20260318001
    type = db.Column(db.Integer, nullable=False)                       # 0=维修, 1=维保
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.Integer, default=0)                          # 0-5 六态
    audit_remarks = db.Column(db.Text, nullable=True)                  # 验收驳回原因
    # 关联
    personnel_ids = db.Column(db.JSON, nullable=True)                  # 执行人员 ID 列表
    started_at = db.Column(db.DateTime)
    finished_at = db.Column(db.DateTime)
    created_by = db.Column(db.String(100))                             # 创建人
    created_at = db.Column(db.DateTime, ...)
    updated_at = db.Column(db.DateTime, ...)
    deleted_at = db.Column(db.DateTime, nullable=True)                 # 软删除

# 维修工单 → 告警关联项（旧版 service_order_alarm_map）
class WorkOrderAlarmItem(db.Model):
    __tablename__ = 'work_order_alarm_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('work_orders.id', ondelete='CASCADE'))
    alarm_log_id = db.Column(db.Integer, db.ForeignKey('alarm_logs.id', ondelete='SET NULL'))
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))
    alarm_info = db.Column(db.String(200))                             # 告警名称冗余
    status = db.Column(db.Integer, default=0)                          # 0=待处理, 1=已解决, 2=处理中
    remark = db.Column(db.Text, nullable=True)                         # 维修备注

# 维保工单 → 维保子项（旧版 service_order_item）
class WorkOrderMaintenanceItem(db.Model):
    __tablename__ = 'work_order_maintenance_items'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('work_orders.id', ondelete='CASCADE'))
    maintenance_type = db.Column(db.Integer)                           # 1=设备清洁, 2=设备巡检, 3=指标检测, 4=通话质量
    title = db.Column(db.String(200))
    status = db.Column(db.Integer, default=0)                          # 0=待完成, 1=已完成
    remark = db.Column(db.Text, nullable=True)

# 工单操作历史（旧版 service_order_history）
class WorkOrderHistory(db.Model):
    __tablename__ = 'work_order_history'
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('work_orders.id', ondelete='CASCADE'))
    title = db.Column(db.String(500))                                  # "张三 创建了维修工单"
    created_by = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, ...)
```

### Task 2: WorkOrder API（含状态机逻辑）

**Files:**
- Create: `app/routes/workorders.py`

**端点:**
| Method | Path | 说明 |
|--------|------|------|
| GET | `/api/work-orders` | 列表（筛选: type, status, personnel_id, q, date_from/to） |
| GET | `/api/work-orders/<id>` | 详情（含 alarm_items/maintenance_items/history） |
| POST | `/api/work-orders` | 创建工单（含子项创建 + 首条 history） |
| PUT | `/api/work-orders/<id>/status` | **状态流转**（核心逻辑，见下） |
| PUT | `/api/work-orders/<id>/complete-alarm/<item_id>` | 完成维修子项 |
| PUT | `/api/work-orders/<id>/complete-maintenance/<item_id>` | 完成维保子项 |
| DELETE | `/api/work-orders/<id>` | 软删除（仅 status=4,5 可删） |
| GET | `/api/work-orders/stats` | 统计（待处理/执行中/已完成/已取消数量） |

**状态流转逻辑**（参照旧版 `OrderController::updateStatus` + `Applets::updateOrderStatus`）:

```python
def update_status(order_id):
    new_status = request.json['status']

    if new_status == 1:  # 开始执行
        # 验证: 当前必须是 0(待处理) 或 3(驳回)
        # 维修工单: 所有 alarm_items status=0 → 2(处理中)
        # 记录 history: "{user} 开始执行工单"

    elif new_status == 2:  # 提交验收
        # 验证: 当前必须是 1(执行中) 或 3(驳回后重新提交)
        # 验证: 所有子项必须已完成 (status=1)，否则 400
        # 记录 history: "{user} 提交工单验收"

    elif new_status == 3:  # 验收驳回（管理员）
        # 需要 audit_remarks
        # 所有 alarm_items status 重置为 0
        # 记录 history: "{admin} 验收驳回: {audit_remarks}"

    elif new_status == 4:  # 验收通过（管理员）
        # 维修工单: 关联的 AlarmLog 全部 resolved
        # 记录 history: "{admin} 验收通过"
        # 设置 finished_at

    elif new_status == 5:  # 取消
        # 维修工单: alarm_items status 重置为 0
        # 记录 history: "{user} 取消了工单"
```

### Task 3: WorkOrders.vue 页面

**参照**: `demo-workorder.html` (UI) + 旧版 `RepairOrder/index.vue` (逻辑)

**UI 组成:**
- 统计卡片: 待处理 / 执行中 / 已完成 / 已取消
- Tab 筛选: 全部 / 待处理(0) / 处理中(1,2,3) / 已完成(4) / 已取消(5)
- 筛选栏: 类型(维修/维保)、人员、日期范围、关键词
- 表格: 编号、名称、类型、执行人、时间、状态、操作
- 操作按钮:
  - 管理员: "通过"(→4) / "驳回"(→3, 弹窗输入原因) / "取消"(→5)
  - 通用: "查看详情"
- 新建工单 Modal:
  - 类型选择 → 维修: 选择未关联告警; 维保: 选择维保类型
  - 指派人员（多选）
  - 填写名称、描述

### Task 4: WorkOrderDetail.vue 详情页

- 工单信息卡片
- 子项列表（维修: 告警项 + 完成按钮; 维保: 维保项 + 完成按钮）
- 操作历史时间线（旧版 `OrderHistory`）
- 状态操作按钮

---

## M3: 巡更增强 — 异常上报

> 旧版: `PatrolExceptionReportModel` + `PatrolTaskLogModel`
> 新版缺失: 巡更打卡时无法上报异常

### 业务逻辑

旧版巡更异常上报流程:
1. 巡更人员执行任务时发现问题
2. 拍照 + 选择异常类型(1-8) + 填写描述 + 选择区域
3. 提交后生成 `PatrolExceptionReport` + 关联 `PatrolTaskLog`(type=3)
4. 管理后台可查看所有异常上报

### Task 1: PatrolException 模型

**Files:**
- Modify: `app/models/patrol.py`

```python
class PatrolException(db.Model):
    __tablename__ = 'patrol_exceptions'
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('patrol_tasks.id', ondelete='CASCADE'))
    checkpoint_id = db.Column(db.Integer, db.ForeignKey('patrol_checkpoints.id', ondelete='SET NULL'))
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='SET NULL'))
    type = db.Column(db.String(50), nullable=False)         # 异常类型
    description = db.Column(db.Text)
    images = db.Column(db.JSON, nullable=True)              # 图片路径列表
    status = db.Column(db.String(20), default='reported')   # reported / resolved
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, ...)
```

### Task 2: 异常上报 API + 图片上传

**端点:**
| Method | Path | 说明 |
|--------|------|------|
| GET | `/api/patrol/exceptions` | 异常列表（筛选: task_id, status, type） |
| POST | `/api/patrol/exceptions` | 上报异常（含图片上传） |
| PUT | `/api/patrol/exceptions/<id>/resolve` | 标记已处理 |

### Task 3: 巡更任务详情增加异常显示

- PatrolTasks.vue 任务详情中展示关联的异常上报
- 异常列表带图片预览

---

## M4: 站内通知系统

> 旧版: `Modules/Message/` — 4通道(Push/SMS/Email/站内)
> 新版: 仅实现站内通知，预留扩展

### 业务逻辑

旧版通知触发场景:
- 新告警产生 → 通知相关人员
- 工单创建 → 通知被指派人员
- 工单提交验收 → 通知管理员
- 工单验收驳回 → 通知技术人员
- 巡更异常上报 → 通知管理员

### Task 1: Notification 模型

**Files:**
- Create: `app/models/notification.py`

```python
class Notification(db.Model):
    __tablename__ = 'notifications'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'))
    type = db.Column(db.String(50))               # alarm / work_order / patrol
    title = db.Column(db.String(200))
    message = db.Column(db.Text)
    ref_type = db.Column(db.String(50))            # 关联类型
    ref_id = db.Column(db.Integer)                 # 关联 ID
    read_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, ...)
```

### Task 2: 通知 API + 自动创建

**端点:**
- `GET /api/notifications` — 当前用户通知
- `PUT /api/notifications/<id>/read` — 标记已读
- `PUT /api/notifications/read-all` — 全部已读
- `GET /api/notifications/unread-count` — 未读数

**自动触发**（在各模块的业务逻辑中调用）:
```python
# 工具函数，各 route 中调用
def create_notification(user_id, type, title, message, ref_type=None, ref_id=None):
    n = Notification(user_id=user_id, type=type, title=title, ...)
    db.session.add(n)
```

### Task 3: TopNav 通知铃铛

- MainLayout.vue 顶栏添加 Bell 图标 + 未读 badge
- 点击展开下拉通知列表
- 轮询 `/api/notifications/unread-count`（每 30s）

---

## M5: Dashboard 数据化

### Task 1: 聚合 API

**端点:** `GET /api/dashboard/stats`

```json
{
  "devices": { "total": 0, "online": 0, "alert": 0, "offline": 0 },
  "personnel": { "total": 0, "online": 0 },
  "patrol": { "today_tasks": 0, "completed": 0, "overdue": 0, "completion_rate": 0.0 },
  "work_orders": {
    "pending": 0, "in_progress": 0, "completed_today": 0,
    "week_total": 0, "week_completed": 0
  },
  "alarms": { "active": 0, "today_new": 0, "today_resolved": 0 }
}
```

### Task 2: Dashboard.vue 改造

替换硬编码数据为 API 数据，保留现有 UI 布局。

---

## M6: 导出功能

### Task 1: 后端 Excel 导出

- `pip install openpyxl`
- 工具函数 `app/utils/export.py`
- 端点:
  - `GET /api/work-orders/export?format=xlsx`
  - `GET /api/patrol/tasks/export?date=...&format=xlsx`
  - `GET /api/alarm-logs/export?format=xlsx`

### Task 2: 前端导出按钮

各列表页表头添加"导出"按钮。

---

## M7: 录音管理

> 旧版: 设备同步管线 → SyncRecordingLog → Recording
> 新版: 简化为手动上传 + 管理 + 回放

### Task 1: Recording 模型 + API

```python
class Recording(db.Model):
    __tablename__ = 'recordings'
    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='SET NULL'))
    call_type = db.Column(db.String(20))          # broadcast / private / group（旧版3类型）
    file_path = db.Column(db.String(500))
    duration = db.Column(db.Integer)               # 秒
    file_size = db.Column(db.Integer)
    recorded_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, ...)
```

### Task 2: Recordings.vue

列表 + 筛选(设备/人员/通话类型/时间) + 上传 + 内嵌 `<audio>` 播放器

---

## 路由 & 菜单规划

```
侧栏菜单:
├── 工作台          /dashboard
├── 设备管理        /devices
├── 设备绑定        /device-bindings
├── 人员管理        /personnel
├── 设备/人员地图    /map
├── 区域管理        /map-management
├── 巡更点位/路线    /patrol-routes
├── 巡更计划        /patrol-plans
├── 巡更任务        /patrol-tasks
├── 服务工单 ✨      /work-orders        ← M2
├── 告警管理 ✨      /alarm-logs         ← M1
├── 录音管理 ✨      /recordings         ← M7
├── 产品类型库      /product-types
└── 账户管理(Admin) /users
```

---

## 预估工作量

| 里程碑 | 后端 | 前端 | 合计 |
|--------|------|------|------|
| M1 告警 | ~200 行 | ~600 行 | ~800 行 |
| M2 工单 | ~400 行 | ~1200 行 | ~1600 行 |
| M3 巡更异常 | ~100 行 | ~300 行 | ~400 行 |
| M4 通知 | ~150 行 | ~200 行 | ~350 行 |
| M5 Dashboard | ~80 行 | ~100 行 | ~180 行 |
| M6 导出 | ~150 行 | ~50 行 | ~200 行 |
| M7 录音 | ~100 行 | ~400 行 | ~500 行 |
| **合计** | **~1180 行** | **~2850 行** | **~4030 行** |

完成后项目总代码量: ~17,000 行，功能覆盖率从 ~50% 提升至 ~85%。
