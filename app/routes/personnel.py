from datetime import datetime, date, timezone
from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import Personnel
from app.utils.auth import login_required
from app.utils.data_scope import apply_project_scope


def _parse_birthday(value):
    if not value:
        return None
    if isinstance(value, date):
        return value
    return datetime.strptime(value, '%Y-%m-%d').date()

bp = Blueprint('personnel', __name__)


@bp.route('/api/personnel', methods=['GET'])
def list_personnel():
    q = Personnel.query.filter(Personnel.deleted_at.is_(None))
    if request.args.get('project_id'):
        q = q.filter_by(project_id=int(request.args['project_id']))
    q = apply_project_scope(q, Personnel.project_id)
    if request.args.get('q'):
        q = q.filter(Personnel.name.ilike(f"%{request.args['q']}%"))
    if request.args.get('area_id'):
        q = q.filter_by(area_id=int(request.args['area_id']))
    if request.args.get('department'):
        q = q.filter_by(department=request.args['department'])
    if request.args.get('role'):
        q = q.filter_by(role=request.args['role'])
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])
    if request.args.get('online') is not None:
        q = q.filter_by(is_online=request.args['online'].lower() == 'true')
    return jsonify([p.to_dict() for p in q.all()])


@bp.route('/api/personnel', methods=['POST'])
@login_required
def create_personnel():
    data = request.get_json()
    pos = data.get('pos', [None, None])
    indoor = data.get('indoorPos')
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
        department=data.get('department'),
        location_desc=data.get('location_desc'),
        position_lng=pos[0], position_lat=pos[1],
        area_id=data.get('area_id'),
        floor_id=data.get('floor_id'),
        indoor_pos_x=indoor[0] if indoor else None,
        indoor_pos_y=indoor[1] if indoor else None,
        is_online=data.get('online', False),
        bound_device_id=data.get('bound_device_id'),
        project_id=data.get('project_id'),
    )
    db.session.add(p)
    db.session.commit()
    return jsonify(p.to_dict()), 201


@bp.route('/api/personnel/<int:pid>', methods=['PUT'])
@login_required
def update_personnel(pid):
    p = Personnel.query.filter_by(id=pid).filter(Personnel.deleted_at.is_(None)).first_or_404()
    data = request.get_json()
    for key in (
        'name', 'nickname', 'avatar', 'department', 'location_desc',
        'is_online', 'phone', 'email', 'gender', 'age', 'employee_id',
        'role', 'status', 'remark',
    ):
        if key in data:
            setattr(p, key, data[key])
    if 'birthday' in data:
        p.birthday = _parse_birthday(data['birthday'])
    if 'bound_device_id' in data:
        p.bound_device_id = data['bound_device_id']
    if 'online' in data:
        p.is_online = data['online']
    if 'pos' in data:
        p.position_lng, p.position_lat = data['pos']
    if 'area_id' in data:
        p.area_id = data['area_id']
    if 'floor_id' in data:
        p.floor_id = data['floor_id']
    if 'indoorPos' in data:
        ip = data['indoorPos']
        p.indoor_pos_x = ip[0] if ip else None
        p.indoor_pos_y = ip[1] if ip else None
    db.session.commit()
    return jsonify(p.to_dict())


@bp.route('/api/personnel/<int:pid>', methods=['DELETE'])
@login_required
def delete_personnel(pid):
    p = Personnel.query.filter_by(id=pid).filter(Personnel.deleted_at.is_(None)).first_or_404()
    p.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})
