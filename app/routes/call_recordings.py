"""通话录音业务模块 (Sprint 0 — 2026-05-20).

URL prefix: /api/recordings (与老 recordings_bp 一致, 前端无感切换)
鉴权: 统一 permission_required (recording:view / recording:download / recording:delete)
时区: DB naive UTC; 入站把驱动报的本地时间(Asia/Shanghai)转 UTC; 出站 ISO 让前端 formatDate 转

实现 plan §C.1~C.6 + C.5.1 + C.10。
C.7 (流式播放) / C.8 (下载) / C.9 (网关上传) 留 Sprint 1。
"""
import os
from datetime import datetime, timedelta, timezone
from urllib.parse import quote as urlquote
from uuid import uuid4

from flask import Blueprint, abort, current_app, jsonify, request, send_file
from sqlalchemy import and_, case, func, or_
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import Device, Personnel
from app.models.recording import Recording
from app.utils.auth import login_required, permission_required, role_required
from app.utils.comm_log_hook import log_edge_inbound
from app.utils.data_scope import apply_project_scope
from app.utils.timezone_helper import (
    project_tz,
    project_now,
    today_range_utc,
)


def _uploads_root() -> str:
    """uploads 根目录 (/app/uploads), 来自 config.BASE_DIR + 'uploads'."""
    base = current_app.config.get('UPLOAD_ROOT')
    if base:
        return base
    return os.path.normpath(os.path.join(current_app.root_path, '..', 'uploads'))


def _abs_file_path(rec: Recording) -> str | None:
    """从 file_path (相对 uploads/) 拼绝对路径; 防御目录穿越。"""
    if not rec.file_path:
        return None
    root = _uploads_root()
    abs_path = os.path.normpath(os.path.join(root, rec.file_path))
    # 防穿越: 必须在 root 下
    if not abs_path.startswith(os.path.normpath(root) + os.sep):
        return None
    return abs_path

bp = Blueprint('call_recordings', __name__)


# ─────────────────────────────────────────────────────────
# 内部辅助
# ─────────────────────────────────────────────────────────

def _parse_date_param(s, end_of_day=False):
    """'2026-05-20' 或 ISO datetime 解析成项目时区 aware datetime, 再转 UTC naive。

    end_of_day=True 时单日字符串按 23:59:59.999 落界(用于 date_to 闭区间→UTC 后用 <=)
    """
    if not s:
        return None
    try:
        if 'T' in s or ' ' in s:
            dt = datetime.fromisoformat(s.replace('Z', '+00:00').replace(' ', 'T'))
        else:
            dt = datetime.fromisoformat(s + ('T23:59:59.999' if end_of_day else 'T00:00:00'))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=project_tz())
    return dt.astimezone(timezone.utc).replace(tzinfo=None)


def _base_query(args, *, soft_delete=True, enforce_min_duration=False):
    """构造基础 Recording 查询: 软删除 + project_id + system_id + 日期范围 + min_duration。

    enforce_min_duration=True (数据分析路由用): 即使 args 没传 min_duration, 也强制 ≥1
    过滤 0s. 列表路由不传, 让 hideZeroDuration toggle 控制.
    """
    q = Recording.query
    if soft_delete:
        q = q.filter(Recording.deleted_at.is_(None))

    project_id = args.get('project_id', type=int)
    if project_id is not None:
        q = q.filter(Recording.project_id == project_id)
    q = apply_project_scope(q, Recording.project_id)

    # Sprint G (2026-05-21): system_id 过滤 (跨系统区分通话)
    system_id = args.get('system_id', type=int)
    if system_id is not None:
        q = q.filter(Recording.system_id == system_id)

    df = _parse_date_param(args.get('date_from'))
    dt = _parse_date_param(args.get('date_to'), end_of_day=True)
    if df is not None:
        q = q.filter(Recording.start_time >= df)
    if dt is not None:
        q = q.filter(Recording.start_time <= dt)

    md = args.get('min_duration', type=int)
    if md is None and enforce_min_duration:
        md = 1
    if md is not None and md > 0:
        q = q.filter(and_(Recording.duration.isnot(None), Recording.duration >= md))

    return q


def _build_device_map(items):
    ids = {i.device_id for i in items if i.device_id}
    return {d.id: d for d in Device.query.filter(Device.id.in_(ids)).all()} if ids else {}


def _build_personnel_map(items):
    ids = {i.personnel_id for i in items if i.personnel_id}
    return {p.id: p for p in Personnel.query.filter(Personnel.id.in_(ids)).all()} if ids else {}


# Sprint C (2026-05-21): 4 个补充 batch map, 避免 to_dict 单点 N+1 查
def _build_dept_map(personnel_iter):
    from app.models.org import Department
    ids = {p.department_id for p in personnel_iter if p and p.department_id}
    return {d.id: d for d in Department.query.filter(Department.id.in_(ids)).all()} if ids else {}


def _build_channel_machine_map(items):
    ids = {i.channel_machine_id for i in items if getattr(i, 'channel_machine_id', None)}
    return {d.id: d for d in Device.query.filter(Device.id.in_(ids)).all()} if ids else {}


def _build_receiver_resolved_map(items):
    """被叫方解析: receiver_talkie_id → {device_id/device_name/personnel_id/personnel_name/department}.

    单次扫: talkie_id 集合 → Device 批量 → DeviceBinding 批量 → Personnel + Department 批量.
    """
    from app.models.device import DeviceBinding
    from app.models.org import Department
    tids = {i.receiver_talkie_id for i in items if getattr(i, 'receiver_talkie_id', None) is not None}
    if not tids:
        return {}
    devs = Device.query.filter(Device.talkie_id.in_(tids), Device.deleted_at.is_(None)).all()
    devs_by_tid = {d.talkie_id: d for d in devs}
    dev_ids = [d.id for d in devs]
    bindings = (DeviceBinding.query
                .filter(DeviceBinding.device_id.in_(dev_ids), DeviceBinding.unbound_at.is_(None))
                .all()) if dev_ids else []
    bindings_by_dev = {b.device_id: b for b in bindings}
    pids = [b.personnel_id for b in bindings]
    persons = Personnel.query.filter(Personnel.id.in_(pids)).all() if pids else []
    persons_by_id = {p.id: p for p in persons}
    dept_ids = [p.department_id for p in persons if p.department_id]
    depts = Department.query.filter(Department.id.in_(dept_ids)).all() if dept_ids else []
    depts_by_id = {d.id: d for d in depts}

    out = {}
    for tid in tids:
        dev = devs_by_tid.get(tid)
        if not dev:
            out[tid] = {'device_id': None, 'device_name': None,
                        'personnel_id': None, 'personnel_name': None, 'department': None}
            continue
        binding = bindings_by_dev.get(dev.id)
        person = persons_by_id.get(binding.personnel_id) if binding else None
        dept = depts_by_id.get(person.department_id) if person and person.department_id else None
        out[tid] = {
            'device_id': dev.id,
            'device_name': dev.name,
            'personnel_id': person.id if person else None,
            'personnel_name': person.name if person else None,
            'department': dept.name if dept else None,
        }
    return out


def _build_freq_map(items):
    """信道机的发射频率 (V_SXPL, MHz string) 批量查.

    Sprint D-fix (2026-05-21): 频率参数 V_SXPL/V_XXPL 配在信道机 device 上,
    不在对讲机上 — 通话经过的信道机决定频段. 用 channel_machine_id 查.

    返回 {channel_machine_id: freq_str}.
    """
    from app.models.device_param_value import DeviceParamValue
    ch_ids = {i.channel_machine_id for i in items if i.channel_machine_id}
    if not ch_ids:
        return {}
    rows = (DeviceParamValue.query
            .filter(DeviceParamValue.device_id.in_(ch_ids),
                    DeviceParamValue.param_code == 'V_SXPL')
            .all())
    return {r.device_id: r.value for r in rows if r.value}


# ─────────────────────────────────────────────────────────
# C.1 GET /api/recordings — 列表
# ─────────────────────────────────────────────────────────

@bp.route('/api/recordings', methods=['GET'])
@login_required
@permission_required('recording:view')
def list_recordings():
    q = _base_query(request.args)

    # Sprint E (2026-05-21): 优先用 call_kind enum 派生 SQL filter,
    # raw call_type int 保留兼容 (内部排错用)
    call_kind = request.args.get('call_kind')
    if call_kind == 'broadcast':
        q = q.filter(Recording.receiver_talkie_id == Recording.BROADCAST_RECEIVER_ID)
    elif call_kind == 'private':
        q = q.filter(Recording.call_type == 3)
    elif call_kind == 'group':
        q = q.filter(Recording.call_type == 0,
                     (Recording.receiver_talkie_id.is_(None)) |
                     (Recording.receiver_talkie_id != Recording.BROADCAST_RECEIVER_ID))
    else:
        call_type = request.args.get('call_type', type=int)
        if call_type is not None:
            q = q.filter(Recording.call_type == call_type)

    device_id = request.args.get('device_id', type=int)
    if device_id is not None:
        q = q.filter(Recording.device_id == device_id)

    personnel_id = request.args.get('personnel_id', type=int)
    if personnel_id is not None:
        q = q.filter(Recording.personnel_id == personnel_id)

    keyword = (request.args.get('keyword') or '').strip()
    if keyword:
        like = f'%{keyword}%'
        q = q.filter(or_(
            Recording.original_name.ilike(like),
            Recording.tag.ilike(like),
            Recording.device_code.ilike(like),
        ))

    sort = request.args.get('sort', 'start_time:desc')
    if sort == 'start_time:asc':
        q = q.order_by(Recording.start_time.asc().nullsfirst(), Recording.created_at.asc())
    elif sort == 'duration:desc':
        q = q.order_by(Recording.duration.desc().nullslast(), Recording.start_time.desc().nullslast())
    elif sort == 'duration:asc':
        q = q.order_by(Recording.duration.asc().nullsfirst(), Recording.start_time.desc().nullslast())
    else:
        q = q.order_by(Recording.start_time.desc().nullslast(), Recording.created_at.desc())

    page = max(1, request.args.get('page', 1, type=int))
    page_size = min(200, max(1, request.args.get('page_size', 20, type=int)))
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()

    dev_map = _build_device_map(items)
    p_map = _build_personnel_map(items)
    # Sprint C: 4 个补充映射 (部门/信道机/被叫解析/主呼频率)
    dept_map = _build_dept_map(p_map.values())
    chm_map = _build_channel_machine_map(items)
    receiver_map = _build_receiver_resolved_map(items)
    freq_map = _build_freq_map(items)

    return jsonify({
        'items': [r.to_dict(device_map=dev_map, personnel_map=p_map,
                            dept_map=dept_map, channel_machine_map=chm_map,
                            receiver_resolved_map=receiver_map, freq_map=freq_map)
                  for r in items],
        'total': total,
        'page': page,
        'page_size': page_size,
    })


# ─────────────────────────────────────────────────────────
# C.2 GET /api/recordings/<id> — 详情
# ─────────────────────────────────────────────────────────

@bp.route('/api/recordings/<int:rid>', methods=['GET'])
@login_required
@permission_required('recording:view')
def get_recording(rid):
    rec = Recording.query.filter(
        Recording.id == rid, Recording.deleted_at.is_(None),
    ).first_or_404()
    dev_map = {rec.device_id: Device.query.get(rec.device_id)} if rec.device_id else {}
    p_map = {rec.personnel_id: Personnel.query.get(rec.personnel_id)} if rec.personnel_id else {}
    dev_map = {k: v for k, v in dev_map.items() if v}
    p_map = {k: v for k, v in p_map.items() if v}
    # Sprint C: 单点详情也走同一组 helper, 单元素 list 即可
    dept_map = _build_dept_map(p_map.values())
    chm_map = _build_channel_machine_map([rec])
    receiver_map = _build_receiver_resolved_map([rec])
    freq_map = _build_freq_map([rec])
    return jsonify(rec.to_dict(device_map=dev_map, personnel_map=p_map,
                               dept_map=dept_map, channel_machine_map=chm_map,
                               receiver_resolved_map=receiver_map, freq_map=freq_map))


# ─────────────────────────────────────────────────────────
# C.3 GET /api/recordings/stats — 概览
# ─────────────────────────────────────────────────────────

@bp.route('/api/recordings/stats', methods=['GET'])
@login_required
@permission_required('recording:view')
def recordings_stats():
    args = request.args
    # 默认: 今日 00:00 → 现在 (本地时区), 转 UTC
    if not args.get('date_from') and not args.get('date_to'):
        df_utc, dt_utc = today_range_utc()
        df_utc = df_utc.replace(tzinfo=None)
        # end 用 "现在" UTC naive (而不是次日 0 点), 让"今日通话"实时滚动
        dt_utc = datetime.now(timezone.utc).replace(tzinfo=None)
    else:
        df_utc = _parse_date_param(args.get('date_from'))
        dt_utc = _parse_date_param(args.get('date_to'), end_of_day=True)

    q = Recording.query.filter(Recording.deleted_at.is_(None))
    project_id = args.get('project_id', type=int)
    if project_id is not None:
        q = q.filter(Recording.project_id == project_id)
    q = apply_project_scope(q, Recording.project_id)
    # Sprint G (2026-05-21): system_id 过滤
    system_id = args.get('system_id', type=int)
    if system_id is not None:
        q = q.filter(Recording.system_id == system_id)
    if df_utc is not None:
        q = q.filter(Recording.start_time >= df_utc)
    if dt_utc is not None:
        q = q.filter(Recording.start_time <= dt_utc)

    # Sprint G (2026-05-21): 数据分析默认排除 0s 通话 (信道机短按等无效记录),
    # 客户端若显式传 min_duration=0 也按 1 强制 (避免污染统计)
    md = args.get('min_duration', type=int)
    if md is None or md < 1:
        md = 1
    q = q.filter(and_(Recording.duration.isnot(None), Recording.duration >= md))

    # Sprint G (2026-05-21): 单次扫描算 3 个指标 (0s 已在 base 过滤掉)
    row = q.with_entities(
        func.count(Recording.id),
        func.coalesce(func.sum(Recording.duration), 0),
        func.count(func.distinct(Recording.device_id)),
    ).one()
    count, duration_sec, active_devices = row
    count = int(count or 0)
    duration_sec = int(duration_sec or 0)
    avg_duration_sec = (duration_sec / count) if count else 0.0

    return jsonify({
        'range': {
            'date_from': df_utc.isoformat() if df_utc else None,
            'date_to': dt_utc.isoformat() if dt_utc else None,
        },
        'count': count,
        'duration_sec': duration_sec,
        'active_devices': int(active_devices or 0),
        'avg_duration_sec': avg_duration_sec,
        # Sprint G: effective_* 字段在 0s 全局过滤后等价 count, 保留兼容前端老 build
        'effective_count': count,
        'effective_ratio': 1.0 if count else 0.0,
    })


# ─────────────────────────────────────────────────────────
# C.4 GET /api/recordings/trend — 趋势
# ─────────────────────────────────────────────────────────

@bp.route('/api/recordings/trend', methods=['GET'])
@login_required
@permission_required('recording:view')
def recordings_trend():
    args = request.args
    granularity = args.get('granularity', 'day')
    if granularity not in ('day', 'week', 'month'):
        granularity = 'day'

    df_utc = _parse_date_param(args.get('date_from'))
    dt_utc = _parse_date_param(args.get('date_to'), end_of_day=True)
    # 默认: 近 30 天 (按项目时区算)
    if df_utc is None or dt_utc is None:
        end_local = project_now().replace(hour=23, minute=59, second=59, microsecond=999999)
        start_local = (end_local - timedelta(days=29)).replace(hour=0, minute=0, second=0, microsecond=0)
        df_utc = start_local.astimezone(timezone.utc).replace(tzinfo=None)
        dt_utc = end_local.astimezone(timezone.utc).replace(tzinfo=None)

    q = Recording.query.filter(
        Recording.deleted_at.is_(None),
        Recording.start_time.isnot(None),
        Recording.start_time >= df_utc,
        Recording.start_time <= dt_utc,
    )
    project_id = args.get('project_id', type=int)
    if project_id is not None:
        q = q.filter(Recording.project_id == project_id)
    q = apply_project_scope(q, Recording.project_id)
    # Sprint G (2026-05-21): system_id 过滤
    system_id = args.get('system_id', type=int)
    if system_id is not None:
        q = q.filter(Recording.system_id == system_id)

    # Sprint G: 趋势默认排除 0s 通话
    md = args.get('min_duration', type=int)
    if md is None or md < 1:
        md = 1
    q = q.filter(and_(Recording.duration.isnot(None), Recording.duration >= md))

    # 拉全量行再 Python 端按项目时区分桶 (仿 alarms.py:259-289 模式)
    rows = q.with_entities(Recording.start_time, Recording.duration).all()

    # 桶 key 格式: day='YYYY-MM-DD' / week='YYYY-Www' / month='YYYY-MM'
    def bucket_key(start_utc_naive: datetime) -> str:
        local = start_utc_naive.replace(tzinfo=timezone.utc).astimezone(project_tz())
        if granularity == 'day':
            return local.strftime('%Y-%m-%d')
        if granularity == 'week':
            iso = local.isocalendar()
            return f'{iso[0]}-W{iso[1]:02d}'
        return local.strftime('%Y-%m')

    bucket_map: dict[str, dict] = {}
    for st, dur in rows:
        if st is None:
            continue
        k = bucket_key(st)
        b = bucket_map.setdefault(k, {'count': 0, 'duration_sec': 0})
        b['count'] += 1
        b['duration_sec'] += int(dur or 0)

    buckets = [{'bucket': k, 'count': v['count'], 'duration_sec': v['duration_sec']}
               for k, v in sorted(bucket_map.items())]

    return jsonify({
        'granularity': granularity,
        'range': {
            'date_from': df_utc.isoformat(),
            'date_to': dt_utc.isoformat(),
        },
        'buckets': buckets,
    })


# ─────────────────────────────────────────────────────────
# C.5 GET /api/recordings/distribution — 类型分布
# ─────────────────────────────────────────────────────────

@bp.route('/api/recordings/distribution', methods=['GET'])
@login_required
@permission_required('recording:view')
def recordings_distribution():
    # Sprint G (2026-05-21): 数据分析全局排除 0s
    # Sprint G-fix: 按派生 call_kind 分组 (broadcast/private/group), 与列表口径一致.
    #   原按 raw call_type 分组会把 全呼+组呼 合并 (都是 call_type=0), 又把 call_type=3
    #   错标"未知", 导致分布饼跟列表对不上.
    q = _base_query(request.args, enforce_min_duration=True)
    kind_expr = case(
        (Recording.receiver_talkie_id == Recording.BROADCAST_RECEIVER_ID, 'broadcast'),
        (Recording.call_type == 3, 'private'),
        (Recording.call_type == 0, 'group'),
        else_='unknown',
    ).label('kind')
    rows = q.with_entities(kind_expr, func.count(Recording.id)) \
        .group_by(kind_expr).all()
    KIND_LABEL = {'broadcast': '全呼', 'private': '私呼', 'group': '组呼', 'unknown': '未知'}
    KIND_ORDER = {'broadcast': 0, 'private': 1, 'group': 2, 'unknown': 3}
    total = sum(int(n) for _, n in rows)
    items = []
    for kind, n in rows:
        items.append({
            'call_kind': kind,
            'label': KIND_LABEL.get(kind, '未知'),
            'count': int(n),
            'ratio': (int(n) / total) if total else 0.0,
        })
    items.sort(key=lambda x: KIND_ORDER.get(x['call_kind'], 99))
    return jsonify({'items': items, 'total': total})


# ─────────────────────────────────────────────────────────
# C.5.1 GET /api/recordings/duration-buckets — 时长分布 (7 档)
# ─────────────────────────────────────────────────────────

# Sprint G (2026-05-21): 0s 不算有效通话, 时长分布从 7 档 (含0s) 改为 6 档, ≤5s 起步
DURATION_BUCKETS = [
    ('b1', '≤5s',    lambda d: and_(d >= 1, d <= 5)),
    ('b2', '6-15s',  lambda d: and_(d >= 6, d <= 15)),
    ('b3', '16-30s', lambda d: and_(d >= 16, d <= 30)),
    ('b4', '31-45s', lambda d: and_(d >= 31, d <= 45)),
    ('b5', '46-60s', lambda d: and_(d >= 46, d <= 60)),
    ('b6', '>60s',   lambda d: d > 60),
]


@bp.route('/api/recordings/duration-buckets', methods=['GET'])
@login_required
@permission_required('recording:view')
def recordings_duration_buckets():
    # Sprint G (2026-05-21): 数据分析全局排除 0s, 时长分布也走相同口径 (不再单独保留 0s 桶)
    q_base = _base_query(request.args, enforce_min_duration=True)

    # 单次扫描 6 个 CASE 聚合
    d = Recording.duration
    sums = q_base.with_entities(
        func.sum(case((and_(d >= 1, d <= 5), 1), else_=0)),
        func.sum(case((and_(d >= 6, d <= 15), 1), else_=0)),
        func.sum(case((and_(d >= 16, d <= 30), 1), else_=0)),
        func.sum(case((and_(d >= 31, d <= 45), 1), else_=0)),
        func.sum(case((and_(d >= 46, d <= 60), 1), else_=0)),
        func.sum(case((d > 60, 1), else_=0)),
    ).one()
    counts = [int(x or 0) for x in sums]
    total = sum(counts)
    bucket_results = [
        {'key': key, 'label': label, 'count': cnt,
         'ratio': (cnt / total) if total else 0.0}
        for (key, label, _), cnt in zip(DURATION_BUCKETS, counts)
    ]

    df_utc = _parse_date_param(request.args.get('date_from'))
    dt_utc = _parse_date_param(request.args.get('date_to'), end_of_day=True)
    return jsonify({
        'range': {
            'date_from': df_utc.isoformat() if df_utc else None,
            'date_to': dt_utc.isoformat() if dt_utc else None,
        },
        'buckets': bucket_results,
        'total': total,
    })


# ─────────────────────────────────────────────────────────
# C.6 GET /api/recordings/top — TOP N
# ─────────────────────────────────────────────────────────

@bp.route('/api/recordings/top', methods=['GET'])
@login_required
@permission_required('recording:view')
def recordings_top():
    dim = request.args.get('dim', 'device')
    if dim not in ('device', 'personnel'):
        dim = 'device'
    metric = request.args.get('metric', 'count')
    if metric not in ('count', 'duration'):
        metric = 'count'
    limit = min(50, max(1, request.args.get('limit', 10, type=int)))

    # Sprint G (2026-05-21): 数据分析全局排除 0s
    q = _base_query(request.args, enforce_min_duration=True)

    if dim == 'device':
        col = Recording.device_id
    else:
        col = Recording.personnel_id
    q = q.filter(col.isnot(None))

    metric_expr = func.coalesce(func.sum(Recording.duration), 0) if metric == 'duration' \
        else func.count(Recording.id)
    rows = q.with_entities(
        col,
        func.count(Recording.id),
        func.coalesce(func.sum(Recording.duration), 0),
    ).group_by(col).order_by(metric_expr.desc()).limit(limit).all()

    if not rows:
        return jsonify({'dim': dim, 'metric': metric, 'items': []})

    ids = [r[0] for r in rows]
    if dim == 'device':
        name_map = {d.id: (d.name, d.device_code) for d in Device.query.filter(Device.id.in_(ids)).all()}
    else:
        name_map = {p.id: (p.name, None) for p in Personnel.query.filter(Personnel.id.in_(ids)).all()}

    items = []
    for _id, cnt, dur in rows:
        name, code = name_map.get(_id, (None, None))
        items.append({
            'id': _id,
            'name': name,
            'code': code,
            'value': int(cnt) if metric == 'count' else int(dur),
            'count': int(cnt),
            'duration_sec': int(dur),
        })

    return jsonify({'dim': dim, 'metric': metric, 'items': items})


# ─────────────────────────────────────────────────────────
# C.7 GET /api/recordings/<id>/file — 流式播放 (Range)
# ─────────────────────────────────────────────────────────

@bp.route('/api/recordings/<int:rid>/file', methods=['GET'])
@login_required
@permission_required('recording:view')
def stream_recording(rid):
    rec = Recording.query.filter(
        Recording.id == rid, Recording.deleted_at.is_(None),
    ).first_or_404()
    abs_path = _abs_file_path(rec)
    if not abs_path or not os.path.isfile(abs_path):
        return jsonify({'error': '文件不存在或尚未上行'}), 404
    # conditional=True 让 Flask 自动处理 Range / If-Modified-Since
    return send_file(
        abs_path,
        mimetype=rec.mime_type or 'audio/mpeg',
        conditional=True,
        max_age=0,
    )


# ─────────────────────────────────────────────────────────
# C.8 GET /api/recordings/<id>/download — 强制下载
# ─────────────────────────────────────────────────────────

@bp.route('/api/recordings/<int:rid>/download', methods=['GET'])
@login_required
@permission_required('recording:download')
def download_recording(rid):
    rec = Recording.query.filter(
        Recording.id == rid, Recording.deleted_at.is_(None),
    ).first_or_404()
    abs_path = _abs_file_path(rec)
    if not abs_path or not os.path.isfile(abs_path):
        return jsonify({'error': '文件不存在或尚未上行'}), 404
    filename = rec.original_name or os.path.basename(abs_path)
    resp = send_file(
        abs_path,
        mimetype=rec.mime_type or 'audio/mpeg',
        as_attachment=True,
        download_name=filename,
        conditional=True,
        max_age=0,
    )
    # 兼容包含中文/特殊字符的文件名 (RFC 5987)
    resp.headers['Content-Disposition'] = (
        f"attachment; filename=\"{filename}\"; filename*=UTF-8''{urlquote(filename)}"
    )
    return resp


# ─────────────────────────────────────────────────────────
# C.9 POST /api/recordings — 边缘网关 multipart 上传 mp3 + meta
# ─────────────────────────────────────────────────────────

def _parse_inbound_dt(s):
    """驱动 '2026-05-21 01:01:19' 当作 naive UTC (与 gateway 端一致, 兼容 ISO)."""
    if not s:
        return None
    try:
        s = str(s).strip().replace('Z', '+00:00')
        if 'T' not in s and ' ' in s:
            s = s.replace(' ', 'T', 1)
        dt = datetime.fromisoformat(s)
    except (ValueError, TypeError):
        return None
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def _safe_int(v):
    if v is None or v == '':
        return None
    try:
        return int(float(v))
    except (ValueError, TypeError):
        return None


@bp.route('/api/recordings', methods=['POST'])
@role_required('admin', 'service', 'fire', 'operator', 'edge_gateway')
@log_edge_inbound
def upload_recording():
    """边缘网关 multipart 上传: file=<mp3>, form=device_code/call_type/duration/start_time/over_time/channel_machine_code.

    落盘 uploads/recordings/{project_id}/YYYY/MM/DD/{uuid4}.mp3, 入库 recordings 行,
    返回 {id, file_path}。
    """
    if 'file' not in request.files:
        return jsonify({'error': 'file is required'}), 400
    f = request.files['file']
    if not f.filename:
        return jsonify({'error': 'empty filename'}), 400

    device_code = (request.form.get('device_code')
                   or request.form.get('devCode')
                   or request.form.get('code'))
    channel_machine_code = (request.form.get('channel_machine_code')
                            or request.form.get('channelMachineCode'))

    # Sprint C (2026-05-21): 驱动协议透传字段
    speaker_id_hex = (request.form.get('speaker_id_hex')
                      or request.form.get('speakerId'))
    receiver_id_hex = (request.form.get('receiver_id_hex')
                       or request.form.get('receiverId'))
    communication_timeslot = _safe_int(
        request.form.get('communication_timeslot')
        or request.form.get('communicationTimeSlot')
    )

    def _hex_to_int(h):
        if not h:
            return None
        try:
            return int(str(h).strip(), 16)
        except (ValueError, TypeError):
            return None

    speaker_talkie_id = _hex_to_int(speaker_id_hex)
    receiver_talkie_id = _hex_to_int(receiver_id_hex)

    # 主呼方设备: 优先 talkie_id (驱动协议主键), device_code 仅 fallback (历史/远古链路)
    dev = None
    if speaker_talkie_id is not None:
        dev = Device.query.filter_by(
            talkie_id=speaker_talkie_id, deleted_at=None
        ).first()
    if dev is None and device_code:
        dev = Device.query.filter_by(device_code=device_code, deleted_at=None).first()
    project_id = dev.project_id if dev else None
    device_id = dev.id if dev else None

    # 信道机 FK 解析: channel_machine_code → Device.device_code → channel_machine_id
    channel_machine_id = None
    cm_dev = None
    if channel_machine_code:
        cm_dev = Device.query.filter_by(
            device_code=channel_machine_code, deleted_at=None
        ).first()
        if cm_dev:
            channel_machine_id = cm_dev.id

    # B: device_code/talkie_id 都查不到时用信道机 project_id 兜底
    if project_id is None and cm_dev is not None:
        project_id = cm_dev.project_id

    # Sprint G (2026-05-21): 录音 system_id 主链 = 信道机.system_id;
    # 主呼对讲机.system_id 仅作 fallback. 信道机可靠性更高 (驱动每条必带),
    # 对讲机有 device_id 落 NULL 风险.
    system_id = None
    if cm_dev is not None:
        system_id = cm_dev.system_id
    if system_id is None and dev is not None:
        system_id = dev.system_id

    # 主呼方 personnel: DeviceBinding (unbound_at IS NULL) 反查
    personnel_id = None
    if device_id is not None:
        from app.models.device import DeviceBinding
        binding = DeviceBinding.query.filter_by(
            device_id=device_id, unbound_at=None
        ).first()
        if binding:
            personnel_id = binding.personnel_id

    start_time = _parse_inbound_dt(request.form.get('start_time')
                                   or request.form.get('startTime'))
    over_time = _parse_inbound_dt(request.form.get('over_time')
                                  or request.form.get('overTime')
                                  or request.form.get('endTime'))

    duration = _safe_int(request.form.get('duration'))
    if duration is None and start_time and over_time:
        try:
            duration = max(0, int((over_time - start_time).total_seconds()))
        except Exception:
            duration = None

    call_type = _safe_int(request.form.get('call_type')
                          or request.form.get('callType'))
    if call_type is None:
        call_type = 0

    # 落盘路径: uploads/recordings/{project_id}/YYYY/MM/DD/{uuid4}.mp3
    bucket_dt = start_time or datetime.utcnow()
    project_seg = str(project_id) if project_id is not None else 'unknown'
    rel_dir = f'recordings/{project_seg}/{bucket_dt.year:04d}/{bucket_dt.month:02d}/{bucket_dt.day:02d}'

    ext = '.mp3'
    raw_name = secure_filename(os.path.basename(f.filename))
    if '.' in raw_name:
        cand = raw_name.rsplit('.', 1)[1].lower()
        if cand in ('mp3', 'wav', 'ogg', 'm4a', 'amr'):
            ext = '.' + cand

    new_name = f'{uuid4().hex}{ext}'
    rel_path = f'{rel_dir}/{new_name}'

    root = _uploads_root()
    abs_dir = os.path.join(root, *rel_dir.split('/'))
    os.makedirs(abs_dir, exist_ok=True)
    abs_path = os.path.join(abs_dir, new_name)
    f.save(abs_path)
    try:
        file_size = os.path.getsize(abs_path)
    except OSError:
        file_size = None

    original_name = raw_name or None

    rec = Recording(
        device_id=device_id,
        device_code=device_code,
        personnel_id=personnel_id,
        project_id=project_id,
        system_id=system_id,
        call_type=call_type,
        start_time=start_time,
        over_time=over_time,
        duration=duration,
        file_path=rel_path,
        original_name=original_name,
        file_size=file_size,
        mime_type='audio/mpeg',
        # Sprint C: 驱动协议字段
        speaker_talkie_id=speaker_talkie_id,
        receiver_talkie_id=receiver_talkie_id,
        communication_timeslot=communication_timeslot,
        channel_machine_code=channel_machine_code,
        channel_machine_id=channel_machine_id,
    )
    db.session.add(rec)
    db.session.commit()

    current_app.logger.info(
        'upload_recording persisted id=%s code=%s project=%s path=%s size=%s',
        rec.id, device_code, project_id, rel_path, file_size,
    )

    # PTT cluster dedup: driver splits one PTT into 2-3 sessions per channel-machine HW behavior.
    # within a 3s window on same device_code, keep only the largest-file_size row; soft-delete the rest.
    if device_code and start_time is not None:
        from datetime import timedelta as _td
        _win = _td(seconds=3)
        _cluster = Recording.query.filter(
            Recording.device_code == device_code,
            Recording.deleted_at.is_(None),
            Recording.start_time >= (start_time - _win),
            Recording.start_time <= (start_time + _win),
        ).all()
        if len(_cluster) >= 2:
            _keeper = max(_cluster, key=lambda r: r.file_size or 0)
            _now = datetime.utcnow()
            _root = _uploads_root()
            _dropped = []
            for _r in _cluster:
                if _r.id == _keeper.id:
                    continue
                _r.deleted_at = _now
                if _r.file_path:
                    try:
                        os.unlink(os.path.join(_root, *_r.file_path.split('/')))
                    except OSError:
                        pass
                _dropped.append(_r.id)
            if _dropped:
                db.session.commit()
                current_app.logger.info(
                    'ptt cluster dedup: kept id=%s size=%s, soft-deleted=%s',
                    _keeper.id, _keeper.file_size, _dropped,
                )

    return jsonify({'id': rec.id, 'file_path': rec.file_path}), 201


# ─────────────────────────────────────────────────────────
# C.10 DELETE /api/recordings/<id> — 软删
# ─────────────────────────────────────────────────────────

@bp.route('/api/recordings/<int:rid>', methods=['DELETE'])
@login_required
@permission_required('recording:delete')
def delete_recording(rid):
    rec = Recording.query.filter(
        Recording.id == rid, Recording.deleted_at.is_(None),
    ).first_or_404()
    rec.deleted_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.session.commit()
    return jsonify({'ok': True})
