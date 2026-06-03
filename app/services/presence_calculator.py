"""RTP 定位分布 — 业务核心计算 (唯一 source of truth).

依赖:
  - Personnel.active_bindings (DeviceBinding where unbound_at IS NULL)
  - Device.status (== 'online' 表示在线; 与 alarm_facade.py:264 行一致用法)
  - Device.area_id (室内位置归属)
  - Device.position_lng / position_lat (室外 GPS)
  - Area.boundary_polygon (室外区域归属判定)
"""
from collections import defaultdict
from typing import Optional, List, Dict

from app.extensions import db
from app.models import Personnel, Device, DeviceBinding, Area
from app.utils.geo import point_in_polygon


def _positionable_personnel(project_id: int) -> List[Personnel]:
    """项目内**可定位**人员 = 至少有 1 条 active binding (unbound_at IS NULL) 的人员.

    定位分布只统计这类人 (与实时定位人员列表 derivePersonRows 口径一致):
    无任何设备绑定的人员永远无法定位, 计入"离线"会虚高离线数 (本模块 source of truth).
    单子查询取 personnel_id 集合, 避免 N+1.
    """
    bound_pids = (
        db.session.query(DeviceBinding.personnel_id)
        .filter(DeviceBinding.unbound_at.is_(None))
        .filter(DeviceBinding.personnel_id.isnot(None))
        .distinct()
    )
    from app.models.terminal_session import TerminalSession
    session_pids = (
        db.session.query(TerminalSession.personnel_id)
        .filter(TerminalSession.logout_at.is_(None))
        .filter(TerminalSession.personnel_id.isnot(None))
        .distinct()
    )
    return (
        Personnel.query
        .filter(Personnel.project_id == project_id)
        .filter(db.or_(Personnel.id.in_(bound_pids), Personnel.id.in_(session_pids)))
        .all()
    )


def _primary_device_id(personnel: Personnel) -> Optional[int]:
    """返回人员第一个 active binding 的 device_id, 无则 None."""
    b = DeviceBinding.query.filter_by(
        personnel_id=personnel.id, unbound_at=None,
    ).order_by(DeviceBinding.id.asc()).first()
    return b.device_id if b else None


def _all_active_device_ids(personnel: Personnel) -> List[int]:
    bindings = DeviceBinding.query.filter_by(
        personnel_id=personnel.id, unbound_at=None,
    ).all()
    return [b.device_id for b in bindings]


def is_personnel_online(personnel: Personnel) -> bool:
    """在线 = 至少一台 active binding 设备 status == 'online'.

    无 binding 或全部 offline = 离线.
    """
    device_ids = _all_active_device_ids(personnel)
    if not device_ids:
        return False
    online_count = Device.query.filter(
        Device.id.in_(device_ids),
        Device.status == 'online',
    ).count()
    return online_count > 0


def assign_personnel_area(personnel: Personnel, areas: List[Area]) -> Optional[int]:
    """归属逻辑:
      - 主绑定设备无 → None (不计入任何区域)
      - 主绑定设备无位置 → None
      - 主绑定设备 area_id != NULL → 归属该 area
      - 主绑定设备 area_id == NULL 且 GPS != NULL → polygon test → area or NULL (室外)
    """
    pdid = _primary_device_id(personnel)
    if pdid is None:
        return None
    dev = Device.query.get(pdid)
    if dev is None:
        return None
    # 室内: area_id 直接归属
    if dev.area_id is not None:
        return dev.area_id
    # 室外: 必须有 GPS
    if dev.position_lng is None or dev.position_lat is None:
        return None
    # polygon test
    for a in areas:
        if a.boundary_polygon and point_in_polygon(
            dev.position_lng, dev.position_lat, a.boundary_polygon,
        ):
            return a.id
    return None  # 室外伪行


def compute_area_online_counts(project_id: int) -> Dict[Optional[int], int]:
    """对项目内**在线**人员按区域 (含 NULL 室外) 聚合计数.

    返回: { area_id_or_None: count }. 离线人员 / 无 binding 不计入任何 key.
    """
    areas = Area.query.filter_by(project_id=project_id).all()
    persons = _positionable_personnel(project_id)
    counts: Dict[Optional[int], int] = defaultdict(int)
    for p in persons:
        if not is_personnel_online(p):
            continue
        aid = assign_personnel_area(p, areas)
        counts[aid] += 1  # aid 可能是 None (室外)
    return dict(counts)


def compute_project_presence(project_id: int) -> dict:
    """端点 GET /api/projects/<pid>/positions/presence 的当前快照部分.

    返回:
      {
        'overview': { 'online': N, 'offline': M },
        'area_counts': { area_id_or_None: count },
        'areas_meta': [ {'area_id': ..., 'area_name': ..., 'sort_order': ...}, ... ]  # 含 {area_id: None, ...} 室外
      }
    """
    persons = _positionable_personnel(project_id)
    online = sum(1 for p in persons if is_personnel_online(p))
    offline = len(persons) - online
    counts = compute_area_online_counts(project_id)
    areas = Area.query.filter_by(project_id=project_id).order_by(Area.sort_order.asc()).all()
    areas_meta = [
        {'area_id': a.id, 'area_name': a.name, 'sort_order': a.sort_order or 0}
        for a in areas
    ]
    areas_meta.append({'area_id': None, 'area_name': '室外', 'sort_order': 99999})
    return {
        'overview': {'online': online, 'offline': offline},
        'area_counts': counts,
        'areas_meta': areas_meta,
    }
