# NetFlex30 → Netflex: `devices` 表迁移映射

**单一真相来源**。未来任何人（或任何 Claude 会话）写老系统到新系统的 `devices` 迁移脚本，**第一件事就是读这份文档**。不要靠直觉对 schema。

---

## 背景

- **老系统**：NetFlex30（Laravel 7 + MySQL + `nwidart/laravel-modules`）
- **老表 DDL**：`NetFlex.old/NetFlex30/xunjian-server/Modules/Project/Database/Migrations/2021_12_31_165232_create_devices_table.php`
- **老表快照**：`NetFlex.old/NetFlex30/xunjian-server/heyuan_cloud.sql`
- **新系统**：Netflex（Flask + SQLAlchemy + PostgreSQL）
- **新表模型**：`app/models/device.py`

---

## 列映射总表

| 老列（NetFlex30） | 老类型 | 新列（Netflex） | 新类型 | 迁移动作 |
|---|---|---|---|---|
| `id` | BIGINT UNSIGNED | `id` | INTEGER | 直通 |
| `pid` | BIGINT UNSIGNED DEFAULT 0 | `parent_id` | INTEGER NULL FK→devices.id | **0 → NULL**；其他值直通 |
| `name` | VARCHAR(255) | `name` | VARCHAR(100) | 直通（注意长度截断） |
| `type` | TINYINT UNSIGNED | `device_type` | VARCHAR(50) | **CASE 翻译**，见下方枚举表 |
| `device_type_id` | INT UNSIGNED | `device_type_id` | INTEGER FK→product_types.id | 直通（注意：新系统的 `product_types` 表对应老系统的 `device_types` 表，需先迁 product_types） |
| `device_image` | VARCHAR(255) | `device_image` | VARCHAR(50) | 直通（注意长度截断） |
| `sn` | VARCHAR(255) | `sn` | VARCHAR(255) | 直通 |
| `device_port` | SMALLINT UNSIGNED | `device_port` | INTEGER | 直通 |
| `device_ip` | VARCHAR(255) | `device_ip` | VARCHAR(255) | 直通 |
| `device_id` | VARCHAR(255) | `device_channel_id` | VARCHAR(255) | **改名**（新系统的 `device_id` 是 PK 整数，所以老的 `device_id`（信道机 ID）必须改名） |
| `location` | VARCHAR(255) | `location` | VARCHAR(200) | 直通 |
| `location_index` | VARCHAR(255) | `location_index` | VARCHAR(255) | 直通 |
| `address` | VARCHAR(255) | `address` | VARCHAR(255) | 直通 |
| `location_image` | VARCHAR(255) | `location_image` | VARCHAR(255) | 直通 |
| `remark` | VARCHAR(255) | `remark` | VARCHAR(255) | 直通 |
| `device_code` | VARCHAR(255) UNIQUE | `device_code` | VARCHAR(255) (partial-unique，skip NULL/软删) | 直通 |
| `project_id` | VARCHAR(255) | `project_id` | INTEGER FK→projects.id | **类型转换**：老是 varchar，新是 FK。迁移时 `CAST(project_id AS INTEGER)`，并确保老 project_id 在新 projects 表中存在 |
| `system_id` | INT UNSIGNED DEFAULT 0 | `system_id` | INTEGER FK→systems.id | **0 → NULL**；其他值检查是否存在于新 systems 表 |
| `status` | TINYINT UNSIGNED | `status` | VARCHAR(20) | ⚠ **语义冲突**，见下方说明 |
| `alarm_type_config` | VARCHAR(255) (JSON 字符串) | `alarm_type_config` | JSON (native) | `JSON_DECODE` 或 Python `json.loads` 一次 |
| `order` | INT UNSIGNED DEFAULT 50 | `sort_order` | INTEGER DEFAULT 50 | **改名**（`order` 是 PostgreSQL 保留字，不想到处加双引号） |
| `tag` | VARCHAR(255) | `tag` | VARCHAR(255) | 直通 |
| `is_online` | TINYINT UNSIGNED DEFAULT 0 | `is_online` | BOOLEAN DEFAULT FALSE | **0→false, 1→true** |
| `zone_id` | BIGINT UNSIGNED DEFAULT 0 | `zone_id` | INTEGER | **0 → NULL**；其他直通 |
| `active_time` | INT UNSIGNED NULL (unix 秒) | `active_time` | BIGINT NULL | 直通 |
| `created_at` | TIMESTAMP NULL | `created_at` | TIMESTAMP | 直通 |
| `updated_at` | TIMESTAMP NULL | `updated_at` | TIMESTAMP | 直通 |
| `floor_id` | INT NULL | `floor_id` | INTEGER FK→floors.id | 直通（floors 表需先迁） |
| `area_id` | INT NULL | `area_id` | INTEGER FK→areas.id | 直通（areas 表需先迁） |
| `cabinet_no` | VARCHAR(128) NULL | `cabinet_no` | VARCHAR(128) | 直通 |
| `cabinet_sub_no` | VARCHAR(128) NULL | `cabinet_sub_no` | VARCHAR(128) | 直通 |
| `cradle_charger_type` | INT NULL | `cradle_charger_type` | INTEGER | 直通 |

### 只在新系统存在（老系统没有，迁移时取默认值）

| 新列 | 默认 | 说明 |
|---|---|---|
| `icon` | N/A | ~~已删~~ 2026-04-11 改名为 `device_image`（见表） |
| `position_lng` / `position_lat` | NULL | 新增的户外 GPS 坐标；老系统无此功能 |
| `indoor_pos_x` / `indoor_pos_y` | NULL | 新增的室内坐标；老系统无此功能 |
| `product_type_id` | N/A | ~~已删~~ 2026-04-11 改名为 `device_type_id`（见表） |
| `deleted_at` | NULL | 软删除，老系统无；迁移时全填 NULL |

### 只在老系统存在（新系统没有对应列）

**无**。上表已经覆盖所有 32 列。

---

## 枚举翻译：`devices.type` (tinyint) → `devices.device_type` (varchar)

**来源**：`NetFlex.old/NetFlex30/xunjian-server/Modules/Project/Database/Migrations/2021_12_31_165232_create_devices_table.php` 的 `type` 列 COMMENT。

| 老 type 值 | 含义 | 新 device_type 字符串 |
|---|---|---|
| 0 | 未分类 | `'unknown'` |
| 1 | 信道机 | `'channel_machine'` |
| 2 | 近端机 | `'near_end_machine'` |
| 3 | 远端机 | `'far_end_machine'` |
| 4 | 合路平台 | `'combiner_platform'` |
| 5 | 天线 | `'antenna'` |
| 6 | 对讲机（radio） | `'walkie_talkie'` |
| 10 | 分功器 | `'splitter'` |
| 11 | 双工器 | `'duplexer'` |
| 12 | 合路器 | `'combiner'` |
| 13 | iBeacon | `'ibeacon'` |
| 14 | 智能座充 | `'charging_station'` |

> ⚠ 这份翻译表在 `app/migration/legacy_maps.py` 里有一份可执行的 Python dict（`LEGACY_DEVICE_TYPE_MAP`）。**改动时两处同步**，或者脚本直接 `import` 避免重复。

---

## ⚠ 语义冲突：`status` 字段

**这是个真正需要产品决策的点，不能靠机械翻译**。

| 系统 | 字段类型 | 值 | 语义 |
|---|---|---|---|
| 老 | TINYINT | 0 | 待激活（设备已录入，但未启用） |
| 老 | TINYINT | 1 | 已激活（设备在运行） |
| 新 | VARCHAR | `'offline'` | 离线 |
| 新 | VARCHAR | `'online'` | 在线 |
| 新 | VARCHAR | `'alarm'` | 告警中 |
| 新 | VARCHAR | `'maintenance'` | 维护中 |

**问题**：老的 status 是"provisioning state"（是否已启用），新的 status 是"operational state"（设备当前在线状态）。这两个根本不是一个维度。

**建议迁移策略**：
- 老 status=0（未激活）→ 新 status='offline'（反正没启用就是不在线）
- 老 status=1（已激活）→ 新 status='offline'（具体在线/离线由新系统的心跳检测重新判断）
- **或者**新增一列 `provisioning_status` 承接老的 0/1 含义。是否要做由用户决定。

**当前决定**：先按第一种策略写，后续如有需要再补 provisioning 列。该决定写入此文档，不是代码注释——避免日后反复纠结。

---

## ⚠ 前置依赖

迁移 `devices` 表前必须先迁好这些引用表：

1. **`product_types`**（对应老 `device_types` 表）——否则 `device_type_id` FK 会失败
2. **`projects`** ——老表的 `project_id` 是 varchar，迁移前要先建好新 projects 表并拿到 id 映射
3. **`systems`** ——同上，需建好 systems 表
4. **`areas`** + **`floors`** ——FK 依赖

---

## 示例迁移 SQL（骨架）

```sql
-- 假设老库已通过 postgres_fdw 或 dblink 可访问为 schema old_netflex30
INSERT INTO devices (
    id, parent_id, name, device_type, device_type_id,
    device_image, sn, device_port, device_ip, device_channel_id,
    location, location_index, address, location_image,
    remark, device_code, project_id, system_id, status,
    alarm_type_config, sort_order, tag, is_online, zone_id,
    active_time, created_at, updated_at, floor_id, area_id,
    cabinet_no, cabinet_sub_no, cradle_charger_type
)
SELECT
    id,
    NULLIF(pid, 0) AS parent_id,
    name,
    CASE type
        WHEN 1 THEN 'channel_machine'
        WHEN 2 THEN 'near_end_machine'
        WHEN 3 THEN 'far_end_machine'
        WHEN 4 THEN 'combiner_platform'
        WHEN 5 THEN 'antenna'
        WHEN 6 THEN 'walkie_talkie'
        WHEN 10 THEN 'splitter'
        WHEN 11 THEN 'duplexer'
        WHEN 12 THEN 'combiner'
        WHEN 13 THEN 'ibeacon'
        WHEN 14 THEN 'charging_station'
        ELSE 'unknown'
    END AS device_type,
    device_type_id,
    device_image, sn, device_port, device_ip,
    device_id AS device_channel_id,
    location, location_index, address, location_image,
    remark, device_code,
    CAST(NULLIF(project_id, '') AS INTEGER) AS project_id,
    NULLIF(system_id, 0) AS system_id,
    'offline' AS status,  -- see 语义冲突 note
    CAST(alarm_type_config AS JSON) AS alarm_type_config,
    "order" AS sort_order,
    tag,
    (is_online = 1) AS is_online,
    NULLIF(zone_id, 0) AS zone_id,
    active_time, created_at, updated_at, floor_id, area_id,
    cabinet_no, cabinet_sub_no, cradle_charger_type
FROM old_netflex30.devices;
```

---

## 变更记录

| 日期 | 变更 | 为什么 |
|---|---|---|
| 2026-04-11 | 初版 | 设备模块新旧对齐审计 |
| 2026-04-11 | 3 列改名：`icon`→`device_image`、`location_desc`→`location`、`product_type_id`→`device_type_id` | 方案 B：让 DB 层和老系统 1:1，API 层通过 `to_dict()` 保持前端契约不变 |
