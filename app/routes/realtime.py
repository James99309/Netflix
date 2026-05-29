"""Sprint 3 F (2026-05-12): SSE 实时推送 endpoint.

GET /api/realtime/stream?project_id=X&jwt=<token>
  - text/event-stream 长连接
  - 推送 alarm.new / alarm.update / kpi.refresh / 等业务事件
  - 15s 无消息发 `: ping\\n\\n` 保活
  - 客户端断开 → 自动 unsubscribe

EventSource 不支持自定义 Authorization header → token 走 query string.
flask_jwt_extended 默认 JWT_QUERY_STRING_NAME='jwt'.
"""
from __future__ import annotations

import json
from queue import Empty

from flask import Blueprint, Response, jsonify, request
from flask_jwt_extended import verify_jwt_in_request

from app.services.sse_hub import hub


bp = Blueprint('realtime', __name__)


@bp.route('/api/realtime/stream', methods=['GET'])
def stream():
    # token 走 query string (?jwt=xxx), EventSource 限制
    try:
        verify_jwt_in_request(locations=['headers', 'query_string'])
    except Exception:
        return jsonify({'error': 'unauthorized'}), 401

    project_id = request.args.get('project_id', type=int)
    if not project_id:
        return jsonify({'error': 'project_id required'}), 400

    q = hub.subscribe(project_id)

    def generate():
        # initial ready event
        yield 'event: ready\ndata: ' + json.dumps({'project_id': project_id}) + '\n\n'
        try:
            while True:
                try:
                    msg = q.get(timeout=15)
                    yield 'data: ' + msg + '\n\n'
                except Empty:
                    # 心跳 (comment line, EventSource 不触发 message)
                    yield ': ping\n\n'
        except GeneratorExit:
            # 客户端断开
            pass
        finally:
            hub.unsubscribe(project_id, q)

    resp = Response(generate(), mimetype='text/event-stream')
    resp.headers['Cache-Control'] = 'no-cache'
    resp.headers['X-Accel-Buffering'] = 'no'  # nginx 不缓冲
    resp.headers['Connection'] = 'keep-alive'
    return resp


@bp.route('/api/realtime/_stats', methods=['GET'])
def stats():
    """调试用: 查看当前每个 project 有多少 SSE 订阅者."""
    return jsonify(hub.stats())


# ── RTP 定位分布 (2026-05-29) ──────────────────────────────────────────────

@bp.route('/api/projects/<int:project_id>/positions/presence', methods=['GET'])
def get_project_presence(project_id):
    """当前 overview + 各区域 online_count + 最近 1h series.

    overview / online_count 实时算; series 查 area_presence_snapshots (>= now - 65min).
    """
    from datetime import datetime, timezone, timedelta
    from collections import defaultdict
    from app.models import AreaPresenceSnapshot
    from app.services.presence_calculator import compute_project_presence

    # No auth — consistent with /api/realtime/_stats. RTP frontend doesn't pass token to this endpoint
    # in current architecture (positions service uses api client, but EventSource is the only authed one).
    # If/when this becomes sensitive, add @login_required from app.utils.auth.

    snap = compute_project_presence(project_id)
    counts = snap['area_counts']
    areas_meta = snap['areas_meta']

    # 查最近 65 分钟所有 snapshot
    since = datetime.now(timezone.utc) - timedelta(minutes=65)
    rows = AreaPresenceSnapshot.query.filter(
        AreaPresenceSnapshot.project_id == project_id,
        AreaPresenceSnapshot.ts >= since,
    ).order_by(AreaPresenceSnapshot.ts.asc()).all()

    series_by_area = defaultdict(list)
    for r in rows:
        series_by_area[r.area_id].append({
            'ts': r.ts.isoformat() + 'Z',
            'online': r.online_count,
        })

    areas_out = []
    for meta in areas_meta:
        aid = meta['area_id']
        areas_out.append({
            'area_id': aid,
            'area_name': meta['area_name'],
            'online_count': counts.get(aid, 0),
            'series': series_by_area.get(aid, []),
        })

    return jsonify({
        'ts': datetime.now(timezone.utc).isoformat() + 'Z',
        'overview': snap['overview'],
        'areas': areas_out,
    })
