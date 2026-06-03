from datetime import datetime, date, timezone
from flask import Blueprint, request, jsonify
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models import Personnel, DeviceBinding
from app.utils.auth import login_required
from app.utils.data_scope import apply_project_scope


def _sync_binding_for_personnel(personnel_id: int, target_device_id):
    """兼容层: 老接口把 bound_device_id 写在 personnel 上, 新世界写到 device_bindings.

    逻辑:
      - target_device_id 为 None/0: 解除该人员所有活动绑定
      - target_device_id 有值: 若已有该设备的活动绑定则无事, 否则新建一条;
        并解除该 personnel 在同一设备以外的其它活动绑定 (向后兼容: 老接口仍是 1:1 概念)

    NOTE: 新前端走 /api/device-bindings, 不再经由此函数。
    """
    if target_device_id in (None, 0, '', '0'):
        active = DeviceBinding.query.filter_by(
            personnel_id=personnel_id, unbound_at=None,
        ).all()
        for b in active:
            b.unbound_at = datetime.now(timezone.utc)
        return

    tgt = int(target_device_id)
    # 解除该人员其它活动绑定 (保持老"1 人 1 机"语义)
    others = DeviceBinding.query.filter_by(
        personnel_id=personnel_id, unbound_at=None,
    ).filter(DeviceBinding.device_id != tgt).all()
    for b in others:
        b.unbound_at = datetime.now(timezone.utc)
    # 若该设备已被别人绑: 解除 (免冲突)
    conflict = DeviceBinding.query.filter_by(
        device_id=tgt, unbound_at=None,
    ).filter(DeviceBinding.personnel_id != personnel_id).all()
    for b in conflict:
        b.unbound_at = datetime.now(timezone.utc)
    # 若当前人员-设备对已有活动绑定则无事, 否则新建
    exists = DeviceBinding.query.filter_by(
        personnel_id=personnel_id, device_id=tgt, unbound_at=None,
    ).first()
    if not exists:
        db.session.add(DeviceBinding(
            personnel_id=personnel_id, device_id=tgt,
        ))


def _parse_birthday(value):
    if not value:
        return None
    if isinstance(value, date):
        return value
    return datetime.strptime(value, '%Y-%m-%d').date()

bp = Blueprint('personnel', __name__)

# Phase 6: indoor_pos 校验 (契约 v1)
def _validate_indoor_floor(floor_id, indoor):
    if not indoor:
        return None
    if not floor_id:
        return ('indoor_pos requires floor_id', 400)
    from app.models.area import Floor
    floor = Floor.query.filter_by(id=floor_id).filter(Floor.deleted_at.is_(None)).first()
    if not floor:
        return (f'Floor {floor_id} not found', 404)
    if floor.scale is None:
        return ('Floor has no scale calibration. Calibrate scale before writing indoor_pos.', 400)
    return None


# 2026-05-25 重构: 部门必填 + 与人员 project 一致 (组织构建唯一数据源)
def _validate_department(department_id, project_id=None):
    if department_id in (None, '', 0):
        return ('department_id is required', 400)
    from app.models.org import Department
    dep = Department.query.filter_by(id=int(department_id)).filter(Department.deleted_at.is_(None)).first()
    if not dep:
        return (f'Department {department_id} not found', 404)
    if project_id is not None and dep.project_id != project_id:
        return ('Department does not belong to the same project as personnel', 400)
    return None


@bp.route('/api/personnel', methods=['GET'])
def list_personnel():
    # DDP-S2: 下沉到 personnel_facade.list_personnel
    from app.services import personnel_facade
    online_param = request.args.get('online')
    online = None
    if online_param is not None:
        online = online_param.lower() == 'true'
    result = personnel_facade.list_personnel(
        project_id=request.args.get('project_id', type=int),
        view_mode=request.args.get('view_mode', personnel_facade.VIEW_USER),
        q=request.args.get('q'),
        area_id=request.args.get('area_id', type=int),
        department_id=request.args.get('department_id', type=int),
        unassigned=(request.args.get('unassigned') == '1'),
        role=request.args.get('role'),
        status=request.args.get('status'),
        online=online,
    )
    # 位置服务中台: 给每个人员附 live_pos (其活动绑定设备的实时位置)
    _attach_live_pos(result)
    return jsonify(result)


def _attach_live_pos(result):
    """为人员列表批量附加 live_pos 字段 (2 次批查询, 无 N+1).

    result 可能是裸 list 或 {'items': [...]}; 两种都兼容。
    live_pos 取自该人员**活动绑定设备**的 device_position_current 快照,
    无活动绑定或无快照行则为 None。不改动 personnel 上的静态
    floor_id/indoor_pos_x/y 字段。
    """
    # 取出人员 dict 列表
    if isinstance(result, dict):
        people = result.get('items') or []
    elif isinstance(result, list):
        people = result
    else:
        return
    if not people:
        return

    pids = [p.get('id') for p in people if isinstance(p, dict) and p.get('id') is not None]
    if not pids:
        return

    from app.models.device import DeviceBinding
    from app.models.position import DevicePositionCurrent
    from app.models.terminal_session import TerminalSession
    from app.services.terminal_identity import resolve_personnel_for_device

    # 候选设备 = 这些人的活动绑定设备 ∪ 活动登录会话设备
    cand_dev_ids = set()
    for b in (DeviceBinding.query
              .filter(DeviceBinding.personnel_id.in_(pids))
              .filter(DeviceBinding.unbound_at.is_(None)).all()):
        if b.device_id is not None:
            cand_dev_ids.add(b.device_id)
    for s in (TerminalSession.query
              .filter(TerminalSession.personnel_id.in_(pids))
              .filter(TerminalSession.logout_at.is_(None)).all()):
        if s.device_id is not None:
            cand_dev_ids.add(s.device_id)

    # 归属: 每个设备由 resolver 决定属于谁 (登录会话优先→回退预设). 反查成 pid->dev.
    pid_to_devid = {}
    for dev_id in cand_dev_ids:
        owner = resolve_personnel_for_device(dev_id)
        if owner is not None:
            pid_to_devid[owner] = dev_id
    dev_ids = list(cand_dev_ids)

    # 批查询 2: device_position_current
    pos_by_dev = {}
    if dev_ids:
        rows = (DevicePositionCurrent.query
                .filter(DevicePositionCurrent.device_id.in_(dev_ids))
                .all())
        for r in rows:
            pos_by_dev[r.device_id] = r

    for p in people:
        if not isinstance(p, dict):
            continue
        live = None
        dev_id = pid_to_devid.get(p.get('id'))
        if dev_id is not None:
            r = pos_by_dev.get(dev_id)
            if r is not None:
                live = {
                    'device_id': r.device_id,
                    'mode': r.mode,
                    'area_id': r.area_id,
                    'floor_id': r.floor_id,
                    'indoor_pos_x': r.indoor_x,
                    'indoor_pos_y': r.indoor_y,
                    'nearest_beacon_id': r.nearest_beacon_id,
                    'is_stale': r.is_stale,
                    'ts': r.ts.isoformat() if r.ts else None,
                }
        p['live_pos'] = live


@bp.route('/api/personnel', methods=['POST'])
@login_required
def create_personnel():
    data = request.get_json()
    pos = data.get('pos', [None, None])
    indoor = data.get('indoorPos')
    err = _validate_indoor_floor(data.get('floor_id'), indoor)
    if err:
        return jsonify({'error': err[0]}), err[1]
    # project_id: 本地单项目, 若调用方未传则自动归到唯一项目
    from app.models.org import Project
    pid = data.get('project_id')
    if not pid:
        anchor = Project.query.filter(Project.deleted_at.is_(None)).order_by(Project.id.asc()).first()
        pid = anchor.id if anchor else None
    err = _validate_department(data.get('department_id'), project_id=pid)
    if err:
        return jsonify({'error': err[0]}), err[1]

    p = Personnel(
        name=data['name'],
        nickname=data.get('nickname'),
        avatar=data.get('avatar'),
        phone=data.get('phone'),
        email=data.get('email'),
        gender=data.get('gender'),
        age=data.get('age'),
        birthday=_parse_birthday(data.get('birthday')),
        employee_id=data.get('employee_id'),
        role=data.get('role', 'engineer'),
        status=data.get('status', 'active'),
        remark=data.get('remark'),
        department_id=data.get('department_id'),
        title=data.get('title') or '',
        location_desc=data.get('location_desc'),
        position_lng=pos[0], position_lat=pos[1],
        area_id=data.get('area_id'),
        floor_id=data.get('floor_id'),
        indoor_pos_x=indoor[0] if indoor else None,
        indoor_pos_y=indoor[1] if indoor else None,
        is_online=data.get('online', False),
        project_id=pid,
    )
    # 终端登录凭证 (可选)
    tu = data.get('terminal_username')
    if tu is not None:
        tu = tu.strip() or None
    p.terminal_username = tu
    tp = data.get('terminal_password', '')
    if tp:
        p.set_terminal_password(tp)
    db.session.add(p)
    try:
        db.session.flush()  # 获得 p.id 供 binding 使用
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'terminal_username_taken'}), 400
    # 兼容老前端: 若传了 bound_device_id, 转写到 device_bindings
    if 'bound_device_id' in data:
        _sync_binding_for_personnel(p.id, data.get('bound_device_id'))
    db.session.commit()
    return jsonify(p.to_dict()), 201


@bp.route('/api/personnel/<int:pid>', methods=['PUT'])
@login_required
def update_personnel(pid):
    p = Personnel.query.filter_by(id=pid).filter(Personnel.deleted_at.is_(None)).first_or_404()
    data = request.get_json()
    if 'department_id' in data:
        err = _validate_department(data.get('department_id'), project_id=p.project_id)
        if err:
            return jsonify({'error': err[0]}), err[1]
    for key in (
        'name', 'nickname', 'avatar', 'department_id', 'title',
        'location_desc',
        'is_online', 'phone', 'email', 'gender', 'age', 'employee_id',
        'role', 'status', 'remark',
    ):
        if key in data:
            setattr(p, key, data[key])
    if 'birthday' in data:
        p.birthday = _parse_birthday(data['birthday'])
    if 'bound_device_id' in data:
        _sync_binding_for_personnel(p.id, data.get('bound_device_id'))
    if 'online' in data:
        p.is_online = data['online']
    if 'pos' in data:
        p.position_lng, p.position_lat = data['pos']
    if 'area_id' in data:
        p.area_id = data['area_id']
    if 'floor_id' in data:
        p.floor_id = data['floor_id']
    if 'indoorPos' in data:
        err = _validate_indoor_floor(data.get('floor_id', p.floor_id), data['indoorPos'])
        if err:
            return jsonify({'error': err[0]}), err[1]
        ip = data['indoorPos']
        p.indoor_pos_x = ip[0] if ip else None
        p.indoor_pos_y = ip[1] if ip else None
    # 终端登录凭证 (可选)
    if 'terminal_username' in data:
        tu = data['terminal_username']
        p.terminal_username = tu.strip() or None if tu is not None else None
    tp = data.get('terminal_password', '')
    if tp:
        p.set_terminal_password(tp)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({'error': 'terminal_username_taken'}), 400
    return jsonify(p.to_dict())


@bp.route('/api/personnel/<int:pid>', methods=['DELETE'])
@login_required
def delete_personnel(pid):
    p = Personnel.query.filter_by(id=pid).filter(Personnel.deleted_at.is_(None)).first_or_404()
    p.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})
