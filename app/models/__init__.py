from app.models.area import Area, Floor
from app.models.org import WorkUnit, Project, System, Department
from app.models.personnel import Personnel
from app.models.device import ProductType, Device, DeviceBinding
from app.models.device_param_value import DeviceParamValue
from app.models.patrol import (
    PatrolCheckpoint, PatrolRoute, PatrolRoutePoint,
    PatrolPlan, PatrolTask, PatrolCheckin, PatrolException,
)
from app.models.user import User
from app.models.service_account import ServiceAccount
from app.models.alarm import AlarmCode, Alarm, AlarmEvent, AlarmRuleTemplate, AlarmRuleTemplateItem  # G-031: +AlarmEvent; DDP-S2: -AlarmRule (G-030 已 0 调用)
from app.models.workorder import (
    WorkOrder, WorkOrderAlarmItem, WorkOrderMaintenanceItem, WorkOrderHistory,
)
from app.models.notification import Notification
from app.models.recording import Recording
from app.models.talkie_report import TalkieReport
from app.models.driver import (
    DriverType, Driver, DriverVersion, DriverAlarmCode, DriverParam, DriverTarget,
)
from app.models.log import LoginLog, OperationLog
from app.models.comm_log import CommLog
from app.models.cached_rejected_attempt import CachedRejectedAttempt
from app.models.pairing_code import PairingCode
from app.models.gateway_status_config import GatewayStatusConfig
from app.models.role import Role, Permission, RolePermission, UserRole
from app.models.icon_category import IconCategory
from app.models.icon_asset import IconAsset
from app.models.building_marker import BuildingMarker
from app.models.channel_machine_health import ChannelMachineHealthEvent  # Sprint F2 (2026-05-21)
from app.models.health import HealthRuleSet, HealthScoreHistory, DeviceTelemetryTs  # Sprint 1
from app.models.alarm_noise import AlarmNoiseRule, AlarmMaintenanceWindow  # G-031
from app.models.area_presence_snapshot import AreaPresenceSnapshot  # RTP 定位分布 (2026-05-29)
from app.models.position import (
    DevicePositionCurrent, DevicePositionTs,
    LocationRule, LocationCalibration, FloorZone,
)  # LOC-A 定位中台 Spec A (2026-05-29)
from app.models.terminal_session import TerminalSession  # LOC-B Spec B §5 (2026-06-03)

__all__ = [
    "Area", "Floor", "WorkUnit", "Project", "System", "Department",
    "Personnel", "ProductType", "Device",
    "DeviceBinding", "DeviceParamValue", "PatrolCheckpoint", "PatrolRoute",
    "PatrolRoutePoint", "PatrolPlan", "PatrolTask", "PatrolCheckin", "PatrolException",
    "User", "ServiceAccount", "AlarmCode", "Alarm", "AlarmEvent",
    "AlarmRuleTemplate", "AlarmRuleTemplateItem",
    "WorkOrder", "WorkOrderAlarmItem", "WorkOrderMaintenanceItem", "WorkOrderHistory",
    "Notification", "Recording", "TalkieReport",
    "DriverType", "Driver", "DriverVersion",
    "DriverAlarmCode", "DriverParam", "DriverTarget",
    "LoginLog", "OperationLog",
    "CommLog", "CachedRejectedAttempt",
    "PairingCode",
    "GatewayStatusConfig",
    "Role", "Permission", "RolePermission", "UserRole",
    "IconCategory", "IconAsset", "BuildingMarker",
    "AlarmNoiseRule", "AlarmMaintenanceWindow",
    "AreaPresenceSnapshot",
    "DevicePositionCurrent", "DevicePositionTs",
    "LocationRule", "LocationCalibration", "FloorZone",
    "TerminalSession",
]
