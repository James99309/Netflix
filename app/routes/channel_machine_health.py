"""Sprint F2 (2026-05-21): 信道机降级模式 — 网关上报接收 + 前端查询.

网关 ChannelMachineHealthMonitor 检测到 81 帧 speaker 全 0 时上推 state=degraded;
恢复时上推 state=healthy. 当前状态从 (driver_name, channel_machine_sn) 维度的
最新 event 取 — 不维护单独的 state 视图表, 避免一致性 bug.
"""
import logging
from datetime import datetime, timezone

from flask import Blueprint, request, jsonify
from sqlalchemy import text

from app.extensions import db
from app.models.channel_machine_health import ChannelMachineHealthEvent
from app.utils.auth import login_required, role_required

bp = Blueprint('channel_machine_health', __name__)
logger = logging.getLogger(__name__)


def _parse_iso(s):
    if not s:
        return None
    try:
        if s.endswith('Z'):
            s = s[:-1] + '+00:00'
        return datetime.fromisoformat(s)
    except (ValueError, TypeError):
        return None


@bp.route('/api/edge/channel-machine-health', methods=['POST'])
@role_required('admin', 'service', 'edge_gateway')
def ingest_channel_machine_health():
    """网关 push 接收口. Payload:
        {driver_name, channel_machine_sn, state, sample_total, sample_zero_speaker, detected_at}
    """
    data = request.get_json() or {}
    driver_name = data.get('driver_name')
    state = data.get('state')
    if not driver_name or state not in ('degraded', 'healthy', 'unknown'):
        return jsonify({'error': 'driver_name 必填, state 必须是 degraded/healthy/unknown'}), 400

    evt = ChannelMachineHealthEvent(
        driver_name=driver_name,
        channel_machine_sn=data.get('channel_machine_sn'),
        state=state,
        sample_total=data.get('sample_total'),
        sample_zero_speaker=data.get('sample_zero_speaker'),
        detected_at=_parse_iso(data.get('detected_at')),
    )
    db.session.add(evt)
    db.session.commit()
    logger.info('channel_machine_health: driver=%s sn=%s state=%s (total=%s zeros=%s)',
                driver_name, evt.channel_machine_sn, state, evt.sample_total,
                evt.sample_zero_speaker)
    return jsonify({'id': evt.id, 'received_at': evt.received_at.isoformat()})


@bp.route('/api/channel-machine-health/active', methods=['GET'])
@login_required
def list_active_degraded():
    """前端 banner 查询: 返回当前 state='degraded' 的 (driver_name, sn) 列表.

    SQL: 每个 (driver_name, sn) 组取最新 event, 若 state='degraded' 即为当前降级.
    """
    rows = db.session.execute(text("""
        SELECT DISTINCT ON (driver_name, COALESCE(channel_machine_sn, ''))
               id, driver_name, channel_machine_sn, state, sample_total,
               sample_zero_speaker, detected_at, received_at
        FROM channel_machine_health_events
        ORDER BY driver_name, COALESCE(channel_machine_sn, ''), received_at DESC
    """)).all()
    degraded = [
        {
            'id': r.id,
            'driver_name': r.driver_name,
            'channel_machine_sn': r.channel_machine_sn,
            'state': r.state,
            'sample_total': r.sample_total,
            'sample_zero_speaker': r.sample_zero_speaker,
            'detected_at': r.detected_at.isoformat() if r.detected_at else None,
            'received_at': r.received_at.isoformat() if r.received_at else None,
        }
        for r in rows if r.state == 'degraded'
    ]
    return jsonify({'items': degraded, 'count': len(degraded)})


@bp.route('/api/channel-machine-health/events', methods=['GET'])
@login_required
def list_events():
    """事件历史 (排错/审计用). 支持 ?driver_name= ?limit= ."""
    q = ChannelMachineHealthEvent.query
    driver_name = request.args.get('driver_name')
    if driver_name:
        q = q.filter(ChannelMachineHealthEvent.driver_name == driver_name)
    limit = min(int(request.args.get('limit', 50)), 200)
    events = q.order_by(ChannelMachineHealthEvent.received_at.desc()).limit(limit).all()
    return jsonify({'items': [e.to_dict() for e in events]})
