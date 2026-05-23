"""设备中心统计 API (Sprint S1).

4 endpoint:
- GET /api/devices/stats              KPI 5 值
- GET /api/devices/online-trend       24 点在线率趋势
- GET /api/devices/by-type-stats      按 product_type 分布
- GET /api/devices/by-system-stats    按系统横向对比 (始终全部系统)
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, request
from sqlalchemy import func

from app.extensions import db
from app.models.device import Device
from app.models.org import System
from app.utils.auth import login_required
from app.utils.data_scope import apply_project_scope

logger = logging.getLogger(__name__)

bp = Blueprint('device_stats', __name__)


def _status_counts(project_id, system_id):
    """Return dict[status_str, count] via GROUP BY — no ORM entity load."""
    q = db.session.query(Device.status, func.count(Device.id)) \
        .filter(Device.deleted_at.is_(None))
    if project_id:
        q = q.filter(Device.project_id == project_id)
    if system_id:
        q = q.filter(Device.system_id == system_id)
    q = apply_project_scope(q, Device.project_id)
    return dict(q.group_by(Device.status).all())


def _kpi_from_counts(counts):
    """Convert status-count dict to KPI payload dict."""
    total = sum(counts.values())
    online = counts.get('online', 0)
    offline = counts.get('offline', 0)
    fault = counts.get('fault', 0)
    online_rate = (online / total) if total else 0.0
    return {'total': total, 'online': online, 'offline': offline, 'fault': fault,
            'online_rate': round(online_rate, 4)}


@bp.route('/api/devices/stats', methods=['GET'])
@login_required
def stats():
    project_id = request.args.get('project_id', type=int)
    system_id = request.args.get('system_id', type=int)
    counts = _status_counts(project_id, system_id)
    body = _kpi_from_counts(counts)
    body['yesterday_online_rate'] = None  # 占位 — 等 health snapshot 接入后真实计算
    return jsonify(body)


@bp.route('/api/devices/online-trend', methods=['GET'])
@login_required
def online_trend():
    project_id = request.args.get('project_id', type=int)
    system_id = request.args.get('system_id', type=int)
    hours = request.args.get('hours', type=int) or 24
    hours = max(1, min(hours, 168))  # 1h ~ 7d
    # 一期: 不查历史, 用当前在线率重复 N 次作占位 (TimescaleStore 接入后改为真实分桶)
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    counts = _status_counts(project_id, system_id)
    cur_rate = _kpi_from_counts(counts)['online_rate']
    pts = []
    for i in range(hours, 0, -1):
        ts = (now - timedelta(hours=i)).isoformat()
        pts.append({'ts': ts, 'online_rate': cur_rate})
    return jsonify({'points': pts})


@bp.route('/api/devices/by-type-stats', methods=['GET'])
@login_required
def by_type_stats():
    project_id = request.args.get('project_id', type=int)
    system_id = request.args.get('system_id', type=int)
    q = db.session.query(
        func.lower(func.coalesce(Device.device_type, 'unknown')),
        func.count(Device.id)
    ).filter(Device.deleted_at.is_(None))
    if project_id:
        q = q.filter(Device.project_id == project_id)
    if system_id:
        q = q.filter(Device.system_id == system_id)
    q = apply_project_scope(q, Device.project_id)
    rows = q.group_by(func.lower(func.coalesce(Device.device_type, 'unknown'))).all()
    items = [{'product_type': k, 'count': c} for k, c in sorted(rows, key=lambda x: -x[1])]
    return jsonify({'items': items})


@bp.route('/api/devices/by-system-stats', methods=['GET'])
@login_required
def by_system_stats():
    project_id = request.args.get('project_id', type=int)
    if not project_id:
        return jsonify({'error': 'project_id required'}), 400
    # 单次双维度 GROUP BY — 不按系统逐一 query
    rows = db.session.query(Device.system_id, Device.status, func.count(Device.id)) \
        .filter(Device.deleted_at.is_(None)) \
        .filter(Device.project_id == project_id) \
        .group_by(Device.system_id, Device.status).all()
    by_sys: dict[int, dict[str, int]] = {}
    for sid, status, c in rows:
        by_sys.setdefault(sid, {})[status] = c
    systems = System.query.filter_by(project_id=project_id).filter(System.deleted_at.is_(None)).all()
    items = []
    for s in systems:
        k = _kpi_from_counts(by_sys.get(s.id, {}))
        k.update({'system_id': s.id, 'system_name': s.name})
        items.append(k)
    return jsonify({'items': items})



# ============ S2 user feedback (2026-05-23): 按设备类型告警分布 (包含 0 告警类型) ============

@bp.route('/api/alarms/by-device-type-stats', methods=['GET'])
@login_required
def alarms_by_device_type_stats():
    """概览页 by-device-type 告警分布卡片用.

    默认时窗 7d (168h). 支持 project_id / system_id 过滤.
    以 device_type x 有实际设备 为基准集合, 告警数 LEFT JOIN 相加,
    确保零告警类型 (如信道机) 也会出现 (alarm_count=0).
    Returns: {items: [{device_type, device_count, alarm_count}], hours, total_alarms}
    """
    from datetime import datetime, timedelta
    from sqlalchemy import func
    from app.models.alarm import Alarm

    project_id = request.args.get('project_id', type=int)
    system_id = request.args.get('system_id', type=int)
    hours = request.args.get('hours', type=int) or 168
    hours = max(1, min(hours, 24 * 30))
    from_ts = datetime.utcnow() - timedelta(hours=hours)

    dev_key = func.lower(func.coalesce(Device.device_type, 'unknown'))

    dev_q = (db.session.query(dev_key, func.count(Device.id))
             .filter(Device.deleted_at.is_(None)))
    if project_id:
        dev_q = dev_q.filter(Device.project_id == project_id)
    if system_id:
        dev_q = dev_q.filter(Device.system_id == system_id)
    dev_q = apply_project_scope(dev_q, Device.project_id)
    dev_counts = dict(dev_q.group_by(dev_key).all())

    alarm_q = (db.session.query(dev_key, func.count(Alarm.id))
               .join(Device, Device.id == Alarm.device_id)
               .filter(Device.deleted_at.is_(None), Alarm.created_at >= from_ts))
    if project_id:
        alarm_q = alarm_q.filter(Device.project_id == project_id)
    if system_id:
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

    return jsonify({
        'items': items,
        'hours': hours,
        'total_alarms': sum(x['alarm_count'] for x in items),
    })
