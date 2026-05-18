"""通信日志 — 批量接收(来自边缘) + 查询(前端)。"""
import logging
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt
from sqlalchemy import desc

from app.extensions import db
from app.models import CommLog, Device, DriverTarget, ServiceAccount
from app.utils.auth import login_required, role_required
from app.utils.comm_log_hook import normalize_driver_name  # G-026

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

    body: {"logs": [{ts(ISO, 边缘真实事件时刻), client_id(uuid hex, 幂等键),
                     driver_name, device_code, source, target, direction,
                     protocol, endpoint, payload, payload_size,
                     status_code, error}, ...]}
    本端点自身不写 comm_log(避免递归)。

    G-016:
      - 保留边缘真实 ts(老边缘没传则 fallback 平台 now)
      - 接收 client_id (UUID hex, partial UNIQUE 维护)
      - device_id 用 device_code 反查, 不信任 client 字段
      - payload_size 用 len(payload) 校准
      - UNIQUE 约束在 E 阶段加, 届时 batch_ingest 升级用 ON CONFLICT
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

    from sqlalchemy.dialects.postgresql import insert as pg_insert

    server_now = datetime.now(timezone.utc)
    rows = []
    for item in items:
        if not isinstance(item, dict):
            continue
        try:
            ts = _parse_iso(item.get('ts')) or server_now
            client_id = (item.get('client_id') or '').strip()[:32] or None
            dev_code = item.get('device_code')
            device_id = None
            if dev_code:
                dev = (Device.query
                       .filter_by(device_code=dev_code)
                       .filter(Device.deleted_at.is_(None))
                       .first())
                if dev:
                    device_id = dev.id
            payload = item.get('payload')
            if payload:
                payload_size = len(payload.encode('utf-8'))
            else:
                payload_size = item.get('payload_size') or 0

            # 必填字段校验: source / target / direction 缺失则跳过该行
            # (不再用 'unknown' fallback, 避免脏数据掩盖边缘 bug)
            source = (item.get('source') or '').strip()[:16]
            target = (item.get('target') or '').strip()[:16]
            direction = (item.get('direction') or '').strip()[:8]
            if not source or not target or not direction:
                logger.warning('batch_ingest row skipped: missing source/target/direction %r',
                               {'s': source, 't': target, 'd': direction})
                continue

            rows.append({
                'ts': ts,
                'edge_sa_id': edge_sa_id,
                'client_id': client_id,
                # G-026: edge 可能发其本地驱动名 (udp_simulation_near_num) 或 device_type slug;
                # 在平台侧反查 drivers.name 真名, 跟 CommLogPanel 下拉值严格对齐
                'driver_name': normalize_driver_name(item.get('driver_name')),
                'device_code': dev_code,
                'device_id': device_id,
                'source': source,
                'target': target,
                'direction': direction,
                'protocol': (item.get('protocol') or 'http').strip()[:16],
                'endpoint': (item.get('endpoint') or '')[:255] or None,
                'payload': payload,
                'payload_size': payload_size,
                'status_code': item.get('status_code'),
                'error': item.get('error'),
                # G-022: 边缘可送 effective_version_id (若不送则为 None, 不破坏向后兼容)
                'effective_version_id': item.get('effective_version_id'),
            })
        except Exception as e:
            logger.warning('batch_ingest row prep failed: %s', e)
            continue

    if not rows:
        return jsonify({'inserted': 0, 'received': 0})

    # G-016 E 阶段: ON CONFLICT DO NOTHING 配合 partial UNIQUE
    # uq_comm_logs_dedupe (edge_sa_id, client_id) WHERE client_id IS NOT NULL
    # 必须用 index_where 匹配 partial 谓词, PG 才能识别约束
    stmt = pg_insert(CommLog.__table__).values(rows)
    stmt = stmt.on_conflict_do_nothing(
        index_elements=['edge_sa_id', 'client_id'],
        index_where=CommLog.client_id.isnot(None),
    )
    result = db.session.execute(stmt)
    db.session.commit()
    return jsonify({'inserted': result.rowcount, 'received': len(rows)})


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
    # G-026: 重新定义"网关全局"语义 — "网关全部内容" (含所有驱动的所有通信).
    # 单驱动入参可能是 driver_type slug ('channel_machine'/'near_end_machine') 或
    # drivers.name 真名, normalize 之后跟 DB 存的真名严格匹配.
    if driver_name == '__gateway_global__':
        pass
    else:
        real_name = normalize_driver_name(driver_name) or driver_name
        q = q.filter(CommLog.driver_name == real_name)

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
