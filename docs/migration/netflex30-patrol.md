# NetFlex30 → Netflex: Patrol 模块迁移映射

**单一真相来源**。未来任何人（或任何 Claude 会话）写老系统到新系统的 patrol 迁移脚本，**第一件事就是读这份文档**。不要靠直觉对 schema。

---

## 背景

- **老系统**：NetFlex30（Laravel 7 + MySQL + `nwidart/laravel-modules`）
- **老表 DDL 快照**：`NetFlex.old/NetFlex30/xunjian-server/heyuan_cloud.sql`
- **老控制器**：`NetFlex.old/NetFlex30/xunjian-server/Modules/Service/Http/Controllers/Api/{Admin,Applets}/V1/Patrol/`
- **老业务配置**：`NetFlex.old/NetFlex30/xunjian-server/config/business.php`（异常类型枚举）
- **新系统**：Netflex（Flask + SQLAlchemy + PostgreSQL）
- **新模型**：`app/models/patrol.py`
- **Python 翻译表**：`app/migration/legacy_maps.py`（`LEGACY_PATROL_*` 系列常量）

---

## 表对应总览

| 老表（MySQL） | 新表（PostgreSQL） | 语义 | 备注 |
|---|---|---|---|
| `patrol_path` | `patrol_routes` | 巡更路线 | 改名（path → route） |
| `patrol_path_points` | `patrol_route_points` | 路线点位 | 改名；新系统额外有 `waypoints JSON`（折线路径） |
| `patrol_plan` | `patrol_plans` | 巡更计划 | `member_list` JSON 语义改名为 `member_ids` JSON；**老系统 plan → 多人**，新系统旧版是 `personnel_id INT`，正在扩成 `member_ids JSON` |
| `patrol_task` | `patrol_tasks` | 巡更任务（计划的一次执行实例） | 同样从 `personnel_id INT` 扩成 `member_ids JSON`；增加 `execution_time` 和 `completion_pct` 列 |
| `patrol_task_log` | `patrol_checkins` | 任务打卡/事件日志 | 老表一张，新表用 `event_type` 字段区分 start/checkpoint/exception/finish |
| `patrol_exception_report` | `patrol_exceptions` | 异常上报 | **新系统完全没有**，需新建 |
| `patrol_messages` | （不迁） | 巡更消息推送（微信） | 新系统用云端告警 / MQTT 推送替代 |

---

## 详细列映射

### `patrol_path` → `patrol_routes`

| 老列 | 老类型 | 新列 | 新类型 | 迁移动作 |
|---|---|---|---|---|
| `id` | BIGINT | `id` | INTEGER | 直通 |
| `work_unit_id` | INT UNSIGNED | `work_unit_id` | INTEGER FK→work_units.id | 直通 |
| `project_id` | BIGINT UNSIGNED | `project_id` | INTEGER FK→projects.id | 直通 |
| `name` | VARCHAR(128) | `name` | VARCHAR(100) | 直通（注意截断） |
| `nums` | INT | *（不迁）* | | 新系统用 `SELECT COUNT(*) FROM patrol_route_points WHERE route_id=?` 计算 |
| `created_by` / `updated_by` | VARCHAR(128) | *（不迁）* | | 新系统无这两列；可放到 `audit_log` 或丢弃 |
| `created_at` / `updated_at` | DATETIME | 同名 | TIMESTAMP | 直通 |

### `patrol_path_points` → `patrol_route_points`

| 老列 | 老类型 | 新列 | 新类型 | 迁移动作 |
|---|---|---|---|---|
| `id` | BIGINT | `id` | INTEGER | 直通 |
| `path_id` | BIGINT | `route_id` | INTEGER FK→patrol_routes.id | **改名** path → route |
| `name` | VARCHAR(128) | *（没有 name 列）* | | 新系统点位本身来自 `patrol_checkpoints`，通过 `checkpoint_id` 外键；老系统的 name 要先迁成 `patrol_checkpoints` 记录 |
| `address` | VARCHAR(128) | `patrol_checkpoints.location_desc` | | 迁到 checkpoint |
| `beacons_id` | BIGINT | *（不迁）* | | iBeacon 在新系统里是普通设备（device_type='ibeacon'），通过 `patrol_checkpoints.device_id` 关联 |
| `sort` | VARCHAR(45) | `sequence` | INTEGER | CAST 成整数 |
| `created_at` / `updated_at` | | 同名 | | 直通 |
| *（无）* | | `waypoints` | JSON | **新增字段**，老系统没有折线路径，迁移时留 NULL |

**迁移注意**：老系统的 `patrol_path_points` 一张表承载了"路线-点位"的多对一关系 + 点位本身的元数据（name/address/beacons_id）。新系统拆成了两张表：
- `patrol_checkpoints`（点位字典，可被多条路线复用）
- `patrol_route_points`（路线与点位的关联，带顺序 + 折线）

迁移时先扫 `patrol_path_points` 去重 `(name, address, beacons_id)` 生成 `patrol_checkpoints`，再生成 `patrol_route_points` 记录。

### `patrol_plan` → `patrol_plans`

| 老列 | 老类型 | 新列 | 新类型 | 迁移动作 |
|---|---|---|---|---|
| `id` | BIGINT | `id` | INTEGER | 直通 |
| `name` | VARCHAR(255) | `name` | VARCHAR(100) | 直通 |
| `start_date` / `end_date` | DATE | 同名 | DATE | 直通 |
| `hours_start` / `hours_end` | TIME | 同名 | TIME | 直通 |
| `path_id` | BIGINT | `route_id` | INTEGER FK→patrol_routes.id | **改名** path → route |
| `serial_number` | VARCHAR(32) | `serial_number` | VARCHAR(32) | 直通 |
| `member_list` | JSON `[service_user_id, ...]` | `member_ids` | JSON `[personnel_id, ...]` | **改名 + 值翻译**：老系统 service_user 即现在的 personnel，需要建立 `service_users` → `personnel` 的 ID 映射表后再翻译 |
| `cycle_type` | TINYINT (1=每天, 2=每周) | `cycle_type` | VARCHAR (daily/weekly) | **翻译** — 见 `LEGACY_PATROL_PLAN_CYCLE_MAP` |
| `cycle` | JSON | `cycle` | JSON | 直通（格式：周几数组） |
| `status` | TINYINT (0=未开始 1=进行中 2=已完成 3=已取消) | `status` | VARCHAR (pending/running/completed/cancelled) | **翻译** — 见 `LEGACY_PATROL_PLAN_STATUS_MAP` |
| `work_unit_id` / `project_id` | | 同名 | INTEGER FK | 直通 |
| `created_by` / `updated_by` | VARCHAR | *（不迁）* | | 丢弃 |
| `created_at` / `updated_at` | DATETIME | 同名 | TIMESTAMP | 直通 |

### `patrol_task` → `patrol_tasks`

| 老列 | 老类型 | 新列 | 新类型 | 迁移动作 |
|---|---|---|---|---|
| `id` | BIGINT | `id` | INTEGER | 直通 |
| `serial_number` | VARCHAR(32) | 同名 | | 直通 |
| `work_unit_id` / `project_id` | | 同名 | | 直通 |
| `name` | VARCHAR(255) | `name` | VARCHAR(100) | 直通 |
| `start_date` / `end_date` | DATETIME | 同名 | TIMESTAMP | 直通 |
| `plan_id` | BIGINT | `plan_id` | INTEGER FK→patrol_plans.id | 直通 |
| `path_id` | BIGINT | `route_id` | INTEGER FK→patrol_routes.id | **改名** |
| `member_list` | JSON | `member_ids` | JSON | 同 plan |
| `is_notify` | TINYINT(0/1) | `is_notified` | BOOLEAN | 直通 |
| `status` | TINYINT (0-4) | `status` | VARCHAR | **翻译** — 见 `LEGACY_PATROL_TASK_STATUS_MAP`（含 `4=未完成 → overdue`） |
| `schedule` | DECIMAL(5,2) | `completion_pct` | DECIMAL(5,2) | **改名**（0-100 百分比） |
| `execution_time` | INT（秒） | `execution_time` | INTEGER | 直通 |
| `created_by` / `updated_by` | | *（不迁）* | | 丢弃 |
| `created_at` / `updated_at` | | 同名 | | 直通 |

### `patrol_task_log` → `patrol_checkins`

| 老列 | 老类型 | 新列 | 新类型 | 迁移动作 |
|---|---|---|---|---|
| `id` | BIGINT | `id` | INTEGER | 直通 |
| `task_id` | BIGINT | `task_id` | INTEGER FK→patrol_tasks.id | 直通 |
| `path_points_id` | BIGINT | `route_point_id` | INTEGER FK→patrol_route_points.id | **改名** |
| `exception_id` | BIGINT | `exception_id` | INTEGER FK→patrol_exceptions.id | 直通（先迁 exceptions） |
| `is_checkin` | TINYINT | `is_success` | BOOLEAN | 重命名 |
| `type` | TINYINT (1=开始 2=打卡 3=异常 4=结束) | `event_type` | VARCHAR | **翻译** — 见 `LEGACY_PATROL_EVENT_TYPE_MAP` |
| `member_list` | JSON | *（不迁）* | | 冗余字段，task 上已有；丢弃 |
| `created_at` / `updated_at` | | 同名 | | 直通 |

### `patrol_exception_report` → `patrol_exceptions`（新建表）

| 老列 | 老类型 | 新列 | 新类型 | 迁移动作 |
|---|---|---|---|---|
| `id` | BIGINT | `id` | INTEGER | 直通 |
| `service_user_id` | BIGINT | `reporter_id` | INTEGER FK→personnel.id | **改名 + 值翻译**（同 plan.member_ids） |
| `work_unit_id` / `project_id` | | 同名 | | 直通 |
| `type` | VARCHAR(64)（存储的是 tinyint 字符串） | `exception_type` | VARCHAR | **翻译** — 见 `LEGACY_PATROL_EXCEPTION_TYPE_MAP`；`INT(CAST old.type AS INT)` 查表 |
| `location` | VARCHAR(128) | `location_desc` | VARCHAR(200) | 直通 |
| `pic` | JSON（文件名数组） | `photos` | JSON | 直通（文件本身单独迁 uploads/） |
| `remark` | TEXT | `remark` | TEXT | 直通 |
| `status` | TINYINT (0/1) | `status` | VARCHAR (pending/resolved) | **翻译** — 见 `LEGACY_PATROL_EXCEPTION_STATUS_MAP` |
| `task_id` | BIGINT | `task_id` | INTEGER FK→patrol_tasks.id | 直通 |
| `area_id` | BIGINT | `area_id` | INTEGER FK→areas.id | 直通 |
| `created_by` / `updated_by` | | *（不迁）* | | 丢弃 |
| `created_at` / `updated_at` | | 同名 | | 直通 |

---

## 枚举翻译表（唯一来源）

所有翻译 **写在** `app/migration/legacy_maps.py`，不要在迁移 SQL 里硬编码：

| Python 常量 | 老列 | 新列 |
|---|---|---|
| `LEGACY_PATROL_EVENT_TYPE_MAP` | `patrol_task_log.type` | `patrol_checkins.event_type` |
| `LEGACY_PATROL_PLAN_CYCLE_MAP` | `patrol_plan.cycle_type` | `patrol_plans.cycle_type` |
| `LEGACY_PATROL_PLAN_STATUS_MAP` | `patrol_plan.status` | `patrol_plans.status` |
| `LEGACY_PATROL_TASK_STATUS_MAP` | `patrol_task.status` | `patrol_tasks.status` |
| `LEGACY_PATROL_EXCEPTION_STATUS_MAP` | `patrol_exception_report.status` | `patrol_exceptions.status` |
| `LEGACY_PATROL_EXCEPTION_TYPE_MAP` | `patrol_exception_report.type` | `patrol_exceptions.exception_type` |

**异常类型枚举**（来源 `config/business.php`）：

| 老值（tinyint，stringified） | 中文 | 新值 |
|---|---|---|
| `1` | 设备异常 | `device_fault` |
| `2` | 门禁异常 | `access_control` |
| `3` | 安全隐患 | `safety_hazard` |
| `4` | 可疑人员 | `suspicious_person` |
| `5` | 可疑物品 | `suspicious_item` |
| `6` | 可疑气味 | `suspicious_smell` |
| `7` | 可疑声音 | `suspicious_sound` |
| `8` | 可疑车辆 | `suspicious_vehicle` |
| `9` | 其它 | `other` |

---

## 迁移顺序（依赖关系）

1. **人员**：`service_users` → `personnel`（建 ID 映射表 `_svcuser_to_personnel`）
2. **工作单位 + 项目 + 区域**：已在 devices 迁移中完成
3. **Checkpoints 字典**：扫 `patrol_path_points` 去重生成 `patrol_checkpoints`
4. **Routes**：`patrol_path` → `patrol_routes`
5. **Route Points**：`patrol_path_points` → `patrol_route_points`（关联 checkpoints）
6. **Plans**：`patrol_plan` → `patrol_plans`（翻译 member_list、cycle_type、status）
7. **Tasks**：`patrol_task` → `patrol_tasks`（翻译 member_list、status、schedule→completion_pct）
8. **Exceptions**：`patrol_exception_report` → `patrol_exceptions`
9. **Checkins**：`patrol_task_log` → `patrol_checkins`（最后，因为它依赖 tasks/exceptions/route_points 都迁完）

---

## 迁移 SQL 骨架（示例）

```sql
-- 1. Routes（最简单，字段基本直通）
INSERT INTO patrol_routes (id, work_unit_id, project_id, name, created_at, updated_at)
SELECT id, work_unit_id, project_id, name, created_at, updated_at
FROM legacy.patrol_path;

-- 2. Plans（status + cycle_type 需要 CASE 翻译）
INSERT INTO patrol_plans (
  id, name, start_date, end_date, hours_start, hours_end,
  route_id, serial_number, member_ids, cycle_type, cycle, status,
  work_unit_id, project_id, created_at, updated_at
)
SELECT
  id, name, start_date, end_date, hours_start, hours_end,
  path_id, serial_number,
  member_list,   -- JSON 原样；实际需用 Python 脚本翻译 service_user → personnel
  CASE cycle_type WHEN 1 THEN 'daily' WHEN 2 THEN 'weekly' ELSE 'daily' END,
  cycle,
  CASE status WHEN 0 THEN 'pending' WHEN 1 THEN 'running'
              WHEN 2 THEN 'completed' WHEN 3 THEN 'cancelled' ELSE 'pending' END,
  work_unit_id, project_id, created_at, updated_at
FROM legacy.patrol_plan;

-- 3. Exceptions（type 是 varchar 存的 tinyint 字符串，要 CAST + CASE）
INSERT INTO patrol_exceptions (
  id, reporter_id, work_unit_id, project_id, exception_type,
  location_desc, photos, remark, status, task_id, area_id,
  created_at, updated_at
)
SELECT
  id,
  -- reporter_id 需通过 service_user → personnel 映射翻译，此处略
  service_user_id,
  work_unit_id, project_id,
  CASE CAST(type AS UNSIGNED)
       WHEN 1 THEN 'device_fault' WHEN 2 THEN 'access_control'
       WHEN 3 THEN 'safety_hazard' WHEN 4 THEN 'suspicious_person'
       WHEN 5 THEN 'suspicious_item' WHEN 6 THEN 'suspicious_smell'
       WHEN 7 THEN 'suspicious_sound' WHEN 8 THEN 'suspicious_vehicle'
       ELSE 'other' END,
  location, pic, remark,
  CASE status WHEN 0 THEN 'pending' WHEN 1 THEN 'resolved' ELSE 'pending' END,
  task_id, area_id, created_at, updated_at
FROM legacy.patrol_exception_report;
```

**实际执行时**：优先用 Python 脚本而不是纯 SQL，这样可以直接 `from app.migration.legacy_maps import LEGACY_PATROL_*` 复用翻译表，避免在 SQL 里手写 CASE 出错。

---

## 已知陷阱

1. **老系统 `patrol_exception_report.type` 是 varchar 但存数字字符串**。不要假设是中文。迁移时要 `int(value)` 再查表；非数字 → `'other'`。
2. **老系统 `patrol_plan.member_list` 和 `patrol_task.member_list` 是同步冗余**。任务继承计划的人员，迁移时都直通即可，但要翻译 service_user_id → personnel.id。
3. **老系统 `patrol_path_points` 一个路线可以有重复的点位名**，新系统拆表后 checkpoints 是字典，去重时 key 需要包含 `(name, address, beacons_id)` 否则会合并不同楼层的同名点位。
4. **`is_checkin` 含义不明确**：老系统里它指"打卡成功/失败"，新系统改名 `is_success` 使它更准确。不要混淆 "checkin 事件发生了没" 与 "checkin 成功了没"。
5. **巡更消息 `patrol_messages`**：老系统存的是微信推送历史，不是业务数据。**不迁**。新系统的推送通道是 MQTT/WebSocket，历史推送无意义。
6. **老系统没有 `patrol_checkpoints` 字典**。checkpoint 概念是新系统引入的——老系统里"点位"就等于"路线上的点"。迁移时要主动去重生成字典。

---

## 变更日志

| 日期 | 变更 | 作者 |
|---|---|---|
| 2026-04-12 | 初版——列映射、枚举表、SQL 骨架 | Claude + nijie |
