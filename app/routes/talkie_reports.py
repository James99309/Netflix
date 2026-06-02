"""对讲机上报 — 接收边缘网关 push 的 talkie_report。"""

from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models import Device, TalkieReport
from app.utils.auth import login_required, role_required
from app.utils.comm_log_hook import log_edge_inbound

bp = Blueprint('talkie_reports', __name__)


def _parse_reported_at(value):
    """接受 ISO 字符串、unix 秒/毫秒、或 None。"""
    if value is None or value == '':
        return None
    if isinstance(value, (int, float)):
        ts = float(value)
        if ts > 1e12:
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError:
            try:
                ts = float(value)
                if ts > 1e12:
                    ts /= 1000.0
                return datetime.fromtimestamp(ts, tz=timezone.utc)
            except ValueError:
                return None
    return None


@bp.route('/api/talkie-reports', methods=['POST'])
@role_required('admin', 'service', 'fire', 'operator', 'edge_gateway')
@log_edge_inbound
def create_talkie_report():
    """接收边缘上报。接受单条 dict 或 {items: [...]}。"""
    data = request.get_json(silent=True) or {}
    items = data.get('items') if isinstance(data, dict) and 'items' in data else [data]
    if not isinstance(items, list):
        return jsonify({'error': 'items must be a list'}), 400

    created_ids = []
    for item in items:
        if not isinstance(item, dict):
            continue
        code = item.get('device_code')
        dev = Device.query.filter_by(device_code=code).first() if code else None
        tr = TalkieReport(
            device_id=dev.id if dev else None,
            device_code=code,
            project_id=dev.project_id if dev else None,
            battery=item.get('battery'),
            lng=item.get('lng'),
            lat=item.get('lat'),
            reported_at=_parse_reported_at(item.get('reported_at')),
            raw=item.get('raw') or item,
        )
        db.session.add(tr)
        db.session.flush()
        created_ids.append(tr.id)

    db.session.commit()

    # ── 位置服务中台 (LOC-A): 调引擎, try/except 不阻塞 ingest 响应 ──
    try:
        from app.positioning import pipeline
        from app.positioning.adapters.talkie_p1 import TalkieP1Adapter
        from flask import current_app
        adapter = TalkieP1Adapter()
        for item in items:
            if not isinstance(item, dict):
                continue
            try:
                obs = adapter.to_observation(item)
                if obs is not None:
                    pipeline.process(obs)
            except Exception as e:
                current_app.logger.warning('positioning pipeline failed for item: %s', e)
    except Exception as e:
        from flask import current_app
        current_app.logger.error('positioning pipeline import failed: %s', e)

    return jsonify({'created': len(created_ids), 'ids': created_ids}), 201


@bp.route('/api/talkie-reports', methods=['GET'])
@login_required
def list_talkie_reports():
    q = TalkieReport.query

    project_id = request.args.get('project_id', type=int)
    if project_id is not None:
        q = q.filter(TalkieReport.project_id == project_id)

    device_id = request.args.get('device_id', type=int)
    if device_id is not None:
        q = q.filter(TalkieReport.device_id == device_id)

    device_code = request.args.get('device_code')
    if device_code:
        q = q.filter(TalkieReport.device_code == device_code)

    page = request.args.get('page', 1, type=int)
    page_size = min(request.args.get('page_size', 20, type=int), 500)

    total = q.count()
    items = (q.order_by(TalkieReport.reported_at.desc().nullslast(), TalkieReport.id.desc())
              .offset((page - 1) * page_size).limit(page_size).all())

    dids = {i.device_id for i in items if i.device_id}
    device_map = {d.id: d for d in Device.query.filter(Device.id.in_(dids)).all()} if dids else {}

    return jsonify({
        'items': [t.to_dict(device_map) for t in items],
        'total': total,
        'page': page,
        'page_size': page_size,
    })


@bp.route('/api/talkie-reports/latest', methods=['GET'])
@login_required
def latest_per_device():
    """每台设备最新一条,用于地图实时位置叠加。"""
    project_id = request.args.get('project_id', type=int)
    from sqlalchemy import func

    sub = db.session.query(
        TalkieReport.device_id,
        func.max(TalkieReport.id).label('max_id'),
    ).filter(TalkieReport.device_id.isnot(None))
    if project_id is not None:
        sub = sub.filter(TalkieReport.project_id == project_id)
    sub = sub.group_by(TalkieReport.device_id).subquery()

    rows = (db.session.query(TalkieReport)
            .join(sub, TalkieReport.id == sub.c.max_id)
            .all())

    dids = {r.device_id for r in rows if r.device_id}
    device_map = {d.id: d for d in Device.query.filter(Device.id.in_(dids)).all()} if dids else {}
    return jsonify({'items': [r.to_dict(device_map) for r in rows]})
