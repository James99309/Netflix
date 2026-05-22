from datetime import datetime, timezone

from flask import Blueprint, request, jsonify
from sqlalchemy import cast, String, text

from app.extensions import db
from app.models import (
    WorkOrder, WorkOrderAlarmItem, WorkOrderMaintenanceItem, WorkOrderHistory,
    Alarm, Device, Personnel,
)
from app.models.user import User
from app.utils.auth import login_required
from app.utils.data_scope import apply_project_scope
from app.utils.notification import notify_admins
from app.utils.timezone_helper import project_now  # Sprint -1: timezone refactor

bp = Blueprint('workorders', __name__)


# ── Helpers ───────────────────────────────────────────────────

def _utcnow():
    return datetime.now(timezone.utc)


def _generate_order_no():
    today_str = project_now().strftime('%Y%m%d')  # Sprint -1: project tz, not UTC
    prefix = f'GD{today_str}'
    rows = db.session.execute(
        text("SELECT id FROM work_orders WHERE order_no LIKE :p FOR UPDATE"),
        {'p': f'{prefix}%'},
    ).fetchall()
    seq = len(rows) + 1
    return f'{prefix}{seq:03d}'


MAINTENANCE_TYPES = {
    1: '设备清灰', 2: '设备运行检查', 3: '设备指标测试', 4: '通话质量测试',
}

STATUS_LABELS = {
    0: '待处理', 1: '执行中', 2: '待验收',
    3: '已驳回', 4: '已完成', 5: '已取消',
}


def _get_current_user():
    from flask_jwt_extended import get_jwt_identity
    uid = get_jwt_identity()
    return User.query.get(uid)


def _record_history(order, title, user_name):
    db.session.add(WorkOrderHistory(
        order_id=order.id,
        title=title,
        created_by=user_name,
    ))


def _build_personnel_map(orders):
    pids = set()
    for o in orders:
        for pid in (o.personnel_ids or []):
            pids.add(pid)
    if not pids:
        return {}
    rows = Personnel.query.filter(Personnel.id.in_(pids)).all()
    return {p.id: p for p in rows}


def _build_device_map(items):
    dids = {i.device_id for i in items if i.device_id}
    if not dids:
        return {}
    rows = Device.query.filter(Device.id.in_(dids)).all()
    return {d.id: d for d in rows}


# ── Stats ─────────────────────────────────────────────────────

@bp.route('/api/work-orders/stats', methods=['GET'])
@login_required
def work_order_stats():
    base = WorkOrder.query.filter(WorkOrder.deleted_at.is_(None))
    pid = request.args.get('project_id', type=int)
    if pid is not None:
        base = base.filter(WorkOrder.project_id == pid)
    base = apply_project_scope(base, WorkOrder.project_id)
    t = request.args.get('type', type=int)
    if t is not None:
        base = base.filter(WorkOrder.type == t)
    counts = {}
    for status_val in range(6):
        counts[status_val] = base.filter(WorkOrder.status == status_val).count()
    return jsonify({
        'pending': counts[0],
        'in_progress': counts[1] + counts[2] + counts[3],
        'completed': counts[4],
        'cancelled': counts[5],
        'total': sum(counts.values()),
        'detail': counts,
    })


# ── List ──────────────────────────────────────────────────────

@bp.route('/api/work-orders', methods=['GET'])
@login_required
def list_work_orders():
    q = WorkOrder.query.filter(WorkOrder.deleted_at.is_(None))

    project_id = request.args.get('project_id', type=int)
    if project_id is not None:
        q = q.filter(WorkOrder.project_id == project_id)
    q = apply_project_scope(q, WorkOrder.project_id)

    t = request.args.get('type', type=int)
    if t is not None:
        q = q.filter(WorkOrder.type == t)

    status = request.args.get('status')
    if status is not None:
        vals = [int(s) for s in status.split(',') if s.strip().isdigit()]
        if vals:
            q = q.filter(WorkOrder.status.in_(vals))

    keyword = request.args.get('q', '').strip()
    if keyword:
        like = f'%{keyword}%'
        q = q.filter(db.or_(WorkOrder.order_no.ilike(like), WorkOrder.name.ilike(like)))

    pid = request.args.get('personnel_id', type=int)
    if pid is not None:
        q = q.filter(cast(WorkOrder.personnel_ids, String).like(f'%{pid}%'))

    since = request.args.get('since')
    if since:
        q = q.filter(WorkOrder.created_at >= since)
    until = request.args.get('until')
    if until:
        q = q.filter(WorkOrder.created_at <= until)

    q = q.order_by(WorkOrder.created_at.desc())
    page = max(1, request.args.get('page', 1, type=int))
    page_size = min(200, max(1, request.args.get('page_size', 20, type=int)))
    total = q.count()
    orders = q.offset((page - 1) * page_size).limit(page_size).all()

    p_map = _build_personnel_map(orders)
    return jsonify({
        'items': [o.to_dict(personnel_map=p_map) for o in orders],
        'total': total,
        'page': page,
        'page_size': page_size,
    })


# ── Detail ────────────────────────────────────────────────────

@bp.route('/api/work-orders/<int:oid>', methods=['GET'])
@login_required
def get_work_order(oid):
    order = WorkOrder.query.filter_by(id=oid).filter(WorkOrder.deleted_at.is_(None)).first()
    if not order:
        return jsonify({'error': '工单不存在'}), 404

    p_map = _build_personnel_map([order])
    d = order.to_dict(personnel_map=p_map)

    a_items = WorkOrderAlarmItem.query.filter_by(order_id=oid).all()
    dev_map = _build_device_map(a_items)
    d['alarm_items'] = [i.to_dict(device_map=dev_map) for i in a_items]

    m_items = WorkOrderMaintenanceItem.query.filter_by(order_id=oid).all()
    d['maintenance_items'] = [i.to_dict() for i in m_items]

    hist = WorkOrderHistory.query.filter_by(order_id=oid).order_by(WorkOrderHistory.created_at.desc()).all()
    d['history'] = [h.to_dict() for h in hist]

    return jsonify(d)


# ── Unlinked alarms (for create repair order) ────────────────

@bp.route('/api/work-orders/unlinked-alarms', methods=['GET'])
@login_required
def unlinked_alarms():
    linked_alarm_ids = (
        db.session.query(WorkOrderAlarmItem.alarm_id)
        .join(WorkOrder, WorkOrder.id == WorkOrderAlarmItem.order_id)
        .filter(WorkOrder.status.notin_([4, 5]))
        .filter(WorkOrder.deleted_at.is_(None))
        .subquery()
    )
    q = Alarm.query.filter(
        Alarm.status.in_(['triggered', 'acknowledged', 'processing']),
        ~Alarm.id.in_(db.session.query(linked_alarm_ids)),
    )
    alarms = q.order_by(Alarm.created_at.desc()).all()
    dev_ids = {a.device_id for a in alarms if a.device_id}
    dev_map = {}
    if dev_ids:
        dev_map = {d.id: d for d in Device.query.filter(Device.id.in_(dev_ids)).all()}
    return jsonify([a.to_dict(device_map=dev_map) for a in alarms])


# ── Create ────────────────────────────────────────────────────

@bp.route('/api/work-orders', methods=['POST'])
@login_required
def create_work_order():
    data = request.get_json(silent=True) or {}
    order_type = data.get('type')
    name = (data.get('name') or '').strip()
    if order_type not in (0, 1):
        return jsonify({'error': 'type 必须为 0(维修) 或 1(维保)'}), 400
    if not name:
        return jsonify({'error': '工单名称不能为空'}), 400

    user = _get_current_user()
    personnel_ids = data.get('personnel_ids') or []

    order = WorkOrder(
        order_no=_generate_order_no(),
        type=order_type,
        name=name,
        description=data.get('description'),
        personnel_ids=personnel_ids,
        created_by=user.realname or user.account,
        project_id=data.get('project_id'),
    )
    db.session.add(order)
    db.session.flush()

    type_label = '维修工单' if order_type == 0 else '维保工单'

    if order_type == 0:
        alarm_ids = data.get('alarm_ids') or []
        if not alarm_ids:
            db.session.rollback()
            return jsonify({'error': '维修工单必须关联至少一条告警'}), 400
        alarms = Alarm.query.filter(Alarm.id.in_(alarm_ids)).all()
        alarm_map = {a.id: a for a in alarms}
        for aid in alarm_ids:
            alarm = alarm_map.get(aid)
            if not alarm:
                continue
            db.session.add(WorkOrderAlarmItem(
                order_id=order.id,
                alarm_id=alarm.id,
                device_id=alarm.device_id,
                alarm_info=alarm.alarm_name or alarm.alarm_type,
            ))
    else:
        m_types = data.get('maintenance_types') or []
        if not m_types:
            db.session.rollback()
            return jsonify({'error': '维保工单必须选择至少一种维保类型'}), 400
        for mt in m_types:
            if mt not in MAINTENANCE_TYPES:
                continue
            db.session.add(WorkOrderMaintenanceItem(
                order_id=order.id,
                maintenance_type=mt,
                title=MAINTENANCE_TYPES[mt],
            ))

    _record_history(order, f'{order.created_by}创建了{type_label}', order.created_by)
    notify_admins('work_order', f'新{type_label}：{name}',
                  f'{order.created_by}创建了{type_label}「{name}」',
                  ref_type='work_order', ref_id=order.id)
    db.session.commit()
    return jsonify(order.to_dict()), 201


# ── Status transition ─────────────────────────────────────────

@bp.route('/api/work-orders/<int:oid>/status', methods=['PUT'])
@login_required
def update_status(oid):
    order = WorkOrder.query.filter_by(id=oid).filter(WorkOrder.deleted_at.is_(None)).first()
    if not order:
        return jsonify({'error': '工单不存在'}), 404

    data = request.get_json(silent=True) or {}
    target = data.get('status')
    if target not in (1, 2, 3, 4, 5):
        return jsonify({'error': '无效状态'}), 400

    user = _get_current_user()
    uname = user.realname or user.account

    if target == 1:
        if order.status != 0:
            return jsonify({'error': '只有待处理的工单才能开始执行'}), 400
        if order.type == 0:
            WorkOrderAlarmItem.query.filter_by(order_id=oid).filter(
                WorkOrderAlarmItem.status == 0
            ).update({'status': 2})
        order.started_at = _utcnow()
        _record_history(order, f'{uname}开始执行工单', uname)

    elif target == 2:
        if order.status not in (1, 3):
            return jsonify({'error': '只有执行中或已驳回的工单才能提交验收'}), 400
        if order.type == 0:
            pending = WorkOrderAlarmItem.query.filter_by(order_id=oid).filter(
                WorkOrderAlarmItem.status != 1
            ).count()
            if pending > 0:
                return jsonify({'error': '维修项未全部完成，无法提交验收'}), 400
        else:
            pending = WorkOrderMaintenanceItem.query.filter_by(order_id=oid).filter(
                WorkOrderMaintenanceItem.status != 1
            ).count()
            if pending > 0:
                return jsonify({'error': '维保项未全部完成，无法提交验收'}), 400
        _record_history(order, f'{uname}提交工单验收，工单状态变更为待验收', uname)
        notify_admins('work_order', f'工单待验收：{order.name}',
                      f'{uname}提交工单「{order.name}」验收',
                      ref_type='work_order', ref_id=order.id)

    elif target == 3:
        if order.status != 2:
            return jsonify({'error': '只有待验收的工单才能驳回'}), 400
        remarks = (data.get('audit_remarks') or '').strip()
        if not remarks:
            return jsonify({'error': '驳回必须填写原因'}), 400
        order.audit_remarks = remarks
        if order.type == 0:
            WorkOrderAlarmItem.query.filter_by(order_id=oid).update({'status': 0})
        _record_history(order, f'{uname}驳回工单，原因：{remarks}', uname)
        notify_admins('work_order', f'工单已驳回：{order.name}',
                      f'{uname}驳回了工单「{order.name}」，原因：{remarks}',
                      ref_type='work_order', ref_id=order.id)

    elif target == 4:
        if order.status != 2:
            return jsonify({'error': '只有待验收的工单才能通过'}), 400
        if order.type == 0:
            a_items = WorkOrderAlarmItem.query.filter_by(order_id=oid).all()
            alarm_ids = [i.alarm_id for i in a_items if i.alarm_id]
            if alarm_ids:
                # v0.6: 工单验收通过 → 关联告警标 resolved (手动 close 可后续, 或 7d 自动 close)
                Alarm.query.filter(Alarm.id.in_(alarm_ids)).update(
                    {'status': 'resolved',
                     'handled_at': _utcnow(),
                     'recovered_at': _utcnow(),
                     'recovery_source': 'manual',
                     'handle_note': '工单验收通过自动解除'},
                    synchronize_session=False,
                )
        order.finished_at = _utcnow()
        _record_history(order, f'{uname}验收通过，工单状态变更为已完成', uname)
        notify_admins('work_order', f'工单已完成：{order.name}',
                      f'{uname}验收通过，工单「{order.name}」已完成',
                      ref_type='work_order', ref_id=order.id)

    elif target == 5:
        if order.status in (4, 5):
            return jsonify({'error': '已完成或已取消的工单不能再取消'}), 400
        if order.type == 0:
            WorkOrderAlarmItem.query.filter_by(order_id=oid).update({'status': 0})
        _record_history(order, f'{uname}取消了工单', uname)

    order.status = target
    db.session.commit()
    return jsonify(order.to_dict())


# ── Complete sub-items ────────────────────────────────────────

@bp.route('/api/work-orders/<int:oid>/alarm-items/<int:iid>/complete', methods=['PUT'])
@login_required
def complete_alarm_item(oid, iid):
    order = WorkOrder.query.filter_by(id=oid).filter(WorkOrder.deleted_at.is_(None)).first()
    if not order or order.status not in (1, 3):
        return jsonify({'error': '工单不存在或不在执行/驳回状态'}), 400
    item = WorkOrderAlarmItem.query.filter_by(id=iid, order_id=oid).first()
    if not item:
        return jsonify({'error': '维修项不存在'}), 404
    data = request.get_json(silent=True) or {}
    item.status = 1
    item.remark = data.get('remark')
    user = _get_current_user()
    uname = user.realname or user.account
    _record_history(order, f'{uname}将「{item.alarm_info}」标记为已解决', uname)
    db.session.commit()
    return jsonify(item.to_dict())


@bp.route('/api/work-orders/<int:oid>/maintenance-items/<int:iid>/complete', methods=['PUT'])
@login_required
def complete_maintenance_item(oid, iid):
    order = WorkOrder.query.filter_by(id=oid).filter(WorkOrder.deleted_at.is_(None)).first()
    if not order or order.status not in (1, 3):
        return jsonify({'error': '工单不存在或不在执行/驳回状态'}), 400
    item = WorkOrderMaintenanceItem.query.filter_by(id=iid, order_id=oid).first()
    if not item:
        return jsonify({'error': '维保项不存在'}), 404
    data = request.get_json(silent=True) or {}
    item.status = 1
    item.remark = data.get('remark')
    user = _get_current_user()
    uname = user.realname or user.account
    _record_history(order, f'{uname}将「{item.title}」标记为已完成', uname)
    db.session.commit()
    return jsonify(item.to_dict())


# ── Soft delete ───────────────────────────────────────────────

@bp.route('/api/work-orders/<int:oid>', methods=['DELETE'])
@login_required
def delete_work_order(oid):
    order = WorkOrder.query.filter_by(id=oid).filter(WorkOrder.deleted_at.is_(None)).first()
    if not order:
        return jsonify({'error': '工单不存在'}), 404
    if order.status not in (4, 5):
        return jsonify({'error': '只有已完成或已取消的工单才能删除'}), 400
    order.deleted_at = _utcnow()
    db.session.commit()
    return jsonify({'ok': True})
