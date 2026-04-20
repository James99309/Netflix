# 巡检模块：按老系统功能逻辑补齐

**日期**：2026-04-11
**作者**：对齐审计产出
**状态**：规划中（待用户审核后开工）
**相关文档**：
- 对比审计结果：本次会话
- 老系统代码路径：`/Users/nijie/Documents/NetFlex.old/NetFlex30/xunjian-server/Modules/Service/`
- 迁移知识文档（将产出）：`docs/migration/netflex30-patrol.md`

---

## 1. 背景

新系统 Netflex 的 patrol 模块（`app/models/patrol.py` + `app/routes/patrol.py` + `frontend/src/views/Patrol*.vue`）已实现核心 CRUD（checkpoint/route/plan/task/checkin），但相对老系统 NetFlex30（`xunjian-server`）缺 6 项关键功能。用户已确认这 6 项**必须按老系统逻辑补齐**，且：

- **异常上报**需要管理后台管理页面（不只是数据采集）
- **巡检员 App 接口**用 `DeviceBinding` 鉴权（不继承老系统的微信 token 方案——老的微信 App 会重写）

## 2. 范围

### 本计划覆盖（6 项，全做）

| # | 功能 | 优先级 | 老系统参考 |
|---|---|---|---|
| F1 | 异常上报 patrol_exceptions 表 + 管理/App 端 API + 管理页 | P0 | `PatrolExceptionReportController.php` |
| F2 | 多人成员分配（member_ids JSON） | P0 | `PatrolPlanModel.php: member_list` |
| F3 | 计划生命周期（pending/running/completed/cancelled + start/cancel/finish 接口） | P0 | `PatrolPlanController.php:126-213` |
| F4 | 任务日志事件类型（start/checkin/exception/end） | P0 | `patrol_task_log.type` 枚举 |
| F5 | Applet 巡检员端接口 + DeviceBinding 鉴权 | P0 | `Applets/V1/Patrol/*Controller.php` |
| F6 | `execution_time` + `completion_pct` 持久化字段 | P1 | `patrol_task.execution_time/schedule` |

### 本计划**不做**（跳过老系统包袱）

- ❌ 微信模板消息硬编码（老的微信 App 要重写，不继承老 template ID）
- ❌ 信标（beacon）打卡校验（新系统已有 GPS + 室内坐标，更现代）
- ❌ `is_notify` 去重标志（用队列幂等性，不污染业务表）
- ❌ `ProjectPatrolPlanQuery` cron 批量生成（现在 lazy-generate 够用，未来上量再加 APScheduler）
- ❌ `JH000123` / `RW000456` 序号生成（除非真要贴 QR 码巡检）
- ❌ 老系统硬删除（新系统继续全面软删）

### 新系统自带的改进（必须保留，不被老逻辑覆盖）

> 改动时做规则检查：以下 8 项不能被简化或移除

1. `patrol_checkpoints` 独立表（点位复用）
2. `patrol_route_points.seq_order` 显式排序
3. `patrol_route_points.waypoints` JSON 路径点
4. `patrol_routes.mode = seq/random` 顺序校验
5. 室内定位（`floor_id + indoor_pos_x/y`）
6. `DeviceBinding` 设备绑定表
7. 所有表软删除（`deleted_at`）
8. `/api/patrol/stats` 聚合统计接口

---

## 3. 数据模型变更

### 3.1 新表 `patrol_exceptions`

```python
class PatrolException(db.Model):
    __tablename__ = 'patrol_exceptions'

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('patrol_tasks.id', ondelete='SET NULL'))
    checkpoint_id = db.Column(db.Integer, db.ForeignKey('patrol_checkpoints.id', ondelete='SET NULL'))
    reporter_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='SET NULL'))  # 上报人
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'))

    # 分类（对齐老 patrol_exception_report.type，但用字符串更清晰）
    type = db.Column(db.String(30), nullable=False)  # damage / obstruction / device_fault / intrusion / other
    severity = db.Column(db.String(20), default='normal')  # low / normal / high / critical（新增，老系统没有分级）
    title = db.Column(db.String(200))
    location_desc = db.Column(db.String(255))  # 文字位置描述
    position_lng = db.Column(db.Float)         # 上报时 GPS
    position_lat = db.Column(db.Float)
    photos = db.Column(db.JSON)                # [url, url, ...] 照片 URL 数组
    remark = db.Column(db.Text)                # 详细描述

    # 状态机（对齐老 status，但语义更明确）
    status = db.Column(db.String(20), default='pending', nullable=False)
    # pending: 刚上报，未处理
    # processing: 管理员已接收，处理中
    # resolved: 已处理完成
    # rejected: 无效/驳回

    handled_by_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))  # 处理人（admin user）
    handled_at = db.Column(db.DateTime)
    handle_remark = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)
```

**LEGACY 注释**：类 docstring 写明"对齐老 `patrol_exception_report` 表，具体映射见 `docs/migration/netflex30-patrol.md`"。`type`、`status` 两个字段挂 `# LEGACY:` 注释指向 `LEGACY_PATROL_EXCEPTION_TYPE_MAP` 和 `LEGACY_PATROL_EXCEPTION_STATUS_MAP`。

### 3.2 改 `patrol_plans`

| 字段 | 旧定义 | 新定义 | 理由 |
|---|---|---|---|
| `personnel_id` | `INTEGER FK NOT NULL` | **删除** | 改用 member_ids |
| `member_ids` | ❌ 无 | `JSON NOT NULL DEFAULT '[]'` | 对齐老 `member_list`，支持多人班组 |
| `status` | `String(20) DEFAULT 'active'`（枚举 active/done） | `String(20) DEFAULT 'pending' NOT NULL`（枚举 pending/running/completed/cancelled） | 对齐老生命周期 |
| `started_at` | ❌ 无 | `DateTime NULL` | 记录 start 动作时间 |
| `finished_at` | ❌ 无 | `DateTime NULL` | 记录 finish/cancel 动作时间 |

**状态机**（严格按老系统 `PatrolPlanController.php` 逻辑）：

```
           start          finish
  pending ──────> running ────────> completed
                    │
                    │ cancel
                    ↓
                 cancelled
```

- **pending**：刚创建，未启动。可编辑所有字段。**不生成任务**。
- **running**：已启动。编辑锁定（`name/route_id/member_ids/schedule/week_days/time_*/dates` 均禁改）。**`ensure_daily_tasks` 只扫 running 状态的 plan**。
- **completed**：已正常结束。不可编辑。
- **cancelled**：已取消。不可编辑。不生成任务。

**数据迁移**（auto-migrate）：
- 旧 `status='active'` → 新 `status='running'`（假设旧 active 是"在跑的"）
- 旧 `status='done'` → 新 `status='completed'`

### 3.3 改 `patrol_tasks`

| 字段 | 旧定义 | 新定义 | 理由 |
|---|---|---|---|
| `personnel_id` | `INTEGER FK NOT NULL` | **删除** | 改用 member_ids |
| `member_ids` | ❌ 无 | `JSON NOT NULL DEFAULT '[]'` | 从 plan 拷过来 |
| `status` | `pending/in_progress/done/overdue` | `pending/in_progress/done/overdue/cancelled` | 新增 cancelled 用于计划取消时级联 |
| `execution_time` | ❌ 无 | `INTEGER DEFAULT 0`（秒） | F6：执行总时长 |
| `completion_pct` | ❌ 无 | `INTEGER DEFAULT 0`（0-100） | F6：完成百分比，签到时更新 |
| `started_at` | ❌ 无 | `DateTime NULL` | 记录第一次 start 事件时间 |
| `finished_at` | ❌ 无 | `DateTime NULL` | 记录 end 事件时间 |

**`to_dict` 同步**：member_ids 里的 id 列表前端需要回显 name，to_dict 里做一次 Personnel.query.filter(id.in_()) 拿 name 列表返回 `members: [{id, name, department}]`。

### 3.4 改 `patrol_checkins`（事件日志化）

**选 Option A：扩展现表，不新建表**。加 `event_type` + `exception_id`，老的 checkin 数据默认 `event_type='checkin'`，向后兼容。

| 字段 | 旧定义 | 新定义 | 理由 |
|---|---|---|---|
| `event_type` | ❌ 无 | `String(20) DEFAULT 'checkin' NOT NULL` | F4：对齐老 `patrol_task_log.type` |
| `exception_id` | ❌ 无 | `INTEGER FK → patrol_exceptions.id NULL` | exception 事件关联到具体异常 |

**event_type 枚举**（对齐老系统 type 1-4）：

| event_type | 老系统 type | 含义 | 触发 |
|---|---|---|---|
| `start` | 1 | 任务开始 | 巡检员在 App 点"开始任务"时 |
| `checkin` | 2 | 点位签到 | 到达点位打卡 |
| `exception` | 3 | 异常上报 | 提交 exception，exception_id 指向该记录 |
| `end` | 4 | 任务结束 | 巡检员在 App 点"完成任务"或最后一个点签到后自动 |

**`checkpoint_id` 语义**：对 `checkin` 事件必填；对 `start`/`end`/`exception` 事件可空。

### 3.5 auto-migrate 步骤（`app/__init__.py`）

按顺序（有依赖关系）：

```python
# 1. 新建 patrol_exceptions 表
if not insp.has_table('patrol_exceptions'):
    PatrolException.__table__.create(db.engine)

# 2. patrol_plans: 加 member_ids / started_at / finished_at，迁移 status，删 personnel_id
if insp.has_table('patrol_plans'):
    cols = [c['name'] for c in insp.get_columns('patrol_plans')]
    if 'member_ids' not in cols:
        db.session.execute(text("ALTER TABLE patrol_plans ADD COLUMN member_ids JSON DEFAULT '[]'"))
        # 回填：老 personnel_id 转成 [personnel_id]
        db.session.execute(text(
            "UPDATE patrol_plans SET member_ids = json_build_array(personnel_id) "
            "WHERE personnel_id IS NOT NULL AND (member_ids IS NULL OR member_ids = '[]')"
        ))
    if 'started_at' not in cols:
        db.session.execute(text('ALTER TABLE patrol_plans ADD COLUMN started_at TIMESTAMP'))
    if 'finished_at' not in cols:
        db.session.execute(text('ALTER TABLE patrol_plans ADD COLUMN finished_at TIMESTAMP'))
    # 迁移 status 枚举
    db.session.execute(text("UPDATE patrol_plans SET status = 'running' WHERE status = 'active'"))
    db.session.execute(text("UPDATE patrol_plans SET status = 'completed' WHERE status = 'done'"))
    # 注意：personnel_id 列**暂不删除**，等代码完全切换后再删（两步走，避免中间态跑不起来）
    db.session.commit()

# 3. patrol_tasks: 加 member_ids / execution_time / completion_pct / started_at / finished_at
if insp.has_table('patrol_tasks'):
    cols = [c['name'] for c in insp.get_columns('patrol_tasks')]
    for col_name, col_sql in [
        ('member_ids', "JSON DEFAULT '[]'"),
        ('execution_time', 'INTEGER DEFAULT 0'),
        ('completion_pct', 'INTEGER DEFAULT 0'),
        ('started_at', 'TIMESTAMP'),
        ('finished_at', 'TIMESTAMP'),
    ]:
        if col_name not in cols:
            db.session.execute(text(f'ALTER TABLE patrol_tasks ADD COLUMN {col_name} {col_sql}'))
    # 回填 member_ids = [personnel_id]
    db.session.execute(text(
        "UPDATE patrol_tasks SET member_ids = json_build_array(personnel_id) "
        "WHERE personnel_id IS NOT NULL AND (member_ids IS NULL OR member_ids = '[]')"
    ))
    db.session.commit()

# 4. patrol_checkins: 加 event_type / exception_id
if insp.has_table('patrol_checkins'):
    cols = [c['name'] for c in insp.get_columns('patrol_checkins')]
    if 'event_type' not in cols:
        db.session.execute(text("ALTER TABLE patrol_checkins ADD COLUMN event_type VARCHAR(20) DEFAULT 'checkin' NOT NULL"))
    if 'exception_id' not in cols:
        db.session.execute(text('ALTER TABLE patrol_checkins ADD COLUMN exception_id INTEGER REFERENCES patrol_exceptions(id) ON DELETE SET NULL'))
    db.session.commit()
```

**两步走策略**：`patrol_plans.personnel_id` 和 `patrol_tasks.personnel_id` 列**本轮不删**，只停止往里写。下一个 PR 确认新代码全线切换后再删。这样中间态数据库能回滚。

---

## 4. API 变更

### 4.1 管理员端（`app/routes/patrol.py`）

#### 新增：计划生命周期接口（F3）

```
POST /api/patrol/plans/<pid>/start     → 状态 pending → running，写 started_at=now()
POST /api/patrol/plans/<pid>/cancel    → 状态 pending/running → cancelled，写 finished_at=now()
                                          + 级联：把该 plan 下 task_date >= today 且 status ∈ (pending, in_progress) 的任务都 status='cancelled'
POST /api/patrol/plans/<pid>/finish    → 状态 running → completed，写 finished_at=now()
```

**编辑锁定**：`PUT /api/patrol/plans/<pid>` 当 plan.status != 'pending' 时返回 `409 Conflict`，message `'Plan cannot be edited after it has started'`。

#### 改：plan create/update 接字段

- 接收 `member_ids: [int]`（必填，至少 1 人），老字段 `personnel_id` **继续兼容**（如果传进来，自动转成 `member_ids=[personnel_id]`）
- to_dict 返回 `member_ids` 和 `members: [{id, name, department}]`，为了向后兼容**也继续返回 `personnel_id`**（= member_ids[0] if member_ids else None）和 `personnel_name`

#### 改：task generation（`app/utils/patrol.py`）

- `ensure_daily_tasks` 过滤条件：`PatrolPlan.status == 'running'`（不是 'active'）
- 任务拷贝 `member_ids = plan.member_ids`，不再拷 `personnel_id`

#### 新增：异常管理接口（F1）

```
GET    /api/patrol/exceptions                列表（过滤：status, type, task_id, area_id, date_from, date_to, q 关键字）
GET    /api/patrol/exceptions/<eid>          详情
PUT    /api/patrol/exceptions/<eid>/handle   body: {status, handle_remark}  用于 pending→processing→resolved/rejected
DELETE /api/patrol/exceptions/<eid>          软删
```

**不提供管理员端 create 接口**——异常只能由巡检员 App 创建。

#### 新增：任务生命周期（F4 相关）

```
POST /api/patrol/tasks/<tid>/cancel   管理员强制取消某个任务
```

### 4.2 巡检员端（Applet 蓝图 `app/routes/patrol_applet.py`，F5）

**认证**：新建装饰器 `@applet_required`，和 `@login_required` 并列：

```python
def applet_required(f):
    """Applet auth via device binding.

    Flow: Request header carries device token (from device login). Resolve
    personnel from active DeviceBinding. Sets g.current_personnel.
    """
    @wraps(f)
    def wrapper(*args, **kwargs):
        # 方案 A：复用 JWT，但 claim 里带 personnel_id 而不是 user_id
        # 方案 B：设备登录换取专用 applet token
        # **选方案 A**：更轻量，现有 JWT 基础设施能复用
        ...
    return wrapper
```

**设备登录接口**（放在 `app/routes/auth.py` 或 `patrol_applet.py`）：

```
POST /api/applets/auth/device-login
body: {device_sn: "...", device_code: "..."}
→ 查 Device 表匹配 sn/device_code → 查 DeviceBinding 找当前绑定的 personnel
  → 签发 JWT（claims: {personnel_id, device_id, role='applet'}）
```

**巡检员业务接口**：

```
GET  /api/applets/patrol/tasks                   我的任务列表（按 g.current_personnel.id 过滤 task.member_ids 包含我）
GET  /api/applets/patrol/tasks/<tid>             任务详情（含 checkpoints、checkin 进度、execution_time）
POST /api/applets/patrol/tasks/<tid>/start       task.status 'pending' → 'in_progress'，写 started_at，生成 event_type='start' 事件
POST /api/applets/patrol/tasks/<tid>/checkin    body: {checkpoint_id, pos}  写 event_type='checkin' 事件，更新 completion_pct，所有点位签满时自动 finish
POST /api/applets/patrol/tasks/<tid>/finish      task.status → 'done'，写 finished_at 和 execution_time = finished_at - started_at，生成 event_type='end' 事件

POST /api/applets/patrol/exceptions              创建异常（body: {task_id, checkpoint_id, type, severity, title, location_desc, pos, photos, remark}）
                                                 + 同时写一条 event_type='exception' 的 patrol_checkins 记录关联到 task_id 和新建的 exception_id
GET  /api/applets/patrol/exceptions              我上报过的异常列表
```

**安全**：所有 `/api/applets/patrol/*` 路由都用 `@applet_required`，确保只能操作 `member_ids` 包含自己的任务。

### 4.3 `completion_pct` / `execution_time` 更新逻辑（F6）

集中在 `POST /api/applets/patrol/tasks/<tid>/checkin` 里：

```python
# 签到完成后
checkpoint_ids_in_route = {rp.checkpoint_id for rp in route_points}
checked_ids = {c.checkpoint_id for c in task.checkins if c.event_type == 'checkin'}
task.completion_pct = int(100 * len(checked_ids & checkpoint_ids_in_route) / len(checkpoint_ids_in_route))

# 全签满自动 finish
if task.completion_pct >= 100 and task.status == 'in_progress':
    task.status = 'done'
    task.finished_at = datetime.now(timezone.utc)
    if task.started_at:
        task.execution_time = int((task.finished_at - task.started_at).total_seconds())
    db.session.add(PatrolCheckin(task_id=task.id, event_type='end', ...))
```

---

## 5. 前端变更

### 5.1 新页 `frontend/src/views/PatrolExceptions.vue`（F1）

列表页 + 详情/处理弹窗。字段：

- 列：上报时间 / 上报人 / 任务 / 点位 / 类型 / 严重度 / 状态 / 缩略图 / 操作（处理、详情、删除）
- 筛选：状态 / 类型 / 严重度 / 日期范围 / 任务 / 关键字
- 处理弹窗：状态流转（pending → processing → resolved/rejected）+ 处理备注 + 图片 Lightbox 看大图
- 删除用 NfConfirm
- 路由加入：`/patrol/exceptions`，侧边栏在"巡检"分组下新增"异常上报"菜单项

### 5.2 改 `frontend/src/views/PatrolPlans.vue`（F2 + F3）

- 表单里"负责人"字段从单选改为**多选人员**（下拉支持多选 + chip 显示），v-model 绑 `member_ids: [int]`
- 列表列：原"负责人"列改成"班组"列，显示 `members[0].name + (+N)` 的紧凑样式
- 新增列"状态"：pending/running/completed/cancelled 四色 badge
- 操作列按状态渲染不同按钮：
  - `pending` → 显示"启动"按钮（调 `/start`）、"编辑"、"删除"
  - `running` → 显示"取消"、"完成"、"查看"（编辑置灰）
  - `completed` / `cancelled` → 只显示"查看"、"删除"
- 启动/取消/完成前都要 NfConfirm 二次确认（尤其取消，要提示"将级联取消未来未开始的任务"）

### 5.3 改 `frontend/src/views/PatrolTasks.vue`（F4 + F6）

- 新增列"完成率"：显示 `{completion_pct}%` 进度条
- 新增列"执行时长"：显示 `execution_time` 秒数转 "HH:MM:SS"
- 任务详情弹窗加**事件时间线**（按 `event_type` 不同图标显示 start/checkin/exception/end 四种事件）

### 5.4 `PatrolRoutes.vue` / `PatrolCheckpoints.vue`

**不改**。这两个模块的功能在新系统已经比老系统强（显式 seq_order + waypoints + 独立 checkpoint 表），不需要回退。

---

## 6. 迁移知识持久化（对标 devices 的做法）

### 6.1 新增 `docs/migration/netflex30-patrol.md`

完整列映射表，涵盖 7 张老表 → 新表的字段对齐：

| 老表 | 新表 |
|---|---|
| `patrol_path` | `patrol_routes` |
| `patrol_path_points` | `patrol_checkpoints` + `patrol_route_points`（归一化拆分） |
| `patrol_plan` | `patrol_plans` |
| `patrol_task` | `patrol_tasks` |
| `patrol_task_log` | `patrol_checkins`（加 event_type 后语义对齐） |
| `patrol_exception_report` | `patrol_exceptions` |
| `patrol_messages` | **跳过** — 新系统不继承微信模板，重做 |

每张表一个小节，列出：老列 → 新列、类型变化、语义说明、需要 CASE 翻译的字段（如 `patrol_plan.cycle_type` tinyint → `schedule` varchar）。

### 6.2 扩 `app/migration/legacy_maps.py`

新增：

```python
# ── patrol_task_log.type → patrol_checkins.event_type ──
LEGACY_PATROL_EVENT_TYPE_MAP = {
    1: 'start',
    2: 'checkin',
    3: 'exception',
    4: 'end',
}

# ── patrol_plan.cycle_type → patrol_plans.schedule ──
LEGACY_PATROL_PLAN_CYCLE_MAP = {
    1: 'daily',
    2: 'weekly',
}

# ── patrol_plan.status → patrol_plans.status ──
LEGACY_PATROL_PLAN_STATUS_MAP = {
    0: 'pending',
    1: 'running',
    2: 'completed',
    3: 'cancelled',
}

# ── patrol_task.status → patrol_tasks.status ──
LEGACY_PATROL_TASK_STATUS_MAP = {
    0: 'pending',
    1: 'in_progress',
    2: 'done',
    3: 'cancelled',
    4: 'overdue',  # 老系统叫"未完成"，新系统统一叫 overdue
}

# ── patrol_exception_report.type → patrol_exceptions.type ──
# 老系统 type 是 tinyint，含义从 PHP 常量里扒，会话审计时未覆盖。
# 按 old table structure 只有 type(int), 具体数字对应什么类别需要读 PHP controller 常量。
# TODO: 会话中审计老代码确认每个数字含义，再填这张表
LEGACY_PATROL_EXCEPTION_TYPE_MAP = {
    # 1: '...',
    # 2: '...',
}

# ── patrol_exception_report.status → patrol_exceptions.status ──
LEGACY_PATROL_EXCEPTION_STATUS_MAP = {
    0: 'pending',
    1: 'processing',
    2: 'resolved',
    3: 'rejected',
}
```

**TODO**：`LEGACY_PATROL_EXCEPTION_TYPE_MAP` 的具体数字含义还没完整抓到，实施阶段要读 `PatrolExceptionReportController.php` 里的常量定义或 PHP enum 补齐。

---

## 7. 实施顺序（避免中间态破坏）

**严格按顺序做，每步完工后验证一次，绿灯才进下一步**。

### Step 1 — 知识先行（无代码风险）
1. 写 `docs/migration/netflex30-patrol.md`
2. 扩 `app/migration/legacy_maps.py` 加 5 张翻译表
3. 补充 `LEGACY_PATROL_EXCEPTION_TYPE_MAP`——需要先读老 PHP 代码

### Step 2 — 数据模型底盘
1. 新建 `PatrolException` model
2. 改 `PatrolPlan`：加 `member_ids` / `started_at` / `finished_at`，扩 `status` 枚举
3. 改 `PatrolTask`：加 `member_ids` / `execution_time` / `completion_pct` / `started_at` / `finished_at`
4. 改 `PatrolCheckin`：加 `event_type` / `exception_id`
5. 所有 `to_dict` 同步更新
6. 写 auto-migrate 所有 ALTER 步骤
7. **验证 1**：Flask 重启成功，`inspect` 看到新列，旧数据 member_ids 已回填

### Step 3 — 后台 API 新增/改造
1. plan CRUD 路由接 `member_ids` 兼容 `personnel_id`
2. plan 生命周期 3 个接口：`/start` `/cancel` `/finish`
3. plan PUT 的 pending 状态校验
4. `ensure_daily_tasks` 改过滤条件 + member_ids 拷贝
5. exception 管理员端 4 个接口（list/get/handle/delete）
6. task `/cancel` 接口
7. `completion_pct` / `execution_time` 更新逻辑（集中在 checkin 路径）
8. **验证 2**：curl 跑通所有 POST/PUT/DELETE，验证状态流转 + 级联行为

### Step 4 — 前端改造
1. PatrolPlans.vue：多人选择器 + 状态 badge + 生命周期按钮
2. PatrolTasks.vue：完成率列 + 执行时长列 + 事件时间线
3. PatrolExceptions.vue 新页 + 路由 + 侧边栏入口
4. **验证 3**：Playwright 端到端跑通 plan 创建→启动→任务出现→签到→完成的完整链路

### Step 5 — Applet 蓝图
1. 新增 `app/routes/patrol_applet.py` + `@applet_required` 装饰器
2. `/api/applets/auth/device-login` 设备登录
3. 巡检员端 5 个业务接口
4. 异常上报同步写 `patrol_checkins` event_type=exception 记录
5. `register_blueprints` 注册新蓝图
6. **验证 4**：curl 模拟巡检员完整流程：login → 列表 → start → checkin x N → exception → finish，确认所有事件落库

### Step 6 — 收尾
1. 跑全量回归：现有 admin 接口、stats 接口、Playwright 老用例都不能挂
2. 删除 `patrol_plans.personnel_id` 和 `patrol_tasks.personnel_id`（两步走的第二步）——**单独一个 PR**
3. 更新 CLAUDE.md 或相关文档，标注 patrol 模块已对齐老系统

---

## 8. 验证计划

每步有验证点，最后做端到端冒烟。

### 端到端冒烟剧本

**前置**：admin 登录，有 2 个测试人员 A、B，两个点位 CP1、CP2 组成一条路线 R1。

1. **多人班组**：建 plan，member_ids=[A.id, B.id]，调用 PUT 改时间成功（pending 可编辑）
2. **生命周期**：调 `/start`，plan 变 running；再调 PUT 改 name 返回 409
3. **任务生成**：`GET /api/patrol/tasks?date=today` 触发 lazy-generate，看到 member_ids 包含 A 和 B
4. **巡检员 App**：A 登录设备（`device-login`），调 `/applets/patrol/tasks` 看到任务；调 `/start` 状态变 in_progress，started_at 写入
5. **签到**：A 签 CP1 → completion_pct = 50；B 签 CP2 → completion_pct = 100 + task 自动 done + execution_time 写入
6. **异常上报**：A 在 CP1 提交 exception，admin `GET /api/patrol/exceptions` 能看到，调 `/handle` 改 status=resolved
7. **事件时间线**：admin `GET /api/patrol/tasks/<id>` 返回 5 条事件（start + 2×checkin + 1×exception + end），按时间排序
8. **级联取消**：建新 plan，start 后调 `/cancel`，看到相关未执行任务 status 都变 cancelled
9. **统计回归**：`/api/patrol/stats` 数值正确（completed/pending/overdue 计数和新 status 枚举匹配）

全部通过才认定本阶段完结。

---

## 9. 风险与兜底

| 风险 | 影响 | 兜底 |
|---|---|---|
| `member_ids` JSON 数组查询 "任务里有我" 在 PostgreSQL 里需要 `member_ids @> '[A.id]'` 语法，ORM 可能别扭 | 巡检员拉任务列表性能差 | SQLAlchemy JSONB ops 或 fallback 到 Python 层 `[i for i in ... if A.id in i.member_ids]`；上量前无所谓 |
| 删 `personnel_id` 列时如果还有代码引用会崩 | Step 6 风险 | 两步走：Step 3 代码完全切换后再发单独 PR 删列 |
| Applet JWT 复用 user JWT 的 `sub` claim 可能冲突 | auth 层 bug | 在 JWT claim 里加 `type='applet'` vs `type='admin'` 区分，`@login_required` 拒 applet 类型，`@applet_required` 拒 admin 类型 |
| 老代码对 `patrol_exceptions.type` 的数字含义审计不全 | LEGACY_PATROL_EXCEPTION_TYPE_MAP 有 TODO | 实施 Step 1 时优先读 PHP controller 补齐 |
| 前端 multi-select 人员组件还没写过 | PatrolPlans.vue 阻塞 | 如果现有 NfSelect 不支持 multi，先做个最简的 `<div class="chip">` + 点击移除的方案，不做酷炫交互 |

---

## 10. 不在本计划范围的后续工作

- **通知系统**（微信/推送）：独立做，新开 `docs/plans/patrol-notifications.md`
- **APScheduler cron 生成**：量上来再做
- **beacon/BLE 打卡校验**：硬件部署确认后再做
- **异常分类 taxonomy 丰富**：当前用字符串枚举，后续如果需要可以建 `patrol_exception_types` 字典表
- **班组概念抽象**：当前 member_ids 是个 JSON 数组，未来真要做"班组"实体再拆 `patrol_teams` 表

---

## 11. 批准后的第一个动作

按 Step 1 开始：**写迁移文档 + 扩 legacy_maps.py + 读老 PHP 补 exception type 枚举**。代码改动从 Step 2 开始。
