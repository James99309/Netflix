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
