"""GET /api/telemetry/stream — 1Hz SSE 推送 (Sprint S4-2, 2026-05-23).

设备中心 / 实时看板用. 单 SSE 连接订阅一组 (device, param) 对.

Query:
  subs=<device_id>:<param_code>,<device_id>:<param_code>,...  (最多 64 对)
  token=<JWT>  (浏览器 EventSource 不支持自定义 Authorization header)

帧格式 (event-stream):
  event: hello\ndata: {}\n\n
  event: tick\ndata: {"ts": <ms>, "values": [{"d":12,"m":"X","v":1.5,"color":"green","stale":false}, ...]}\n\n
  : keepalive\n\n  (>=15s 无数据时)

行为:
  1. 解析 subs (跳过格式错的, 最多 64 对)
  2. 验证 JWT 签名 (decode_token), 不严格校验 user_id (订阅集已是后端可见数据)
  3. 对每个 unique device_id, 调 _metrics_for_device(dev) 取一次 metric list,
     组装 metas_by_key = {(d, m): meta_dict}; 失败/缺 param 则降级用空 dict
  4. 调 broadcaster.stream(subs, metas_by_key) 返回 chunk generator
  5. Response mimetype=text/event-stream + headers 'Cache-Control: no-cache' + 'X-Accel-Buffering: no'
"""
from __future__ import annotations
from flask import Blueprint, Response, jsonify, request, stream_with_context
from flask_jwt_extended import decode_token

from app.models.device import Device
from app.services.telemetry_broadcaster import get_broadcaster
from app.routes.telemetry import _metrics_for_device


bp = Blueprint('telemetry_stream', __name__)

MAX_SUBS = 64


def _parse_subs(s: str):
    out = []
    for part in (s or '').split(','):
        part = part.strip()
        if not part or ':' not in part:
            continue
        d_str, m_str = part.split(':', 1)
        try:
            d = int(d_str)
            m = m_str.strip()[:64]
            if m:
                out.append((d, m))
        except ValueError:
            continue
        if len(out) >= MAX_SUBS:
            break
    return out


@bp.route('/api/telemetry/stream', methods=['GET'])
def stream():
    token = request.args.get('token', '').strip()
    if not token:
        return jsonify({'error': 'token required (query param)'}), 401
    try:
        decode_token(token)
    except Exception:
        return jsonify({'error': 'invalid token'}), 401

    subs = _parse_subs(request.args.get('subs', ''))
    if not subs:
        return jsonify({'error': 'subs required (format: dev:param,dev:param,...)'}), 400

    # 拉每个 unique device 的 metric list 一次, 组装 metas_by_key
    metas_by_key = {}
    device_ids = set(d for (d, _m) in subs)
    for did in device_ids:
        dev = Device.query.filter_by(id=did).filter(Device.deleted_at.is_(None)).first()
        if not dev:
            continue
        try:
            metric_list = _metrics_for_device(dev)
            for m in metric_list:
                metas_by_key[(did, m['param_code'])] = m
        except Exception:
            pass

    def gen():
        yield from get_broadcaster().stream(subs, metas_by_key)

    return Response(stream_with_context(gen()), mimetype='text/event-stream', headers={
        'Cache-Control': 'no-cache',
        'X-Accel-Buffering': 'no',
        'Connection': 'keep-alive',
    })
