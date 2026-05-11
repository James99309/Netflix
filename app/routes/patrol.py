from datetime import date as date_type, datetime, timezone
from flask import Blueprint, request, jsonify
from sqlalchemy import cast, String
from app.extensions import db
from app.models import (
    PatrolCheckpoint, PatrolRoute, PatrolRoutePoint,
    PatrolPlan, PatrolTask, PatrolCheckin, PatrolException, DeviceBinding,
)
from app.utils.patrol import ensure_daily_tasks, update_overdue_tasks
from app.utils.auth import login_required
from app.utils.data_scope import apply_project_scope
from app.utils.notification import notify_admins
from app.utils.timezone_helper import project_today  # Sprint -1: timezone refactor

bp = Blueprint('patrol', __name__)


def _resolve_member_ids(data, fallback_plan=None):
    if 'member_ids' in data and data['member_ids'] is not None:
        return [int(x) for x in data['member_ids']]
    if fallback_plan:
        return fallback_plan.member_ids or []
    return []


def _task_contains_member(personnel_id):
    """SQL filter: tasks whose member_ids JSON array contains personnel_id."""
    pid = int(personnel_id)
    return cast(PatrolTask.member_ids, String).like(f'%{pid}%')


# ── Patrol Checkpoints ────────────────────────────────────────

@bp.route('/api/patrol/checkpoints', methods=['GET'])
def list_patrol_checkpoints():
    q = PatrolCheckpoint.query.filter(PatrolCheckpoint.deleted_at.is_(None))
    if request.args.get('project_id'):
        q = q.filter_by(project_id=int(request.args['project_id']))
    q = apply_project_scope(q, PatrolCheckpoint.project_id)
    if request.args.get('area_id'):
        q = q.filter_by(area_id=int(request.args['area_id']))
    if request.args.get('floor_id'):
        q = q.filter_by(floor_id=int(request.args['floor_id']))
    if request.args.get('type'):
        q = q.filter_by(type=request.args['type'])
    return jsonify([c.to_dict() for c in q.order_by(PatrolCheckpoint.id).all()])


@bp.route('/api/patrol/checkpoints', methods=['POST'])
@login_required
def create_patrol_checkpoint():
    data = request.get_json()
    pos = data.get('pos', [None, None])
    indoor = data.get('indoorPos')
    cp = PatrolCheckpoint(
        name=data['name'],
        project_id=data.get('project_id'),
        type=data.get('type', 'outdoor'),
        position_lng=pos[0], position_lat=pos[1],
        area_id=data.get('area_id'),
        floor_id=data.get('floor_id'),
        indoor_pos_x=indoor[0] if indoor else None,
        indoor_pos_y=indoor[1] if indoor else None,
    )
    db.session.add(cp)
    db.session.commit()
    return jsonify(cp.to_dict()), 201


@bp.route('/api/patrol/checkpoints/<int:cid>', methods=['PUT'])
@login_required
def update_patrol_checkpoint(cid):
    cp = PatrolCheckpoint.query.filter_by(id=cid).filter(PatrolCheckpoint.deleted_at.is_(None)).first_or_404()
    data = request.get_json()
    for key in ('name', 'type'):
        if key in data:
            setattr(cp, key, data[key])
    if 'pos' in data:
        cp.position_lng, cp.position_lat = data['pos']
    if 'area_id' in data:
        cp.area_id = data['area_id']
    if 'floor_id' in data:
        cp.floor_id = data['floor_id']
    if 'indoorPos' in data:
        ip = data['indoorPos']
        cp.indoor_pos_x = ip[0] if ip else None
        cp.indoor_pos_y = ip[1] if ip else None
    db.session.commit()
    return jsonify(cp.to_dict())


@bp.route('/api/patrol/checkpoints/<int:cid>', methods=['DELETE'])
@login_required
def delete_patrol_checkpoint(cid):
    cp = PatrolCheckpoint.query.filter_by(id=cid).filter(PatrolCheckpoint.deleted_at.is_(None)).first_or_404()
    cp.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


# ── Patrol Routes ─────────────────────────────────────────────

@bp.route('/api/patrol/routes', methods=['GET'])
def list_patrol_routes():
    q = PatrolRoute.query.filter(PatrolRoute.deleted_at.is_(None))
    if request.args.get('project_id'):
        q = q.filter_by(project_id=int(request.args['project_id']))
    q = apply_project_scope(q, PatrolRoute.project_id)
    routes = q.order_by(PatrolRoute.id.desc()).all()
    return jsonify([r.to_dict() for r in routes])


@bp.route('/api/patrol/routes', methods=['POST'])
@login_required
def create_patrol_route():
    data = request.get_json()
    route = PatrolRoute(
        name=data['name'],
        mode=data.get('mode', 'seq'),
        project_id=data.get('project_id'),
    )
    db.session.add(route)
    db.session.flush()

    for i, cp in enumerate(data.get('checkpoints', [])):
        checkpoint_id = cp if isinstance(cp, int) else cp['id']
        rp = PatrolRoutePoint(
            route_id=route.id,
            checkpoint_id=checkpoint_id,
            seq_order=cp.get('seq_order', i) if isinstance(cp, dict) else i,
            waypoints=cp.get('waypoints') if isinstance(cp, dict) else None,
        )
        db.session.add(rp)

    db.session.commit()
    return jsonify(route.to_dict(include_points=True)), 201


@bp.route('/api/patrol/routes/<int:rid>', methods=['GET'])
def get_patrol_route(rid):
    route = PatrolRoute.query.filter_by(id=rid).filter(PatrolRoute.deleted_at.is_(None)).first_or_404()
    return jsonify(route.to_dict(include_points=True))


@bp.route('/api/patrol/routes/<int:rid>', methods=['PUT'])
@login_required
def update_patrol_route(rid):
    route = PatrolRoute.query.filter_by(id=rid).filter(PatrolRoute.deleted_at.is_(None)).first_or_404()
    data = request.get_json()

    if 'name' in data:
        route.name = data['name']
    if 'mode' in data:
        route.mode = data['mode']

    if 'checkpoints' in data:
        PatrolRoutePoint.query.filter_by(route_id=route.id).delete()
        for i, cp in enumerate(data['checkpoints']):
            checkpoint_id = cp if isinstance(cp, int) else cp['id']
            rp = PatrolRoutePoint(
                route_id=route.id,
                checkpoint_id=checkpoint_id,
                seq_order=cp.get('seq_order', i) if isinstance(cp, dict) else i,
                waypoints=cp.get('waypoints') if isinstance(cp, dict) else None,
            )
            db.session.add(rp)

    db.session.commit()
    return jsonify(route.to_dict(include_points=True))


@bp.route('/api/patrol/routes/<int:rid>', methods=['DELETE'])
@login_required
def delete_patrol_route(rid):
    route = PatrolRoute.query.filter_by(id=rid).filter(PatrolRoute.deleted_at.is_(None)).first_or_404()
    route.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


# ── Patrol Plans ──────────────────────────────────────────────

@bp.route('/api/patrol/plans', methods=['GET'])
def list_patrol_plans():
    q = PatrolPlan.query.filter(PatrolPlan.deleted_at.is_(None))
    if request.args.get('project_id'):
        q = q.filter_by(project_id=int(request.args['project_id']))
    q = apply_project_scope(q, PatrolPlan.project_id)
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])
    return jsonify([p.to_dict() for p in q.order_by(PatrolPlan.id.desc()).all()])


@bp.route('/api/patrol/plans', methods=['POST'])
@login_required
def create_patrol_plan():
    data = request.get_json()
    member_ids = _resolve_member_ids(data)
    plan = PatrolPlan(
        name=data['name'],
        serial_number=data.get('serial_number'),
        route_id=data['route_id'],
        member_ids=member_ids or None,
        start_date=date_type.fromisoformat(data['start_date']),
        end_date=date_type.fromisoformat(data['end_date']),
        time_start=data['time_start'],
        time_end=data['time_end'],
        schedule=data.get('schedule', 'daily'),
        week_days=data.get('week_days'),
        status=data.get('status', 'pending'),
        project_id=data.get('project_id'),
    )
    db.session.add(plan)
    db.session.commit()
    return jsonify(plan.to_dict()), 201


@bp.route('/api/patrol/plans/<int:pid>', methods=['PUT'])
@login_required
def update_patrol_plan(pid):
    plan = PatrolPlan.query.filter_by(id=pid).filter(PatrolPlan.deleted_at.is_(None)).first_or_404()
    data = request.get_json()
    for key in ('name', 'serial_number', 'route_id', 'time_start', 'time_end', 'schedule', 'week_days', 'status'):
        if key in data:
            setattr(plan, key, data[key])
    if 'member_ids' in data:
        member_ids = _resolve_member_ids(data, fallback_plan=plan)
        plan.member_ids = member_ids or None
    if 'start_date' in data:
        plan.start_date = date_type.fromisoformat(data['start_date'])
    if 'end_date' in data:
        plan.end_date = date_type.fromisoformat(data['end_date'])
    db.session.commit()
    return jsonify(plan.to_dict())


@bp.route('/api/patrol/plans/<int:pid>', methods=['DELETE'])
@login_required
def delete_patrol_plan(pid):
    plan = PatrolPlan.query.filter_by(id=pid).filter(PatrolPlan.deleted_at.is_(None)).first_or_404()
    plan.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


# ── Patrol Plan Lifecycle ─────────────────────────────────────

@bp.route('/api/patrol/plans/<int:pid>/start', methods=['POST'])
@login_required
def start_patrol_plan(pid):
    plan = PatrolPlan.query.filter_by(id=pid).filter(PatrolPlan.deleted_at.is_(None)).first_or_404()
    if plan.status not in ('pending', 'cancelled'):
        return jsonify({'error': f'cannot start plan in status {plan.status}'}), 400
    plan.status = 'running'
    db.session.commit()
    return jsonify(plan.to_dict())


@bp.route('/api/patrol/plans/<int:pid>/cancel', methods=['POST'])
@login_required
def cancel_patrol_plan(pid):
    plan = PatrolPlan.query.filter_by(id=pid).filter(PatrolPlan.deleted_at.is_(None)).first_or_404()
    if plan.status == 'completed':
        return jsonify({'error': 'cannot cancel a completed plan'}), 400
    plan.status = 'cancelled'
    db.session.commit()
    return jsonify(plan.to_dict())


@bp.route('/api/patrol/plans/<int:pid>/finish', methods=['POST'])
@login_required
def finish_patrol_plan(pid):
    plan = PatrolPlan.query.filter_by(id=pid).filter(PatrolPlan.deleted_at.is_(None)).first_or_404()
    plan.status = 'completed'
    db.session.commit()
    return jsonify(plan.to_dict())


# ── Patrol Tasks ──────────────────────────────────────────────

@bp.route('/api/patrol/tasks', methods=['GET'])
def list_patrol_tasks():
    target_date = request.args.get('date')
    if target_date:
        target_date = date_type.fromisoformat(target_date)
    else:
        target_date = project_today()

    ensure_daily_tasks(target_date)
    update_overdue_tasks(target_date)

    q = PatrolTask.query.filter_by(task_date=target_date)
    if request.args.get('project_id'):
        q = q.filter_by(project_id=int(request.args['project_id']))
    q = apply_project_scope(q, PatrolTask.project_id)
    if request.args.get('personnel_id'):
        q = q.filter(_task_contains_member(request.args['personnel_id']))
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])

    return jsonify([t.to_dict() for t in q.order_by(PatrolTask.id.desc()).all()])


@bp.route('/api/patrol/tasks', methods=['POST'])
@login_required
def create_patrol_task():
    data = request.get_json()
    member_ids = _resolve_member_ids(data)
    task = PatrolTask(
        plan_id=None,
        serial_number=data.get('serial_number'),
        name=data['name'],
        route_id=data['route_id'],
        member_ids=member_ids or None,
        task_date=date_type.fromisoformat(data['task_date']) if 'task_date' in data else project_today(),
        time_start=data['time_start'],
        time_end=data['time_end'],
        status='pending',
    )
    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), 201


@bp.route('/api/patrol/tasks/<int:tid>', methods=['GET'])
def get_patrol_task(tid):
    task = PatrolTask.query.get_or_404(tid)
    route = PatrolRoute.query.get(task.route_id)

    d = task.to_dict(include_checkins=True)
    if route:
        d['route'] = route.to_dict(include_points=True)

    route_points = PatrolRoutePoint.query.filter_by(
        route_id=task.route_id
    ).order_by(PatrolRoutePoint.seq_order).all()

    total_points = len(route_points)
    checkpoint_checkins = [c for c in task.checkins if c.event_type == 'checkpoint']
    checked_ids = set(c.checkpoint_id for c in checkpoint_checkins)
    checked_points = len(checked_ids & set(rp.checkpoint_id for rp in route_points))

    summary = {
        'total_points': total_points,
        'checked_points': checked_points,
        'completion_rate': round(checked_points / total_points, 2) if total_points > 0 else 0,
        'status': task.status,
    }

    if route and route.mode == 'seq':
        actual_order = [c.checkpoint_id for c in checkpoint_checkins]
        expected_order = [rp.checkpoint_id for rp in route_points]
        trimmed_expected = expected_order[:len(actual_order)]
        summary['in_order'] = actual_order == trimmed_expected
    else:
        summary['in_order'] = None

    d['summary'] = summary
    return jsonify(d)


# ── Patrol Checkins ───────────────────────────────────────────

@bp.route('/api/patrol/checkins', methods=['POST'])
@login_required
def create_patrol_checkin():
    data = request.get_json()
    checkpoint_id = data.get('checkpoint_id')
    device_id = data.get('device_id')
    personnel_id = data.get('personnel_id')
    source = data.get('source', 'manual')
    event_type = data.get('event_type', 'checkpoint')
    pos = data.get('pos', [None, None])

    if not personnel_id and device_id:
        binding = DeviceBinding.query.filter_by(
            device_id=device_id, unbound_at=None
        ).first()
        if not binding:
            return jsonify({'error': 'Device not bound to any personnel'}), 400
        personnel_id = binding.personnel_id

    if not personnel_id:
        return jsonify({'error': 'personnel_id or device_id required'}), 400

    today = project_today()
    task = None

    candidate_tasks = PatrolTask.query.filter(
        PatrolTask.task_date == today,
        PatrolTask.status.in_(['pending', 'running']),
        _task_contains_member(personnel_id),
    ).all()

    for t in candidate_tasks:
        route_cp_ids = [rp.checkpoint_id for rp in
                        PatrolRoutePoint.query.filter_by(route_id=t.route_id).all()]
        if event_type == 'checkpoint' and checkpoint_id in route_cp_ids:
            task = t
            break
        if event_type in ('start', 'finish', 'exception'):
            task = t
            break

    checkin = PatrolCheckin(
        task_id=task.id if task else None,
        checkpoint_id=checkpoint_id,
        personnel_id=personnel_id,
        device_id=device_id,
        position_lng=pos[0], position_lat=pos[1],
        source=source,
        event_type=event_type,
        is_success=data.get('is_success', True),
        exception_id=data.get('exception_id'),
    )
    db.session.add(checkin)

    if task:
        if event_type == 'start' and task.status == 'pending':
            task.status = 'running'
            task.started_at = datetime.now(timezone.utc)
        elif event_type == 'finish':
            task.status = 'completed'
            task.finished_at = datetime.now(timezone.utc)
            if task.started_at:
                task.execution_time = int((task.finished_at - task.started_at).total_seconds())
        elif event_type == 'checkpoint':
            route_points = PatrolRoutePoint.query.filter_by(route_id=task.route_id).all()
            expected_cp_ids = set(rp.checkpoint_id for rp in route_points)

            all_checkpoint_checkins = [c for c in task.checkins if c.event_type == 'checkpoint'] + [checkin]
            checked_cp_ids = set(c.checkpoint_id for c in all_checkpoint_checkins)

            if expected_cp_ids:
                pct = len(checked_cp_ids & expected_cp_ids) / len(expected_cp_ids) * 100
                task.completion_pct = round(pct, 2)

            if expected_cp_ids <= checked_cp_ids:
                task.status = 'completed'
                task.finished_at = datetime.now(timezone.utc)
                if task.started_at:
                    task.execution_time = int((task.finished_at - task.started_at).total_seconds())
            else:
                if task.status == 'pending':
                    task.status = 'running'
                    task.started_at = datetime.now(timezone.utc)

    db.session.commit()
    return jsonify(checkin.to_dict()), 201


# ── Patrol Exceptions ─────────────────────────────────────────

@bp.route('/api/patrol/exceptions', methods=['GET'])
def list_patrol_exceptions():
    q = PatrolException.query.filter(PatrolException.deleted_at.is_(None))
    if request.args.get('project_id'):
        # Filter via task → project_id
        pid = int(request.args['project_id'])
        task_ids = [t.id for t in PatrolTask.query.filter_by(project_id=pid).all()]
        q = q.filter(PatrolException.task_id.in_(task_ids)) if task_ids else q.filter(db.false())
    # 按 user scope 限定:task.project_id 在可见项目内
    task_subq = apply_project_scope(
        PatrolTask.query.with_entities(PatrolTask.id), PatrolTask.project_id
    )
    q = q.filter(PatrolException.task_id.in_(task_subq))
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])
    if request.args.get('exception_type'):
        q = q.filter_by(exception_type=request.args['exception_type'])
    if request.args.get('task_id'):
        q = q.filter_by(task_id=int(request.args['task_id']))
    if request.args.get('reporter_id'):
        q = q.filter_by(reporter_id=int(request.args['reporter_id']))
    return jsonify([e.to_dict() for e in q.order_by(PatrolException.id.desc()).all()])


@bp.route('/api/patrol/exceptions/<int:eid>', methods=['GET'])
def get_patrol_exception(eid):
    e = PatrolException.query.filter_by(id=eid).filter(PatrolException.deleted_at.is_(None)).first_or_404()
    return jsonify(e.to_dict())


@bp.route('/api/patrol/exceptions', methods=['POST'])
@login_required
def create_patrol_exception():
    data = request.get_json()
    pos = data.get('pos', [None, None])
    exc = PatrolException(
        task_id=data.get('task_id'),
        reporter_id=data.get('reporter_id'),
        exception_type=data.get('exception_type', 'other'),
        location_desc=data.get('location_desc'),
        photos=data.get('photos'),
        remark=data.get('remark'),
        area_id=data.get('area_id'),
        floor_id=data.get('floor_id'),
        position_lng=pos[0] if pos else None,
        position_lat=pos[1] if pos else None,
        status=data.get('status', 'pending'),
    )
    db.session.add(exc)
    db.session.flush()
    type_label = exc.exception_type or '其他'
    notify_admins('patrol', f'巡更异常上报：{type_label}',
                  exc.remark or f'{type_label}异常',
                  ref_type='patrol_exception', ref_id=exc.id)
    db.session.commit()
    return jsonify(exc.to_dict()), 201


@bp.route('/api/patrol/exceptions/<int:eid>', methods=['PUT'])
@login_required
def update_patrol_exception(eid):
    exc = PatrolException.query.filter_by(id=eid).filter(PatrolException.deleted_at.is_(None)).first_or_404()
    data = request.get_json()
    for key in ('exception_type', 'location_desc', 'photos', 'remark',
                'area_id', 'floor_id', 'status', 'resolution_note'):
        if key in data:
            setattr(exc, key, data[key])
    if 'pos' in data and data['pos']:
        exc.position_lng, exc.position_lat = data['pos']
    db.session.commit()
    return jsonify(exc.to_dict())


@bp.route('/api/patrol/exceptions/<int:eid>/resolve', methods=['POST'])
@login_required
def resolve_patrol_exception(eid):
    from flask_jwt_extended import get_jwt_identity
    exc = PatrolException.query.filter_by(id=eid).filter(PatrolException.deleted_at.is_(None)).first_or_404()
    data = request.get_json() or {}
    exc.status = 'resolved'
    exc.resolved_at = datetime.now(timezone.utc)
    try:
        exc.resolved_by = int(get_jwt_identity())
    except (TypeError, ValueError):
        pass
    if 'resolution_note' in data:
        exc.resolution_note = data['resolution_note']
    db.session.commit()
    return jsonify(exc.to_dict())


@bp.route('/api/patrol/exceptions/<int:eid>', methods=['DELETE'])
@login_required
def delete_patrol_exception(eid):
    exc = PatrolException.query.filter_by(id=eid).filter(PatrolException.deleted_at.is_(None)).first_or_404()
    exc.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


# ── Patrol Stats ──────────────────────────────────────────────

@bp.route('/api/patrol/stats', methods=['GET'])
def patrol_stats():
    target_date = request.args.get('date')
    if target_date:
        target_date = date_type.fromisoformat(target_date)
    else:
        target_date = project_today()

    ensure_daily_tasks(target_date)
    update_overdue_tasks(target_date)

    today_tasks = PatrolTask.query.filter_by(task_date=target_date).all()

    total = len(today_tasks)
    completed = sum(1 for t in today_tasks if t.status == 'completed')
    running = sum(1 for t in today_tasks if t.status == 'running')
    overdue = sum(1 for t in today_tasks if t.status == 'overdue')
    pending = sum(1 for t in today_tasks if t.status == 'pending')

    today_task_ids = [t.id for t in today_tasks]
    today_checkins = PatrolCheckin.query.filter(
        PatrolCheckin.task_id.in_(today_task_ids),
        PatrolCheckin.event_type == 'checkpoint',
    ).all() if today_task_ids else []

    total_checkpoints = 0
    for t in today_tasks:
        total_checkpoints += PatrolRoutePoint.query.filter_by(route_id=t.route_id).count()

    checked_checkpoints = len(today_checkins)

    cumulative_tasks = PatrolTask.query.count()
    cumulative_checkins = PatrolCheckin.query.filter_by(event_type='checkpoint').count()

    pending_exceptions = PatrolException.query.filter(
        PatrolException.deleted_at.is_(None),
        PatrolException.status == 'pending',
    ).count()

    return jsonify({
        'today': {
            'total_tasks': total,
            'completed': completed,
            'running': running,
            'overdue': overdue,
            'pending': pending,
            'total_checkpoints': total_checkpoints,
            'checked_checkpoints': checked_checkpoints,
        },
        'cumulative': {
            'total_tasks': cumulative_tasks,
            'total_checkins': cumulative_checkins,
            'pending_exceptions': pending_exceptions,
        },
    })
