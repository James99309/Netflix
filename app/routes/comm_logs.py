"""通信日志 — 批量接收(来自边缘) + 查询(前端)。"""
import logging
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt
from sqlalchemy import desc

from app.extensions import db
from app.models import CommLog, DriverTarget, ServiceAccount
from app.utils.auth import login_required, role_required

bp = Blueprint('comm_logs', __name__)
logger = logging.getLogger(__name__)


def _parse_iso(v: str | None):
    if not v:
        return None
    try:
        return datetime.fromisoformat(v.replace('Z', '+00:00'))
    except Exception:
        return None


@bp.route('/api/comm-logs/batch', methods=['POST'])
@role_required('edge_gateway')
def batch_ingest_comm_logs():
    """边缘批量上传本地 comm_log 记录。

    body: {"logs": [{ts, driver_name, device_code, source, target, direction,
                     protocol, endpoint, payload, payload_size,
                     status_code, error}, ...]}
    本端点自身不写 comm_log(避免递归)。
    """
    claims = get_jwt() or {}
    edge_sa_id = claims.get('sub')
    try:
        edge_sa_id = int(edge_sa_id) if edge_sa_id is not None else None
    except Exception:
        edge_sa_id = None

    data = request.get_json(silent=True) or {}
    items = data.get('logs') or []
    if not isinstance(items, list):
        return jsonify({'error': 'logs must be array'}), 400

    # 用平台 now() 统一所有记录的 ts,避免边缘时区/时钟漂移
    # 事件真实发生时间与上报时间最多差一个 upload interval(~20s),可忽略
    now = datetime.now(timezone.utc)

    inserted = 0
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            log = CommLog(
                ts=now,
                edge_sa_id=edge_sa_id,
                driver_name=item.get('driver_name'),
                device_code=item.get('device_code'),
                device_id=item.get('device_id'),
                source=(item.get('source') or '').strip()[:16] or 'unknown',
                target=(item.get('target') or '').strip()[:16] or 'unknown',
                direction=(item.get('direction') or '').strip()[:8] or 'recv',
                protocol=(item.get('protocol') or 'http').strip()[:16],
                endpoint=(item.get('endpoint') or '')[:255] or None,
                payload=item.get('payload'),
                payload_size=item.get('payload_size'),
                status_code=item.get('status_code'),
                error=item.get('error'),
            )
            db.session.add(log)
            inserted += 1
        except Exception as e:
            logger.warning('batch_ingest row failed: %s', e)
            continue

    db.session.commit()
    return jsonify({'inserted': inserted})


@bp.route('/api/edges/<int:sa_id>/targets/<path:driver_name>/comm-logs', methods=['GET'])
@role_required('admin')
def query_comm_logs(sa_id, driver_name):
    """按 (edge_sa_id, driver_name) 查通信日志。

    参数:
      since       ISO8601,默认 10min 前
      limit       默认 500,上限 5000
      source      逗号分隔: device,edge,platform
      target      逗号分隔
      direction   逗号分隔: send,recv
      protocol    udp/http
    返回: {items:[...], total: N}
    """
    sa = ServiceAccount.query.filter_by(id=sa_id, role='edge_gateway',
                                        deleted_at=None).first_or_404()

    since = _parse_iso(request.args.get('since'))
    if since is None:
        since = datetime.now(timezone.utc) - timedelta(minutes=10)

    try:
        limit = max(1, min(int(request.args.get('limit', 500)), 5000))
    except (TypeError, ValueError):
        limit = 500

    q = CommLog.query.filter(
        CommLog.edge_sa_id == sa.id,
        CommLog.ts >= since,
    )
    # driver_name 过滤 — 同时匹配 driver_name 字段 + 驱动相关的所有流量
    # 目前入站 hook 不填 driver_name(边缘→平台),为不丢这些记录也展示它们
    # 策略: 匹配 driver_name=driver_name OR driver_name IS NULL(未识别的边缘活动)
    q = q.filter((CommLog.driver_name == driver_name) | (CommLog.driver_name.is_(None)))

    def _csv(k):
        v = request.args.get(k) or ''
        return [x.strip() for x in v.split(',') if x.strip()]

    src = _csv('source')
    if src:
        q = q.filter(CommLog.source.in_(src))
    tgt = _csv('target')
    if tgt:
        q = q.filter(CommLog.target.in_(tgt))
    direction = _csv('direction')
    if direction:
        q = q.filter(CommLog.direction.in_(direction))
    protocol = _csv('protocol')
    if protocol:
        q = q.filter(CommLog.protocol.in_(protocol))

    rows = q.order_by(desc(CommLog.ts)).limit(limit).all()
    return jsonify({
        'items': [r.to_dict() for r in rows],
        'count': len(rows),
        'since': since.isoformat(),
    })
