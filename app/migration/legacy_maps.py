"""Legacy NetFlex30 → Netflex translation maps.

Single source of truth for tinyint-enum → varchar translations when migrating
data from the old NetFlex30 (Laravel/MySQL) system.

**Usage**:
- Future migration scripts should `from app.migration.legacy_maps import ...`
  instead of hand-copying translation tables.
- Model code should reference these constants when accepting legacy-encoded
  input (e.g. an import endpoint).

**Keep in sync with**: `docs/migration/netflex30-devices.md`
"""

# ── devices.type (old tinyint) → devices.device_type (new varchar) ──
#
# Source: NetFlex.old/NetFlex30/xunjian-server/Modules/Project/Database/
#         Migrations/2021_12_31_165232_create_devices_table.php (column comment)
LEGACY_DEVICE_TYPE_MAP = {
    0: 'unknown',
    1: 'channel_machine',    # 信道机
    2: 'near_end_machine',   # 近端机
    3: 'far_end_machine',    # 远端机
    4: 'combiner_platform',  # 合路平台
    5: 'antenna',            # 天线
    6: 'walkie_talkie',      # 对讲机 (radio)
    10: 'splitter',          # 分功器
    11: 'duplexer',          # 双工器
    12: 'combiner',          # 合路器
    13: 'ibeacon',           # iBeacon
    14: 'charging_station',  # 智能座充
}

# Reverse map for writing back to old-format (rarely needed)
LEGACY_DEVICE_TYPE_REVERSE = {v: k for k, v in LEGACY_DEVICE_TYPE_MAP.items()}


def legacy_device_type_to_str(code):
    """Translate old tinyint device type to new string. Unknown codes → 'unknown'."""
    if code is None:
        return None
    return LEGACY_DEVICE_TYPE_MAP.get(int(code), 'unknown')


# ── devices.status semantic conflict ──
#
# Old status (tinyint): 0=pending activation, 1=activated (provisioning state)
# New status (varchar): 'offline'/'online'/'alarm'/'maintenance' (operational state)
#
# These are NOT the same dimension. See docs/migration/netflex30-devices.md for
# the decision: migrate everything to 'offline' and let the new system's
# heartbeat mechanism repopulate the operational state.
LEGACY_DEVICE_STATUS_MIGRATION = 'offline'  # target value for all old rows


# ─────────────────────────────────────────────────────────────────────────
# Patrol module translations
# Source: NetFlex.old/NetFlex30/xunjian-server/heyuan_cloud.sql (DDL comments)
#         + config/business.php (exception type enum)
# Keep in sync with: docs/migration/netflex30-patrol.md
# ─────────────────────────────────────────────────────────────────────────

# ── patrol_task_log.type → patrol_checkins.event_type ──
# Old: 1=开始, 2=打卡, 3=异常上报, 4=结束
# New: stringified — stable across DB engines, readable in logs
LEGACY_PATROL_EVENT_TYPE_MAP = {
    1: 'start',
    2: 'checkpoint',
    3: 'exception',
    4: 'finish',
}

# ── patrol_plan.cycle_type → patrol_plans.cycle_type ──
# Old: 1=每天, 2=每周
LEGACY_PATROL_PLAN_CYCLE_MAP = {
    1: 'daily',
    2: 'weekly',
}

# ── patrol_plan.status → patrol_plans.status ──
# Old: 0=未开始, 1=进行中, 2=已完成, 3=已取消
LEGACY_PATROL_PLAN_STATUS_MAP = {
    0: 'pending',
    1: 'running',
    2: 'completed',
    3: 'cancelled',
}

# ── patrol_task.status → patrol_tasks.status ──
# Old: 0=待开始, 1=进行中, 2=已完成, 3=已取消, 4=未完成 (overdue)
LEGACY_PATROL_TASK_STATUS_MAP = {
    0: 'pending',
    1: 'running',
    2: 'completed',
    3: 'cancelled',
    4: 'overdue',
}

# ── patrol_exception_report.status → patrol_exceptions.status ──
# Old: 0=未处理, 1=已处理
LEGACY_PATROL_EXCEPTION_STATUS_MAP = {
    0: 'pending',
    1: 'resolved',
}

# ── patrol_exception_report.type → patrol_exceptions.exception_type ──
# Old column is `varchar(64)` but values are the tinyint codes from
# config/business.php: patrol_exception_report (stored as stringified digits).
# We translate them to descriptive English slugs for the new schema.
LEGACY_PATROL_EXCEPTION_TYPE_MAP = {
    1: 'device_fault',        # 设备异常
    2: 'access_control',      # 门禁异常
    3: 'safety_hazard',       # 安全隐患
    4: 'suspicious_person',   # 可疑人员
    5: 'suspicious_item',     # 可疑物品
    6: 'suspicious_smell',    # 可疑气味
    7: 'suspicious_sound',    # 可疑声音
    8: 'suspicious_vehicle',  # 可疑车辆
    9: 'other',               # 其它
}


def legacy_patrol_event_type_to_str(code):
    if code is None:
        return None
    return LEGACY_PATROL_EVENT_TYPE_MAP.get(int(code), 'unknown')


def legacy_patrol_plan_status_to_str(code):
    if code is None:
        return 'pending'
    return LEGACY_PATROL_PLAN_STATUS_MAP.get(int(code), 'pending')


def legacy_patrol_task_status_to_str(code):
    if code is None:
        return 'pending'
    return LEGACY_PATROL_TASK_STATUS_MAP.get(int(code), 'pending')


def legacy_patrol_exception_type_to_str(code):
    if code is None or code == '':
        return 'other'
    try:
        return LEGACY_PATROL_EXCEPTION_TYPE_MAP.get(int(code), 'other')
    except (ValueError, TypeError):
        return 'other'
