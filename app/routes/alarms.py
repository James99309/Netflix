from datetime import datetime, timedelta, timezone

from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models import Alarm, AlarmCode, AlarmRule, Device, User
from app.utils.auth import login_required, role_required
from app.utils.comm_log_hook import log_edge_inbound
from app.utils.data_scope import apply_project_scope
from app.utils.notification import notify_admins
from app.services.sse_hub import hub  # Sprint 3 F
from app.utils.timezone_helper import (project_now, utc_naive_to_local_hour_bucket, utc_naive_to_local_day_bucket)  # Sprint -1

bp = Blueprint('alarms', __name__)


def _snapshot_location(alarm, device_id):
    dev = Device.query.get(device_id)
    if not dev:
        return
    alarm.area_id = dev.area_id
    alarm.floor_id = dev.floor_id
    alarm.location_desc = dev.location
    alarm.position_lng = dev.position_lng
    alarm.position_lat = dev.position_lat


# ── Alarm list / detail / stats ──────────────────────────────────────

@bp.route('/api/alarms', methods=['GET'])
@login_required
def list_alarms():
    q = Alarm.query

    project_id = request.args.get('project_id', type=int)
    if project_id is not None:
        q = q.filter(Alarm.project_id == project_id)
    q = apply_project_scope(q, Alarm.project_id)

    real_time = request.args.get('real_time') in ('1', 'true')
    if real_time:
        q = q.filter(Alarm.status.in_(['pending', 'processing']))
    elif request.args.get('status'):
        statuses = [s for s in request.args['status'].split(',') if s]
        if statuses:
            q = q.filter(Alarm.status.in_(statuses))

    if request.args.get('alarm_type'):
        q = q.filter(Alarm.alarm_type == request.args['alarm_type'])
    if request.args.get('device_id'):
        q = q.filter(Alarm.device_id == int(request.args['device_id']))

    # 5.13 area_id 过滤 (大屏地图模式选区域时缩小数据范围)
    area_id = request.args.get('area_id', type=int)
    if area_id is not None:
        q = q.filter(Alarm.area_id == area_id)
    if request.args.get('system_id'):
        q = q.filter(Alarm.system_id == int(request.args['system_id']))

    sn = request.args.get('sn')
    device_type = request.args.get('device_type')
    if sn or device_type:
        sub = Device.query.filter(Device.deleted_at.is_(None))
        if sn:
            sub = sub.filter(Device.name == sn)
        if device_type:
            sub = sub.filter(Device.device_type == device_type)
        ids = [d.id for d in sub.all()]
        q = q.filter(Alarm.device_id.in_(ids)) if ids else q.filter(db.false())

    if request.args.get('since'):
        q = q.filter(Alarm.created_at >= request.args['since'])
    if request.args.get('until'):
        q = q.filter(Alarm.created_at <= request.args['until'])

    page = max(int(request.args.get('page', 1)), 1)
    page_size = min(max(int(request.args.get('page_size', 20)), 1), 200)
    total = q.count()
    alarms = q.order_by(Alarm.created_at.desc()) \
               .offset((page - 1) * page_size) \
               .limit(page_size) \
               .all()

    device_ids = {a.device_id for a in alarms if a.device_id}
    user_ids = {a.handled_by for a in alarms if a.handled_by}
    alarm_types = {a.alarm_type for a in alarms if a.alarm_type}

    device_map = {d.id: d for d in Device.query.filter(Device.id.in_(device_ids)).all()} if device_ids else {}
    user_map = {u.id: u for u in User.query.filter(User.id.in_(user_ids)).all()} if user_ids else {}
    code_map = {c.code: c for c in AlarmCode.query.filter(AlarmCode.code.in_(alarm_types)).all()} if alarm_types else {}

    return jsonify({
        'items': [a.to_dict(device_map, user_map, code_map) for a in alarms],
        'total': total,
        'page': page,
        'page_size': page_size,
    })


@bp.route('/api/alarms/<int:aid>', methods=['GET'])
@login_required
def get_alarm(aid):
    alarm = Alarm.query.get_or_404(aid)
    device_map = {alarm.device_id: Device.query.get(alarm.device_id)} if alarm.device_id else {}
    user_map = {alarm.handled_by: User.query.get(alarm.handled_by)} if alarm.handled_by else {}
    code = AlarmCode.query.filter_by(code=alarm.alarm_type).first()
    code_map = {alarm.alarm_type: code} if code else {}
    # Drop None values so tests don't explode on missing FKs
    device_map = {k: v for k, v in device_map.items() if v is not None}
    user_map = {k: v for k, v in user_map.items() if v is not None}
    return jsonify(alarm.to_dict(device_map, user_map, code_map))


@bp.route('/api/alarms/stats', methods=['GET'])
@login_required
def alarm_stats():
    now = datetime.now(timezone.utc)
    project_id = request.args.get('project_id', type=int)
    # 5.13 area_id 过滤 (大屏地图模式选区域时缩小数据范围)
    area_id = request.args.get('area_id', type=int)

    base_q = Alarm.query
    if project_id is not None:
        base_q = base_q.filter(Alarm.project_id == project_id)
    if area_id is not None:
        base_q = base_q.filter(Alarm.area_id == area_id)
    base_q = apply_project_scope(base_q, Alarm.project_id)

    rows = db.session.query(Alarm.status, db.func.count(Alarm.id))
    if project_id is not None:
        rows = rows.filter(Alarm.project_id == project_id)
    if area_id is not None:
        rows = rows.filter(Alarm.area_id == area_id)
    rows = apply_project_scope(rows, Alarm.project_id)
    rows = rows.group_by(Alarm.status).all()
    status_counts = {s: n for s, n in rows}

    since_24h = now - timedelta(hours=24)
    last_24h = base_q.filter(Alarm.created_at >= since_24h).count()

    # Device health: online+no_pending=healthy / offline=offline / has_pending=alarm
    dev_q = Device.query.filter(Device.deleted_at.is_(None))
    if project_id is not None:
        dev_q = dev_q.filter(Device.project_id == project_id)
    if area_id is not None:
        dev_q = dev_q.filter(Device.area_id == area_id)
    dev_q = apply_project_scope(dev_q, Device.project_id)
    devices_all = dev_q.all()
    pending_device_ids = {
        row[0] for row in db.session.query(Alarm.device_id)
            .filter(Alarm.status.in_(['pending', 'processing']))
            .distinct().all()
        if row[0]
    }
    dev_healthy = dev_offline = dev_alarm = 0
    for d in devices_all:
        if d.id in pending_device_ids:
            dev_alarm += 1
        elif (d.status or 'offline') == 'offline':
            dev_offline += 1
        else:
            dev_healthy += 1

    # Sprint -1 (overview module timezone refactor 2026-05-10):
    #   Alarm.created_at is stored naive UTC. Buckets use project timezone.
    local_now = project_now()  # aware in project tz

    # 24 hourly buckets in project tz (index 0 = 23h ago, index 23 = current hour)
    hour_start_local = local_now.replace(minute=0, second=0, microsecond=0)
    since_24h_local = hour_start_local - timedelta(hours=23)
    since_24h_utc_naive = since_24h_local.astimezone(timezone.utc).replace(tzinfo=None)
    hour_start_naive = hour_start_local.replace(tzinfo=None)
    trend_24h = [0] * 24
    rows_24 = base_q.filter(Alarm.created_at >= since_24h_utc_naive).all()
    for a in rows_24:
        created_h_local = utc_naive_to_local_hour_bucket(a.created_at)
        delta_h = int((hour_start_naive - created_h_local).total_seconds() // 3600)
        idx = 23 - delta_h
        if 0 <= idx < 24:
            trend_24h[idx] += 1

    # 7 daily buckets in project tz (index 0 = 6d ago, index 6 = today)
    day_start_local = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
    since_7d_local = day_start_local - timedelta(days=6)
    since_7d_utc_naive = since_7d_local.astimezone(timezone.utc).replace(tzinfo=None)
    day_start_naive = day_start_local.replace(tzinfo=None)
    trend_7d = [0] * 7
    rows_7 = base_q.filter(Alarm.created_at >= since_7d_utc_naive).all()
    for a in rows_7:
        created_d_local = utc_naive_to_local_day_bucket(a.created_at)
        delta_d = (day_start_naive - created_d_local).days
        idx = 6 - delta_d
        if 0 <= idx < 7:
            trend_7d[idx] += 1

    return jsonify({
        'pending': status_counts.get('pending', 0),
        'handled': status_counts.get('handled', 0),
        'last_24h': last_24h,
        'devices': {
            'total': len(devices_all),
            'healthy': dev_healthy,
            'offline': dev_offline,
            'alarm': dev_alarm,
        },
        'trend_24h': trend_24h,
        'trend_7d': trend_7d,
    })


# ── Alarm code dictionary ────────────────────────────────────────────

@bp.route('/api/alarm-codes', methods=['GET'])
@role_required('admin', 'service', 'operator', 'edge_gateway')
def list_alarm_codes():
    codes = AlarmCode.query.order_by(AlarmCode.id.asc()).all()
    return jsonify([c.to_dict() for c in codes])


# ── Alarm rules (read) ───────────────────────────────────────────────

@bp.route('/api/alarm-rules', methods=['GET'])
@login_required
def list_alarm_rules():
    rules = AlarmRule.query.order_by(AlarmRule.device_type, AlarmRule.alarm_code).all()
    return jsonify([r.to_dict() for r in rules])


# ── Batch report (edge gateway / test injection) ─────────────────────

@bp.route('/api/alarms/batch', methods=['POST'])
@role_required('admin', 'service', 'edge_gateway')
@log_edge_inbound
def batch_report_alarms():
    """Replicates NetFlex.old DriveConnectServiceImpl dedup logic.

    Payload:
      {
        "events": [
          {
            "device_code": "HYG-001",  // 优先 (跨系统业务主键, 边缘/驱动用这个)
            "device_id": 123,          // 兼容: 若传了 device_code 则忽略
            "system_id": 1,            // optional, default 0
            "alarm_type": "21",
            "alarm_value": 1,          // 1=出现, 0=恢复
            "occurred_at": "...",      // optional, server records created_at=now()
            "extra": {...}             // optional, unused MVP
          }
        ]
      }
    """
    data = request.get_json() or {}
    events = data.get('events') or []
    if not events:
        return jsonify({'error': '缺少 events'}), 400

    code_map = {c.code: c for c in AlarmCode.query.all()}
    # 批量解析 device_code -> id (一次 IN 查询,避免 N+1)
    codes_in_batch = {
        ev['device_code'] for ev in events
        if ev.get('device_code') and not ev.get('device_id')
    }
    code_to_id = {}
    if codes_in_batch:
        code_to_id = {
            d.device_code: d.id
            for d in Device.query.filter(
                Device.device_code.in_(codes_in_batch),
                Device.deleted_at.is_(None),
            ).all()
        }

    result = {'inserted': 0, 'updated': 0, 'cleared': 0, 'ignored': []}

    for ev in events:
        device_id = ev.get('device_id')
        if not device_id and ev.get('device_code'):
            device_id = code_to_id.get(ev['device_code'])
        alarm_type = str(ev.get('alarm_type') or '')
        try:
            alarm_value = int(ev.get('alarm_value', 1))
        except (TypeError, ValueError):
            alarm_value = 1

        if not device_id or not alarm_type or alarm_type not in code_map:
            result['ignored'].append(ev)
            continue

        existing = Alarm.query.filter_by(
            device_id=device_id, alarm_type=alarm_type, status='pending'
        ).first()

        if alarm_value == 1 and existing is None:
            code = code_map[alarm_type]
            alarm = Alarm(
                device_id=device_id,
                system_id=ev.get('system_id', 0),
                alarm_type=alarm_type,
                alarm_name=code.name,
                alarm_times=1,
                status='pending',
            )
            _snapshot_location(alarm, device_id)
            db.session.add(alarm)
            db.session.flush()
            dev = Device.query.get(device_id)
            dev_name = dev.name if dev else f'设备{device_id}'
            notify_admins('alarm', f'新告警：{code.name}',
                          f'设备「{dev_name}」触发{code.name}',
                          ref_type='alarm', ref_id=alarm.id)
            result['inserted'] += 1
            try:
                pid = (dev.project_id if dev else None)
                if pid:
                    hub.publish(pid, 'alarm.new', {
                        'id': alarm.id,
                        'device_id': device_id,
                        'device_name': dev_name,
                        'alarm_type': alarm_type,
                        'alarm_name': code.name,
                        'created_at': alarm.created_at.isoformat() if alarm.created_at else None,
                    })
            except Exception:
                pass

        elif alarm_value == 1 and existing is not None:
            existing.alarm_times += 1
            existing.updated_at = datetime.now(timezone.utc)
            result['updated'] += 1

        elif alarm_value == 0 and existing is not None:
            existing.status = 'handled'
            existing.handle_note = '设备上报恢复'
            existing.updated_at = datetime.now(timezone.utc)
            result['cleared'] += 1

        else:
            # alarm_value=0 with no active alarm → ignore (matches legacy behavior)
            result['ignored'].append(ev)

    db.session.commit()
    return jsonify(result)


# ── Manual handle ────────────────────────────────────────────────────

@bp.route('/api/alarms/<int:aid>/handle', methods=['POST'])
@login_required
def handle_alarm(aid):
    alarm = Alarm.query.get_or_404(aid)
    if alarm.status == 'handled':
        return jsonify({'error': '告警已处理'}), 409

    data = request.get_json() or {}
    target = data.get('status', 'handled')
    if target not in ('processing', 'handled'):
        return jsonify({'error': 'status 必须是 processing 或 handled'}), 400

    uid = int(get_jwt_identity())
    alarm.status = target
    alarm.handled_by = uid
    if target == 'handled':
        alarm.handled_at = datetime.now(timezone.utc)
        alarm.handle_note = data.get('note', '')
    else:
        # claim: mark who is processing, keep handled_at empty until closed
        alarm.handle_note = data.get('note', '') or alarm.handle_note
    db.session.commit()
    try:
        from app.models.device import Device as _Dev
        _dev = _Dev.query.get(alarm.device_id)
        _pid = _dev.project_id if _dev else None
        if _pid:
            hub.publish(_pid, 'alarm.handled', {
                'id': alarm.id,
                'device_id': alarm.device_id,
                'status': alarm.status,
            })
    except Exception:
        pass
    return jsonify(alarm.to_dict())


# ── Alarm rules (write) ──────────────────────────────────────────────

@bp.route('/api/alarm-rules', methods=['PUT'])
@role_required('admin')
def save_alarm_rules():
    """Full-page overwrite + level updates.

    Payload:
      {
        "codes": [{"code": "1", "level": "medium"}, ...],   // only changed codes
        "rules": [{"device_type","alarm_code","enabled","threshold","notify_roles"}, ...]
      }
    """
    data = request.get_json() or {}

    code_updates = data.get('codes') or []
    codes_updated = 0
    if code_updates:
        existing = {c.code: c for c in AlarmCode.query.all()}
        for cu in code_updates:
            c = existing.get(cu.get('code'))
            if c and cu.get('level'):
                c.level = cu['level']
                codes_updated += 1

    rules_in = data.get('rules') or []
    AlarmRule.query.delete()
    for r in rules_in:
        db.session.add(AlarmRule(
            device_type=r['device_type'],
            alarm_code=r['alarm_code'],
            enabled=r.get('enabled', True),
            threshold=r.get('threshold'),
            notify_roles=r.get('notify_roles'),
        ))

    db.session.commit()
    return jsonify({'codes_updated': codes_updated, 'rules_saved': len(rules_in)})
