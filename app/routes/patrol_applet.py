"""Patrol applet (小程序/巡检员 App) endpoints.

Mirrors the legacy NetFlex30 `Applets/V1/Patrol/*Controller.php` feature set
but uses our own auth scheme: an applet client identifies itself by a bound
walkie-talkie; we look up the active DeviceBinding and issue a JWT whose
identity claim is the `personnel_id` (not a user_id) and whose `type='applet'`
claim distinguishes it from admin-console tokens.
"""

from datetime import date as date_type, datetime, timezone
from functools import wraps

from flask import Blueprint, request, jsonify, g
from flask_jwt_extended import (
    create_access_token, get_jwt, get_jwt_identity, verify_jwt_in_request,
)
from sqlalchemy import cast, String

from app.extensions import db
from app.models import (
    Device, DeviceBinding, Personnel,
    PatrolTask, PatrolRoute, PatrolRoutePoint, PatrolCheckin, PatrolException,
)
from app.utils.patrol import ensure_daily_tasks, update_overdue_tasks

bp = Blueprint('patrol_applet', __name__)


# ── Auth helpers ──────────────────────────────────────────────

def applet_required(fn):
    """Require a valid applet JWT and resolve current personnel into g.

    Sets `g.applet_personnel` and `g.applet_device_id` before the view runs.
    Rejects admin-console tokens (which don't have `type='applet'`).
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        claims = get_jwt()
        if claims.get('type') != 'applet':
            return jsonify({'error': 'applet token required'}), 403
        try:
            pid = int(get_jwt_identity())
        except (TypeError, ValueError):
            return jsonify({'error': 'invalid applet identity'}), 401
        person = Personnel.query.filter_by(id=pid).filter(Personnel.deleted_at.is_(None)).first()
        if not person:
            return jsonify({'error': 'personnel not found'}), 401
        g.applet_personnel = person
        g.applet_device_id = claims.get('device_id')
        return fn(*args, **kwargs)
    return wrapper


def _task_contains_member(personnel_id):
    pid = int(personnel_id)
    return cast(PatrolTask.member_ids, String).like(f'%{pid}%')


def _authorize_task(tid):
    """Return (task, None) if current applet personnel is a task member, else (None, response)."""
    task = PatrolTask.query.get(tid)
    if not task:
        return None, (jsonify({'error': 'task not found'}), 404)
    ids = task.member_ids or []
    if g.applet_personnel.id not in ids:
        return None, (jsonify({'error': 'not a task member'}), 403)
    return task, None


def _now_utc_naive():
    """Naive UTC datetime — matches what Postgres `TIMESTAMP` returns on read.

    The patrol DateTime columns are declared without tzinfo, so Postgres round-
    trips naive datetimes. Mixing `_now_utc_naive()` (aware) with a
    round-tripped naive value blows up on subtract. Use this helper for all
    writes so future subtracts stay consistent.
    """
    return datetime.utcnow()


def _record_event(task, event_type, checkpoint_id=None, pos=None, exception_id=None):
    lng, lat = (pos or [None, None])
    ci = PatrolCheckin(
        task_id=task.id,
        checkpoint_id=checkpoint_id,
        personnel_id=g.applet_personnel.id,
        device_id=g.applet_device_id,
        position_lng=lng,
        position_lat=lat,
        source='applet',
        event_type=event_type,
        is_success=True,
        exception_id=exception_id,
    )
    db.session.add(ci)
    return ci


# ── Device Login ──────────────────────────────────────────────

@bp.route('/api/applets/auth/device-login', methods=['POST'])
def applet_device_login():
    """Issue an applet JWT for the personnel bound to a walkie-talkie.

    Body: {device_sn?, device_code?}. At least one must be supplied.
    """
    data = request.get_json() or {}
    sn = (data.get('device_sn') or data.get('sn') or '').strip()
    code = (data.get('device_code') or data.get('code') or '').strip()
    device_id = data.get('device_id')
    if not sn and not code and not device_id:
        return jsonify({'error': 'device_sn, device_code or device_id required'}), 400

    q = Device.query.filter(Device.deleted_at.is_(None))
    if device_id:
        q = q.filter(Device.id == int(device_id))
    if sn:
        q = q.filter(Device.sn == sn)
    if code:
        q = q.filter(Device.device_code == code)
    device = q.first()
    if not device:
        return jsonify({'error': 'device not found'}), 404

    binding = DeviceBinding.query.filter_by(device_id=device.id, unbound_at=None).first()
    if not binding:
        return jsonify({'error': 'device is not bound to any personnel'}), 403

    person = Personnel.query.filter_by(id=binding.personnel_id) \
        .filter(Personnel.deleted_at.is_(None)).first()
    if not person:
        return jsonify({'error': 'bound personnel not found'}), 404

    token = create_access_token(
        identity=str(person.id),
        additional_claims={
            'type': 'applet',
            'device_id': device.id,
            'personnel_id': person.id,
        },
    )
    return jsonify({
        'token': token,
        'personnel': {
            'id': person.id,
            'name': person.name,
            'department': person.department,
        },
        'device': {
            'id': device.id,
            'name': device.name,
            'sn': device.sn,
        },
    })


# ── Tasks ─────────────────────────────────────────────────────

@bp.route('/api/applets/patrol/tasks', methods=['GET'])
@applet_required
def applet_list_tasks():
    """My tasks — defaults to today; supports ?date=YYYY-MM-DD and ?status=."""
    target_date = request.args.get('date')
    target_date = date_type.fromisoformat(target_date) if target_date else date_type.today()

    ensure_daily_tasks(target_date)
    update_overdue_tasks(target_date)

    q = PatrolTask.query.filter(
        PatrolTask.task_date == target_date,
        _task_contains_member(g.applet_personnel.id),
    )
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])

    return jsonify([t.to_dict() for t in q.order_by(PatrolTask.id.desc()).all()])


@bp.route('/api/applets/patrol/tasks/<int:tid>', methods=['GET'])
@applet_required
def applet_get_task(tid):
    task, err = _authorize_task(tid)
    if err:
        return err

    route = PatrolRoute.query.get(task.route_id)
    d = task.to_dict(include_checkins=True)
    if route:
        d['route'] = route.to_dict(include_points=True)

    route_points = PatrolRoutePoint.query.filter_by(route_id=task.route_id) \
        .order_by(PatrolRoutePoint.seq_order).all()
    expected_cp_ids = set(rp.checkpoint_id for rp in route_points)
    checked_cp_ids = set(
        c.checkpoint_id for c in task.checkins if c.event_type == 'checkpoint'
    )
    d['summary'] = {
        'total_points': len(expected_cp_ids),
        'checked_points': len(checked_cp_ids & expected_cp_ids),
    }
    return jsonify(d)


@bp.route('/api/applets/patrol/tasks/<int:tid>/start', methods=['POST'])
@applet_required
def applet_start_task(tid):
    task, err = _authorize_task(tid)
    if err:
        return err
    if task.status not in ('pending', 'running'):
        return jsonify({'error': f'cannot start task in status {task.status}'}), 400

    pos = (request.get_json() or {}).get('pos')
    if task.status == 'pending':
        task.status = 'running'
        task.started_at = _now_utc_naive()
    _record_event(task, 'start', pos=pos)
    db.session.commit()
    return jsonify(task.to_dict())


@bp.route('/api/applets/patrol/tasks/<int:tid>/checkin', methods=['POST'])
@applet_required
def applet_checkin_task(tid):
    task, err = _authorize_task(tid)
    if err:
        return err
    if task.status not in ('pending', 'running'):
        return jsonify({'error': f'cannot checkin on task in status {task.status}'}), 400

    data = request.get_json() or {}
    checkpoint_id = data.get('checkpoint_id')
    if not checkpoint_id:
        return jsonify({'error': 'checkpoint_id required'}), 400

    route_points = PatrolRoutePoint.query.filter_by(route_id=task.route_id).all()
    expected_cp_ids = set(rp.checkpoint_id for rp in route_points)
    if checkpoint_id not in expected_cp_ids:
        return jsonify({'error': 'checkpoint is not part of this task route'}), 400

    # Auto-transition pending → running on first event.
    if task.status == 'pending':
        task.status = 'running'
        task.started_at = _now_utc_naive()
        _record_event(task, 'start', pos=data.get('pos'))

    ci = _record_event(task, 'checkpoint', checkpoint_id=checkpoint_id, pos=data.get('pos'))

    checked_cp_ids = {c.checkpoint_id for c in task.checkins if c.event_type == 'checkpoint'}
    checked_cp_ids.add(checkpoint_id)
    pct = len(checked_cp_ids & expected_cp_ids) / len(expected_cp_ids) * 100 if expected_cp_ids else 0
    task.completion_pct = round(pct, 2)

    # Auto-finish when every route checkpoint has been checked in.
    if expected_cp_ids and expected_cp_ids <= checked_cp_ids:
        task.status = 'completed'
        task.finished_at = _now_utc_naive()
        if task.started_at:
            task.execution_time = int((task.finished_at - task.started_at).total_seconds())
        _record_event(task, 'finish', pos=data.get('pos'))

    db.session.commit()
    return jsonify({'task': task.to_dict(), 'checkin': ci.to_dict()})


@bp.route('/api/applets/patrol/tasks/<int:tid>/finish', methods=['POST'])
@applet_required
def applet_finish_task(tid):
    task, err = _authorize_task(tid)
    if err:
        return err
    if task.status not in ('pending', 'running'):
        return jsonify({'error': f'cannot finish task in status {task.status}'}), 400

    pos = (request.get_json() or {}).get('pos')
    task.status = 'completed'
    task.finished_at = _now_utc_naive()
    if task.started_at:
        task.execution_time = int((task.finished_at - task.started_at).total_seconds())
    _record_event(task, 'finish', pos=pos)
    db.session.commit()
    return jsonify(task.to_dict())


# ── Exceptions ────────────────────────────────────────────────

@bp.route('/api/applets/patrol/exceptions', methods=['POST'])
@applet_required
def applet_create_exception():
    """Applet-side exception report. Also writes a patrol_checkins 'exception'
    event when a task_id is supplied so the event timeline reflects it.
    """
    data = request.get_json() or {}
    pos = data.get('pos') or [None, None]

    task = None
    if data.get('task_id'):
        task, err = _authorize_task(int(data['task_id']))
        if err:
            return err

    exc = PatrolException(
        task_id=task.id if task else None,
        reporter_id=g.applet_personnel.id,
        exception_type=data.get('exception_type', 'other'),
        location_desc=data.get('location_desc'),
        photos=data.get('photos'),
        remark=data.get('remark'),
        area_id=data.get('area_id'),
        floor_id=data.get('floor_id'),
        position_lng=pos[0] if pos else None,
        position_lat=pos[1] if pos else None,
        status='pending',
    )
    db.session.add(exc)
    db.session.flush()

    if task:
        _record_event(
            task, 'exception',
            checkpoint_id=data.get('checkpoint_id'),
            pos=pos,
            exception_id=exc.id,
        )

    db.session.commit()
    return jsonify(exc.to_dict()), 201


@bp.route('/api/applets/patrol/exceptions', methods=['GET'])
@applet_required
def applet_list_exceptions():
    q = PatrolException.query.filter(
        PatrolException.deleted_at.is_(None),
        PatrolException.reporter_id == g.applet_personnel.id,
    )
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])
    return jsonify([e.to_dict() for e in q.order_by(PatrolException.id.desc()).all()])
