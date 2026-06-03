"""位置中台 API (spec §8.1). 6 read endpoint + S3-3 SSE stream."""
import json
from datetime import datetime, timezone
from queue import Empty

from flask import Blueprint, Response, jsonify, request
from flask_jwt_extended import decode_token
from sqlalchemy import func

from app.utils.auth import login_required
from app.models import DevicePositionCurrent, DevicePositionTs, Device

bp = Blueprint('positions', __name__)


# ---------------------------------------------------------------------------
# RBAC
# ---------------------------------------------------------------------------
def _check_project_access(pid):
    """RBAC 项目级访问控制。

    真实机制 (app/utils/data_scope.py): 本地单项目部署, `visible_project_ids`
    对任意登录用户返回 None (= 不过滤, 看到唯一项目); 旧多租户过滤已退役,
    操作权限由 RBAC permissions 控制。因此这里:
      - 未登录 / 无效 user → False
      - visible_ids 为 None → 放行 (当前部署的实际路径)
      - 否则 pid 必须在 visible_ids 内
    """
    from app.utils.data_scope import current_user, visible_project_ids
    user = current_user()
    if user is None:
        return False
    vids = visible_project_ids(user)
    if vids is None:
        return True
    return pid in vids


# ---------------------------------------------------------------------------
# serializer
# ---------------------------------------------------------------------------
def _serialize_position(row):
    """device_position_current 行 → 前端 DevicePosition dict."""
    from app.models import Area, Floor
    d = {
        'device_id': row.device_id, 'mode': row.mode,
        'ts': row.ts.isoformat() if row.ts else None,
        'source': row.source, 'accuracy_m': row.accuracy_m, 'is_stale': row.is_stale,
    }
    if row.lng is not None and row.lat is not None:
        d['outdoor'] = {'lng': row.lng, 'lat': row.lat}
    if row.area_id and row.floor_id:
        area = Area.query.get(row.area_id)
        floor = Floor.query.get(row.floor_id)
        beacon = Device.query.get(row.nearest_beacon_id) if row.nearest_beacon_id else None
        d['indoor'] = {
            'area_id': row.area_id, 'area_name': area.name if area else None,
            'floor_id': row.floor_id, 'floor_label': floor.name if floor else None,
            'x': row.indoor_x, 'y': row.indoor_y,
            'nearest_beacon_id': row.nearest_beacon_id,
            'nearest_beacon_name': beacon.name if beacon else None,
            'distance_to_beacon_m': 0.0,
        }
    return d


# ---------------------------------------------------------------------------
# S2-2: GET /api/devices/<did>/position
# ---------------------------------------------------------------------------
@bp.route('/api/devices/<int:did>/position', methods=['GET'])
@login_required
def get_device_position(did):
    row = DevicePositionCurrent.query.get(did)
    if row is None:
        return jsonify({'error': 'no position data'}), 404
    return jsonify(_serialize_position(row))


# ---------------------------------------------------------------------------
# S2-3: GET /api/projects/<pid>/positions/snapshot
# ---------------------------------------------------------------------------
@bp.route('/api/projects/<int:pid>/positions/snapshot', methods=['GET'])
@login_required
def project_snapshot(pid):
    if not _check_project_access(pid):
        return jsonify({'error': 'forbidden'}), 403
    q = DevicePositionCurrent.query.filter_by(project_id=pid)
    area_id = request.args.get('area_id', type=int)
    floor_id = request.args.get('floor_id', type=int)
    mode = request.args.get('mode')
    if area_id is not None:
        q = q.filter_by(area_id=area_id)
    if floor_id is not None:
        q = q.filter_by(floor_id=floor_id)
    if mode:
        q = q.filter_by(mode=mode)
    rows = q.all()
    return jsonify({
        'ts': datetime.now(timezone.utc).isoformat(),
        'items': [_serialize_position(r) for r in rows],
        'total': len(rows),
    })


# ---------------------------------------------------------------------------
# S2-4: GET /api/devices/<did>/trajectory + helpers
# ---------------------------------------------------------------------------
# 位置中台拥有 canonical 轨迹路径 /api/devices/<did>/trajectory (前端
# services/positions/http.js 调用)。旧 devices_bp 同名路由已改名 talkie-trajectory
# (LOC-A), 不再冲突。
@bp.route('/api/devices/<int:did>/trajectory', methods=['GET'])
@login_required
def get_device_trajectory(did):
    start_str = request.args.get('start')
    end_str = request.args.get('end')
    if not start_str or not end_str:
        return jsonify({'error': 'start and end required (ISO datetime)'}), 400
    try:
        start = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
        end = datetime.fromisoformat(end_str.replace('Z', '+00:00'))
    except ValueError:
        return jsonify({'error': 'invalid datetime format'}), 400
    rows = (DevicePositionTs.query
            .filter(DevicePositionTs.device_id == did)
            .filter(DevicePositionTs.ts >= start, DevicePositionTs.ts <= end)
            .order_by(DevicePositionTs.ts.asc()).all())
    return jsonify(_build_trajectory_payload(did, start_str, end_str, rows))


def _build_trajectory_payload(did, start_str, end_str, rows):
    # 补区域/楼层名 (前端回放条 tip + 标签需要真实名称, 否则 fallback '区域'). 按 distinct id 各一次查询.
    from app.models import Area, Floor
    _aids = {r.area_id for r in rows if r.area_id}
    _fids = {r.floor_id for r in rows if r.floor_id}
    _area_names = {a.id: a.name for a in Area.query.with_entities(Area.id, Area.name).filter(Area.id.in_(_aids)).all()} if _aids else {}
    _floor_names = {f.id: f.name for f in Floor.query.with_entities(Floor.id, Floor.name).filter(Floor.id.in_(_fids)).all()} if _fids else {}
    points = []
    for r in rows:
        p = {'ts': r.ts.isoformat(), 'mode': r.mode}
        if r.lng is not None:
            p['outdoor'] = {'lng': r.lng, 'lat': r.lat}
        if r.area_id and r.floor_id:
            p['indoor'] = {'area_id': r.area_id, 'floor_id': r.floor_id,
                           'area_name': _area_names.get(r.area_id),
                           'floor_label': _floor_names.get(r.floor_id),
                           'x': r.indoor_x, 'y': r.indoor_y}
        points.append(p)
    return {'device_id': did, 'start': start_str, 'end': end_str, 'points': points,
            'stats': _compute_trajectory_stats(rows), 'stops': _compute_trajectory_stops(rows)}


def _compute_trajectory_stats(rows):
    import math
    if not rows:
        return {'total_distance_m': 0, 'total_duration_s': 0, 'floor_switches': 0,
                'area_dwell_top': [], 'avg_speed_mps': 0, 'max_speed_mps': 0}
    total_dist = 0.0
    floor_switches = 0
    area_dwell = {}
    for i in range(1, len(rows)):
        prev, curr = rows[i - 1], rows[i]
        dt = (curr.ts - prev.ts).total_seconds()
        if prev.mode == curr.mode == 'indoor' and prev.indoor_x is not None and curr.indoor_x is not None:
            total_dist += math.hypot(curr.indoor_x - prev.indoor_x, curr.indoor_y - prev.indoor_y)
            if prev.floor_id != curr.floor_id:
                floor_switches += 1
        elif prev.mode == curr.mode == 'outdoor' and prev.lng is not None and curr.lng is not None:
            total_dist += _haversine(prev.lng, prev.lat, curr.lng, curr.lat)
        if prev.area_id:
            area_dwell[prev.area_id] = area_dwell.get(prev.area_id, 0) + dt
    duration_s = (rows[-1].ts - rows[0].ts).total_seconds() if len(rows) > 1 else 0
    avg_speed = total_dist / duration_s if duration_s > 0 else 0
    from app.models import Area
    top_dwell = []
    for aid, secs in sorted(area_dwell.items(), key=lambda x: -x[1])[:5]:
        area = Area.query.get(aid)
        top_dwell.append({'area_id': aid, 'area_name': area.name if area else None, 'duration_s': int(secs)})
    return {'total_distance_m': round(total_dist, 2), 'total_duration_s': int(duration_s),
            'floor_switches': floor_switches, 'area_dwell_top': top_dwell,
            'avg_speed_mps': round(avg_speed, 4), 'max_speed_mps': 0}


def _compute_trajectory_stops(rows):
    """停留点检测留 v1+ (简化返空)."""
    return []


def _haversine(lng1, lat1, lng2, lat2):
    import math
    R = 6371000.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng / 2) ** 2
    return 2 * R * math.asin(math.sqrt(a))


# ---------------------------------------------------------------------------
# S2-5: GET /api/projects/<pid>/trajectories/batch
# ---------------------------------------------------------------------------
@bp.route('/api/projects/<int:pid>/trajectories/batch', methods=['GET'])
@login_required
def project_trajectories_batch(pid):
    if not _check_project_access(pid):
        return jsonify({'error': 'forbidden'}), 403
    ids_str = request.args.get('device_ids', '').strip()
    if not ids_str:
        return jsonify({'error': 'device_ids required (comma-separated)'}), 400
    try:
        device_ids = [int(x) for x in ids_str.split(',') if x.strip()]
    except ValueError:
        return jsonify({'error': 'invalid device_ids'}), 400
    start_str = request.args.get('start')
    end_str = request.args.get('end')
    if not start_str or not end_str:
        return jsonify({'error': 'start and end required'}), 400
    try:
        start = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
        end = datetime.fromisoformat(end_str.replace('Z', '+00:00'))
    except ValueError:
        return jsonify({'error': 'invalid datetime format'}), 400
    rows = (DevicePositionTs.query
            .filter(DevicePositionTs.project_id == pid)
            .filter(DevicePositionTs.device_id.in_(device_ids))
            .filter(DevicePositionTs.ts >= start, DevicePositionTs.ts <= end)
            .order_by(DevicePositionTs.device_id, DevicePositionTs.ts.asc()).all())
    by_device = {}
    for r in rows:
        by_device.setdefault(r.device_id, []).append(r)
    result = [_build_trajectory_payload(did, start_str, end_str, by_device.get(did, [])) for did in device_ids]
    return jsonify({'trajectories': result})


# ---------------------------------------------------------------------------
# S2-6: GET /api/projects/<pid>/positions/stats
# ---------------------------------------------------------------------------
@bp.route('/api/projects/<int:pid>/positions/stats', methods=['GET'])
@login_required
def project_stats(pid):
    if not _check_project_access(pid):
        return jsonify({'error': 'forbidden'}), 403
    from app.models import Floor
    base_q = DevicePositionCurrent.query.filter_by(project_id=pid)
    total = base_q.count()
    by_mode = {row[0]: row[1] for row in
               base_q.with_entities(DevicePositionCurrent.mode, func.count()).group_by(DevicePositionCurrent.mode).all()}
    by_floor_rows = (base_q.with_entities(DevicePositionCurrent.floor_id, func.count())
                     .filter(DevicePositionCurrent.floor_id.isnot(None))
                     .group_by(DevicePositionCurrent.floor_id).all())
    floor_map = {f.id: f for f in Floor.query.filter(Floor.id.in_([r[0] for r in by_floor_rows])).all()} if by_floor_rows else {}
    by_floor = [{'floor_id': r[0],
                 'floor_label': floor_map[r[0]].name if r[0] in floor_map else None,
                 'count': r[1]} for r in by_floor_rows]
    # positioning_capability 现已声明在 Device ORM (LOC-A reconcile), 走 ORM join。
    # DevicePositionCurrent 对 devices 有多条 FK (device_id / nearest_beacon_id),
    # 必须显式 select_from + ON 子句消歧。
    from app import db
    cap_rows = (db.session.query(
                    func.coalesce(Device.positioning_capability, 'null'), func.count())
                .select_from(DevicePositionCurrent)
                .join(Device, Device.id == DevicePositionCurrent.device_id)
                .filter(DevicePositionCurrent.project_id == pid)
                .group_by(Device.positioning_capability).all())
    by_cap = {r[0]: r[1] for r in cap_rows}
    return jsonify({'project_id': pid, 'device_count_in_scope': total,
                    'device_by_floor': by_floor, 'device_by_mode': by_mode, 'device_by_capability': by_cap})


# ---------------------------------------------------------------------------
# S2-7: GET /api/projects/<pid>/areas/<aid>/positions/stats (D6)
# ---------------------------------------------------------------------------
@bp.route('/api/projects/<int:pid>/areas/<int:aid>/positions/stats', methods=['GET'])
@login_required
def area_stats(pid, aid):
    if not _check_project_access(pid):
        return jsonify({'error': 'forbidden'}), 403
    from app.models import Area, Floor
    area = Area.query.get(aid)
    if area is None or area.project_id != pid:
        return jsonify({'error': 'area not found in project'}), 404
    base_q = DevicePositionCurrent.query.filter_by(project_id=pid, area_id=aid)
    total = base_q.count()
    by_mode = {row[0]: row[1] for row in
               base_q.with_entities(DevicePositionCurrent.mode, func.count()).group_by(DevicePositionCurrent.mode).all()}
    by_floor_rows = (base_q.with_entities(DevicePositionCurrent.floor_id, func.count())
                     .filter(DevicePositionCurrent.floor_id.isnot(None))
                     .group_by(DevicePositionCurrent.floor_id).all())
    floor_map = {f.id: f for f in Floor.query.filter(Floor.id.in_([r[0] for r in by_floor_rows])).all()} if by_floor_rows else {}
    by_floor = [{'floor_id': r[0],
                 'floor_label': floor_map[r[0]].name if r[0] in floor_map else None,
                 'count': r[1]} for r in by_floor_rows]
    return jsonify({'project_id': pid, 'area_id': aid, 'area_name': area.name,
                    'device_count_in_scope': total, 'device_by_floor': by_floor, 'device_by_mode': by_mode})


# NOTE (2c reconcile, 2026-06-02): GET /api/projects/<pid>/positions/presence 已由
# realtime.py:get_project_presence (RTP, 2026-05-29) 实现并占用该路径 (realtime_bp
# 先于 positions_bp 注册, Werkzeug 用首个匹配规则)。该实现基于人员 active_bindings +
# Device.status (presence_calculator, RTP 业务 source of truth), 返回的 JSON 形状
# (ts/overview/areas[].{area_id,area_name,online_count,series}) 正是前端
# services/positions/http.js getProjectPresence + OverviewPanel.vue 所需, 且 series
# 已接 area_presence_snapshots。故此处不再重复实现, 以免产生不可达的影子路由。


# ---------------------------------------------------------------------------
# S3-3: GET /api/projects/<pid>/positions/stream  (SSE)
# ---------------------------------------------------------------------------
# EventSource 不能带 Authorization header → token 走 query (?token=)。
# 前端 services/positions/http.js streamPositions() 用 EventSource +
# addEventListener('position_update'/'position_lost') + JSON.parse(ev.data),
# 所以 SSE `data:` 行必须是 payload['data'] 的 JSON ({ts,items} / {ts,device_id,last_known})。
#
# project channel 是共享的 (alarms 也往这个 channel publish), 这里只转发
# position_update / position_lost, 其它事件类型丢弃。hub 入队的是 JSON 字符串
# {"type","data","ts"} (见 sse_hub.publish), 故先 json.loads 取 type 过滤。
_POSITION_EVENTS = {'position_update', 'position_lost'}


@bp.route('/api/projects/<int:pid>/positions/stream', methods=['GET'])
def stream_positions(pid):
    """SSE: 1Hz position_update / position_lost. 手动 decode_token (EventSource 无 header)。"""
    token = (request.args.get('token') or '').strip()
    if not token:
        return jsonify({'error': 'token required (query param)'}), 401
    try:
        decode_token(token)
    except Exception:
        return jsonify({'error': 'invalid token'}), 401

    from app.services.sse_hub import hub
    q = hub.subscribe(pid)

    def generate():
        yield 'event: hello\ndata: {}\n\n'
        try:
            while True:
                try:
                    msg = q.get(timeout=15.0)
                except Empty:
                    yield ': keepalive\n\n'
                    continue
                # hub 入队 JSON 字符串 {"type","data","ts"}
                try:
                    payload = json.loads(msg) if isinstance(msg, str) else msg
                except (ValueError, TypeError):
                    continue
                evt_type = payload.get('type')
                if evt_type not in _POSITION_EVENTS:
                    continue  # 共享 channel: 丢弃非定位事件 (e.g. alarm.new)
                data = payload.get('data', {})
                yield f'event: {evt_type}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n'
        except GeneratorExit:
            pass
        finally:
            hub.unsubscribe(pid, q)

    resp = Response(generate(), mimetype='text/event-stream')
    resp.headers['Cache-Control'] = 'no-cache'
    resp.headers['X-Accel-Buffering'] = 'no'
    resp.headers['Connection'] = 'keep-alive'
    return resp
