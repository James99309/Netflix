"""DDP Sprint 2 — 设备查询 facade.

公开函数全部接受 view_mode 参数:
- view_mode='user' (前台): 隐藏 pending (待配对设备), 隐藏软删
- view_mode='admin' (后台): 显示含 pending; 软删仍隐藏 (软删=回收站不在主视图)

业务原则: 前台=业务用户可见运营设备 / 后台=管理员可管理设备 (含待配对).
spec: ~/.claude/plans/2026-05-26-ddp-sprint2-view-layer-spec.md
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import func, or_

from app.extensions import db
from app.models.device import Device, ProductType
from app.models.org import System
from app.utils.data_scope import apply_project_scope

logger = logging.getLogger(__name__)

VIEW_USER = 'user'
VIEW_ADMIN = 'admin'


# === 内部 helper ===

def _apply_view_mode_filter(query, view_mode: str):
    """user/admin 共用过滤. 二者都隐藏软删 (deleted_at IS NOT NULL).

    差异: user 模式还隐藏 status='pending' (待配对设备只给 admin 看).
    """
    query = query.filter(Device.deleted_at.is_(None))
    if view_mode == VIEW_USER:
        query = query.filter(Device.status != 'pending')
    return query


# === 公开 API ===

def list_devices(
    project_id: Optional[int] = None,
    view_mode: str = VIEW_USER,
    *,
    system_id: Optional[int] = None,
    gateway_id: Optional[int] = None,
    area_id: Optional[int] = None,
    device_type: Optional[str] = None,
    status: Optional[str] = None,
    source: Optional[str] = None,
    capability: Optional[str] = None,
) -> list:
    """统一设备列表查询.

    Args:
        project_id: 项目 id (None=不限).
        view_mode: 'user' (前台) 或 'admin' (后台).
        system_id / gateway_id / area_id: 关联过滤.
        device_type: device_type 字符串精确匹配.
        status: 状态精确匹配 (online/offline/fault/pending).
        source: 来源 (manual/edge_confirmed/edge_pending).
        capability: 能力维度过滤 (跟 ProductType.capabilities 比对).

    Returns:
        list[device_dict] (不分页, 跟 legacy 接口 shape 一致).

    Note:
        edge_gateway 同步路径 (G-017 Q1) 不走 facade, 路由层保留独立分支.
    """
    q = Device.query
    q = _apply_view_mode_filter(q, view_mode)

    if project_id is not None:
        q = q.filter(Device.project_id == project_id)
    q = apply_project_scope(q, Device.project_id)

    if system_id is not None:
        q = q.filter(Device.system_id == system_id)
    if gateway_id is not None:
        q = q.filter(Device.gateway_id == gateway_id)
    if area_id is not None:
        q = q.filter(Device.area_id == area_id)
    if device_type:
        q = q.filter(Device.device_type == device_type)
    if status:
        q = q.filter(Device.status == status)
    if source:
        q = q.filter(Device.source == source)

    items = [d.to_dict() for d in q.all()]

    # capability 在 to_dict 后过滤 (因为要查 product_type.capabilities)
    if capability:
        pt_caps = {pt.id: (pt.capabilities or []) for pt in
                   ProductType.query.filter(ProductType.deleted_at.is_(None)).all()}
        items = [d for d in items
                 if capability in pt_caps.get(d.get('product_type_id'), [])]

    return items


def device_detail(device_id: int, view_mode: str = VIEW_USER) -> Optional[dict]:
    """单设备完整信息.

    Returns:
        device dict, 或 None (不存在 / 被过滤掉).
    """
    q = Device.query.filter(Device.id == device_id)
    q = _apply_view_mode_filter(q, view_mode)
    q = apply_project_scope(q, Device.project_id)
    d = q.first()
    return d.to_dict() if d else None


def _status_counts(project_id: Optional[int], system_id: Optional[int], view_mode: str) -> dict:
    """Return dict[status_str, count] via GROUP BY — no ORM entity load."""
    q = db.session.query(Device.status, func.count(Device.id))
    q = _apply_view_mode_filter(q, view_mode)
    if project_id is not None:
        q = q.filter(Device.project_id == project_id)
    if system_id is not None:
        q = q.filter(Device.system_id == system_id)
    q = apply_project_scope(q, Device.project_id)
    return dict(q.group_by(Device.status).all())


def _kpi_from_counts(counts: dict) -> dict:
    """status-count dict → KPI 5 值."""
    total = sum(counts.values())
    online = counts.get('online', 0)
    offline = counts.get('offline', 0)
    fault = counts.get('fault', 0)
    online_rate = (online / total) if total else 0.0
    return {
        'total': total, 'online': online, 'offline': offline, 'fault': fault,
        'online_rate': round(online_rate, 4),
    }


def device_stats(
    project_id: Optional[int] = None,
    view_mode: str = VIEW_USER,
    *,
    system_id: Optional[int] = None,
) -> dict:
    """KPI 5 值: total/online/offline/fault/online_rate + yesterday_online_rate 占位."""
    counts = _status_counts(project_id, system_id, view_mode)
    body = _kpi_from_counts(counts)
    body['yesterday_online_rate'] = None  # 占位 — 等 health snapshot 接入后真实计算
    return body


# === Task 5 占位 (online_trend / by_type / by_system / topology) ===
# 待加函数, 模式同上.


# ============================================================================
# Task 5 追加: online_trend / devices_by_type / devices_by_system / alarms_by_device_type
# ============================================================================

from app.models.alarm import Alarm
from app.services.alarm_facade import _apply_user_filters as _alarm_user_filters


def online_trend(
    project_id: Optional[int] = None,
    view_mode: str = VIEW_USER,
    *,
    hours: int = 24,
    system_id: Optional[int] = None,
) -> dict:
    """24h-168h 在线率时序.

    一期: 用当前在线率重复 N 次作占位 (TimescaleStore 接入后改为真实分桶, 跟 spec §6 B11 一致).
    """
    hours = max(1, min(hours, 168))
    counts = _status_counts(project_id, system_id, view_mode)
    cur_rate = _kpi_from_counts(counts)['online_rate']
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    pts = []
    for i in range(hours, 0, -1):
        ts = (now - timedelta(hours=i)).isoformat()
        pts.append({'ts': ts, 'online_rate': cur_rate})
    return {'points': pts}


def devices_by_type(
    project_id: Optional[int] = None,
    view_mode: str = VIEW_USER,
    *,
    system_id: Optional[int] = None,
) -> dict:
    """按 device_type 分布. Returns {items: [{product_type, count}], ...}."""
    dev_key = func.lower(func.coalesce(Device.device_type, 'unknown'))
    q = db.session.query(dev_key, func.count(Device.id))
    q = _apply_view_mode_filter(q, view_mode)
    if project_id is not None:
        q = q.filter(Device.project_id == project_id)
    if system_id is not None:
        q = q.filter(Device.system_id == system_id)
    q = apply_project_scope(q, Device.project_id)
    rows = q.group_by(dev_key).all()
    items = [{'product_type': k, 'count': c} for k, c in sorted(rows, key=lambda x: -x[1])]
    return {'items': items}


def devices_by_system(
    project_id: int,
    view_mode: str = VIEW_USER,
) -> dict:
    """按系统对比 KPI. Returns {items: [{system_id, system_name, total, online, offline, fault, online_rate}]}.

    project_id 必传 (按系统切片只在项目内有意义).
    """
    base = db.session.query(Device.system_id, Device.status, func.count(Device.id))
    base = _apply_view_mode_filter(base, view_mode)
    base = base.filter(Device.project_id == project_id)
    base = apply_project_scope(base, Device.project_id)
    rows = base.group_by(Device.system_id, Device.status).all()

    by_sys: dict = {}
    for sid, status, c in rows:
        by_sys.setdefault(sid, {})[status] = c

    systems = (System.query
               .filter_by(project_id=project_id)
               .filter(System.deleted_at.is_(None))
               .all())
    items = []
    for s in systems:
        k = _kpi_from_counts(by_sys.get(s.id, {}))
        k.update({'system_id': s.id, 'system_name': s.name})
        items.append(k)
    return {'items': items}


def alarms_by_device_type(
    project_id: Optional[int] = None,
    view_mode: str = VIEW_USER,
    *,
    hours: int = 168,
    system_id: Optional[int] = None,
) -> dict:
    """按 device_type 分组的告警计数 + 设备数 (Overview 卡片用).

    跨 alarms+devices 聚合: device 表是基准集合 (零告警类型也保留 alarm_count=0),
    告警计数 GROUP BY 同 key 取 LEFT JOIN 效果.

    view_mode='user': alarm 计数仅算前台可见告警 (调 alarm_facade._apply_user_filters).
    """
    hours = max(1, min(hours, 24 * 30))
    from_ts = datetime.utcnow() - timedelta(hours=hours)
    dev_key = func.lower(func.coalesce(Device.device_type, 'unknown'))

    # ── device 基准集合 ──
    dev_q = db.session.query(dev_key, func.count(Device.id))
    dev_q = _apply_view_mode_filter(dev_q, view_mode)
    if project_id is not None:
        dev_q = dev_q.filter(Device.project_id == project_id)
    if system_id is not None:
        dev_q = dev_q.filter(Device.system_id == system_id)
    dev_q = apply_project_scope(dev_q, Device.project_id)
    dev_counts = dict(dev_q.group_by(dev_key).all())

    # ── alarm 计数 (view_mode 决定是否锚字典 + 过滤 suppressed) ──
    alarm_q = (db.session.query(dev_key, func.count(Alarm.id))
               .join(Device, Device.id == Alarm.device_id)
               .filter(Device.deleted_at.is_(None),
                       Alarm.created_at >= from_ts))
    if view_mode == VIEW_USER:
        alarm_q = _alarm_user_filters(alarm_q)
    if project_id is not None:
        alarm_q = alarm_q.filter(Device.project_id == project_id)
    if system_id is not None:
        alarm_q = alarm_q.filter(Device.system_id == system_id)
    alarm_q = apply_project_scope(alarm_q, Device.project_id)
    alarm_counts = dict(alarm_q.group_by(dev_key).all())

    items = []
    for dt, dc in dev_counts.items():
        items.append({
            'device_type': dt,
            'device_count': dc,
            'alarm_count': alarm_counts.get(dt, 0),
        })
    items.sort(key=lambda x: (-x['alarm_count'], -x['device_count']))

    return {
        'items': items,
        'hours': hours,
        'total_alarms': sum(x['alarm_count'] for x in items),
    }
