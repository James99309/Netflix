"""Excel export endpoints for work orders, alarms, and patrol tasks."""

from datetime import datetime

from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models import (
    WorkOrder, Alarm, AlarmCode, Device, User, Personnel,
    PatrolTask, PatrolRoute,
)
from app.utils.auth import login_required
from app.utils.export import export_xlsx

bp = Blueprint('export', __name__)

STATUS_LABELS = {
    0: '待处理', 1: '执行中', 2: '待验收',
    3: '已驳回', 4: '已完成', 5: '已取消',
}
TYPE_LABELS = {0: '维修工单', 1: '维保工单'}

ALARM_STATUS = {
    'triggered': '已触发', 'acknowledged': '已认领', 'processing': '处理中',
    'resolved': '已恢复', 'closed': '已关闭', 'ignored': '已忽略',
    # 老字段兼容 (B.7 迁移前老数据)
    'pending': '未处理', 'handled': '已处理',
}
TASK_STATUS = {
    'pending': '待执行', 'running': '执行中', 'completed': '已完成',
    'cancelled': '已取消', 'overdue': '已逾期',
}


def _fmt(dt):
    if not dt:
        return ''
    if isinstance(dt, str):
        return dt.replace('T', ' ').split('.')[0]
    return dt.strftime('%Y-%m-%d %H:%M:%S')


# ── Work Order Export ────────────────────────────────────────

@bp.route('/api/work-orders/export', methods=['GET'])
@login_required
def export_work_orders():
    q = WorkOrder.query.filter(WorkOrder.deleted_at.is_(None))

    pid = request.args.get('project_id', type=int)
    if pid is not None:
        q = q.filter(WorkOrder.project_id == pid)
    t = request.args.get('type', type=int)
    if t is not None:
        q = q.filter(WorkOrder.type == t)
    status = request.args.get('status')
    if status is not None:
        vals = [int(s) for s in status.split(',') if s.strip().isdigit()]
        if vals:
            q = q.filter(WorkOrder.status.in_(vals))
    since = request.args.get('since')
    if since:
        q = q.filter(WorkOrder.created_at >= since)
    until = request.args.get('until')
    if until:
        q = q.filter(WorkOrder.created_at <= until)

    orders = q.order_by(WorkOrder.created_at.desc()).limit(5000).all()

    # Resolve personnel names
    pids = set()
    for o in orders:
        for pid in (o.personnel_ids or []):
            pids.add(pid)
    p_map = {}
    if pids:
        p_map = {p.id: p.name for p in Personnel.query.filter(Personnel.id.in_(pids)).all()}

    def personnel_names(row):
        return ', '.join(p_map.get(pid, str(pid)) for pid in (row.get('_obj').personnel_ids or []))

    rows = []
    for o in orders:
        rows.append({
            '_obj': o,
            'order_no': o.order_no,
            'name': o.name,
            'type_label': TYPE_LABELS.get(o.type, ''),
            'status_label': STATUS_LABELS.get(o.status, ''),
            'description': o.description or '',
            'created_by': o.created_by or '',
            'created_at': _fmt(o.created_at),
            'started_at': _fmt(o.started_at),
            'finished_at': _fmt(o.finished_at),
            'audit_remarks': o.audit_remarks or '',
        })

    columns = [
        ('工单编号', 'order_no'),
        ('工单名称', 'name'),
        ('类型', 'type_label'),
        ('状态', 'status_label'),
        ('执行人员', personnel_names),
        ('描述', 'description'),
        ('创建人', 'created_by'),
        ('创建时间', 'created_at'),
        ('开始时间', 'started_at'),
        ('完成时间', 'finished_at'),
        ('驳回原因', 'audit_remarks'),
    ]

    ts = datetime.now().strftime('%Y%m%d%H%M%S')
    return export_xlsx(columns, rows, filename=f'工单列表_{ts}.xlsx', sheet_name='工单')


# ── Alarm Export ─────────────────────────────────────────────

@bp.route('/api/alarms/export', methods=['GET'])
@login_required
def export_alarms():
    q = Alarm.query

    pid = request.args.get('project_id', type=int)
    if pid is not None:
        q = q.filter(Alarm.project_id == pid)
    if request.args.get('status'):
        statuses = [s for s in request.args['status'].split(',') if s]
        q = q.filter(Alarm.status.in_(statuses))
    if request.args.get('alarm_type'):
        q = q.filter(Alarm.alarm_type == request.args['alarm_type'])
    if request.args.get('device_id'):
        q = q.filter(Alarm.device_id == int(request.args['device_id']))
    if request.args.get('since'):
        q = q.filter(Alarm.created_at >= request.args['since'])
    if request.args.get('until'):
        q = q.filter(Alarm.created_at <= request.args['until'])

    alarms = q.order_by(Alarm.created_at.desc()).limit(5000).all()

    dev_ids = {a.device_id for a in alarms if a.device_id}
    dev_map = {d.id: d for d in Device.query.filter(Device.id.in_(dev_ids)).all()} if dev_ids else {}
    user_ids = {a.handled_by for a in alarms if a.handled_by}
    user_map = {u.id: u for u in User.query.filter(User.id.in_(user_ids)).all()} if user_ids else {}
    code_map = {c.code: c for c in AlarmCode.query.all()}

    rows = []
    for a in alarms:
        dev = dev_map.get(a.device_id)
        u = user_map.get(a.handled_by)
        code = code_map.get(a.alarm_type)
        rows.append({
            'alarm_name': a.alarm_name or '',
            'alarm_type': a.alarm_type,
            'level': code.level if code else '',
            'device_name': dev.name if dev else '',
            'device_type': dev.device_type if dev else '',
            'location_desc': a.location_desc or '',
            'status': ALARM_STATUS.get(a.status, a.status),
            'alarm_times': a.alarm_times,
            'created_at': _fmt(a.created_at),
            'handled_by_name': (u.realname or u.account) if u else '',
            'handled_at': _fmt(a.handled_at),
            'handle_note': a.handle_note or '',
        })

    columns = [
        ('告警名称', 'alarm_name'),
        ('告警类型', 'alarm_type'),
        ('告警级别', 'level'),
        ('设备名称', 'device_name'),
        ('设备类型', 'device_type'),
        ('位置', 'location_desc'),
        ('状态', 'status'),
        ('告警次数', 'alarm_times'),
        ('告警时间', 'created_at'),
        ('处理人', 'handled_by_name'),
        ('处理时间', 'handled_at'),
        ('处理说明', 'handle_note'),
    ]

    ts = datetime.now().strftime('%Y%m%d%H%M%S')
    return export_xlsx(columns, rows, filename=f'告警列表_{ts}.xlsx', sheet_name='告警')


# ── Patrol Task Export ───────────────────────────────────────

@bp.route('/api/patrol/tasks/export', methods=['GET'])
@login_required
def export_patrol_tasks():
    q = PatrolTask.query

    pid = request.args.get('project_id', type=int)
    if pid is not None:
        q = q.filter(PatrolTask.project_id == pid)
    if request.args.get('status'):
        q = q.filter(PatrolTask.status == request.args['status'])
    if request.args.get('route_id'):
        q = q.filter(PatrolTask.route_id == int(request.args['route_id']))
    if request.args.get('since'):
        q = q.filter(PatrolTask.task_date >= request.args['since'])
    if request.args.get('until'):
        q = q.filter(PatrolTask.task_date <= request.args['until'])

    tasks = q.order_by(PatrolTask.task_date.desc(), PatrolTask.time_start.desc()).limit(5000).all()

    # Resolve route names + member names
    route_ids = {t.route_id for t in tasks if t.route_id}
    route_map = {r.id: r for r in PatrolRoute.query.filter(PatrolRoute.id.in_(route_ids)).all()} if route_ids else {}

    pids = set()
    for t in tasks:
        for pid in (t.member_ids or []):
            pids.add(pid)
    p_map = {p.id: p.name for p in Personnel.query.filter(Personnel.id.in_(pids)).all()} if pids else {}

    rows = []
    for t in tasks:
        route = route_map.get(t.route_id)
        members = ', '.join(p_map.get(pid, str(pid)) for pid in (t.member_ids or []))
        rows.append({
            'name': t.name,
            'route_name': route.name if route else '',
            'member_names': members,
            'task_date': t.task_date.isoformat() if t.task_date else '',
            'time_range': f'{t.time_start}-{t.time_end}',
            'status': TASK_STATUS.get(t.status, t.status),
            'completion_pct': f'{float(t.completion_pct):.0f}%' if t.completion_pct is not None else '',
            'started_at': _fmt(t.started_at),
            'finished_at': _fmt(t.finished_at),
        })

    columns = [
        ('任务名称', 'name'),
        ('巡更路线', 'route_name'),
        ('巡更人员', 'member_names'),
        ('任务日期', 'task_date'),
        ('时间段', 'time_range'),
        ('状态', 'status'),
        ('完成率', 'completion_pct'),
        ('开始时间', 'started_at'),
        ('完成时间', 'finished_at'),
    ]

    ts = datetime.now().strftime('%Y%m%d%H%M%S')
    return export_xlsx(columns, rows, filename=f'巡更任务_{ts}.xlsx', sheet_name='巡更任务')
