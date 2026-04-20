"""组织架构端点：work_units / projects / systems."""
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.org import WorkUnit, Project, System, Department
from app.models.user import User
from app.utils.auth import login_required, role_required
from app.utils.data_scope import apply_project_scope
from app.utils.sync_code import get_or_create_sync_code

bp = Blueprint('org', __name__)


# POST/PUT 白名单字段
_WU_FIELDS = ('name', 'type', 'parent_id', 'province', 'city', 'county',
              'address', 'leader', 'contact', 'sort_order', 'tag', 'status', 'level')

_PROJ_FIELDS = ('name', 'type', 'province', 'city', 'county', 'address',
                'channel_machine_num', 'terminal_num', 'intercom_num',
                'engineering_unit_id', 'operating_unit_id',
                'sort_order', 'tag', 'status',
                'beacon_threshold_min', 'beacon_threshold_max', 'effective_time')

# _PROJ_FIELDS 中必须强制转换为 int 的字段（None / '' 视为 NULL）
_PROJ_INT_FIELDS = frozenset({
    'type', 'channel_machine_num', 'terminal_num', 'intercom_num',
    'engineering_unit_id', 'operating_unit_id',
    'sort_order', 'status',
    'beacon_threshold_min', 'beacon_threshold_max', 'effective_time',
})

# WorkUnit 类型常量
_UNIT_TYPE_ENGINEERING = 1
_UNIT_TYPE_OPERATING = 3


def _validate_parent_id(parent_id, unit_type, self_id=None):
    """Return (error_message, status_code) or (None, None) if valid."""
    if parent_id is None or parent_id == '':
        return None, None
    try:
        pid = int(parent_id)
    except (TypeError, ValueError):
        return '上级单位 ID 格式错误', 400
    if self_id is not None and pid == self_id:
        return '不能将自己设为上级单位', 400
    parent = WorkUnit.query.filter_by(id=pid).filter(WorkUnit.deleted_at.is_(None)).first()
    if not parent:
        return '上级单位不存在', 400
    if parent.type != unit_type:
        return '上级单位必须是同类型单位', 400
    return None, None


# ── Read endpoints ───────────────────────────────────────

@bp.route('/api/work_units', methods=['GET'])
@login_required
def list_work_units():
    q = WorkUnit.query.filter(WorkUnit.deleted_at.is_(None))
    type_param = request.args.get('type')
    if type_param:
        try:
            q = q.filter_by(type=int(type_param))
        except ValueError:
            return jsonify({'error': '类型参数格式错误'}), 400
    if request.args.get('q'):
        q = q.filter(WorkUnit.name.ilike(f"%{request.args['q']}%"))
    q = q.order_by(WorkUnit.sort_order.asc(), WorkUnit.id.asc())
    return jsonify([w.to_dict() for w in q.all()])


def _enrich_projects(projects):
    """批量回填 engineering_unit_name / operating_unit_name，避免 N+1。"""
    unit_ids = set()
    for p in projects:
        if p.engineering_unit_id:
            unit_ids.add(p.engineering_unit_id)
        if p.operating_unit_id:
            unit_ids.add(p.operating_unit_id)
    name_map = {}
    if unit_ids:
        rows = WorkUnit.query.filter(WorkUnit.id.in_(unit_ids)).all()
        name_map = {w.id: w.name for w in rows}
    result = []
    for p in projects:
        d = p.to_dict()
        d['engineering_unit_name'] = name_map.get(p.engineering_unit_id)
        d['operating_unit_name'] = name_map.get(p.operating_unit_id)
        result.append(d)
    return result


@bp.route('/api/projects', methods=['GET'])
@login_required
def list_projects():
    q = Project.query.filter(Project.deleted_at.is_(None))
    q = apply_project_scope(q, Project.id)

    if request.args.get('q'):
        q = q.filter(Project.name.ilike(f"%{request.args['q']}%"))

    op_id = request.args.get('operating_unit_id')
    if op_id:
        try:
            q = q.filter(Project.operating_unit_id == int(op_id))
        except ValueError:
            return jsonify({'error': '运营单位参数格式错误'}), 400

    eng_id = request.args.get('engineering_unit_id')
    if eng_id:
        try:
            q = q.filter(Project.engineering_unit_id == int(eng_id))
        except ValueError:
            return jsonify({'error': '服务单位参数格式错误'}), 400

    q = q.order_by(Project.sort_order.asc(), Project.id.asc())
    return jsonify(_enrich_projects(q.all()))


@bp.route('/api/projects/<int:pid>/systems', methods=['GET'])
@login_required
def list_project_systems(pid):
    q = System.query.filter_by(project_id=pid).filter(System.deleted_at.is_(None))
    q = q.order_by(System.sort_order.asc(), System.id.asc())
    return jsonify([s.to_dict() for s in q.all()])


# ── WorkUnit CRUD ────────────────────────────────────────

@bp.route('/api/work_units/<int:wid>', methods=['GET'])
@login_required
def get_work_unit(wid):
    w = WorkUnit.query.filter_by(id=wid).filter(WorkUnit.deleted_at.is_(None)).first()
    if not w:
        return jsonify({'error': '单位不存在'}), 404
    return jsonify(w.to_dict())


@bp.route('/api/work_units', methods=['POST'])
@role_required('admin')
def create_work_unit():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    unit_type = data.get('type')

    if not name:
        return jsonify({'error': '单位名称不能为空'}), 400
    if unit_type is None or unit_type == '':
        return jsonify({'error': '单位类型不能为空'}), 400

    try:
        unit_type = int(unit_type)
    except (TypeError, ValueError):
        return jsonify({'error': '单位类型格式错误'}), 400

    if 'parent_id' in data:
        err, status = _validate_parent_id(data['parent_id'], unit_type)
        if err:
            return jsonify({'error': err}), status

    # 同类型内名称唯一（排除已软删除）
    exists = WorkUnit.query.filter(
        WorkUnit.deleted_at.is_(None),
        WorkUnit.type == unit_type,
        WorkUnit.name == name,
    ).first()
    if exists:
        return jsonify({'error': f'同类型下已存在名称「{name}」的单位'}), 400

    payload = {k: data[k] for k in _WU_FIELDS if k in data}
    payload['name'] = name
    payload['type'] = unit_type

    w = WorkUnit(**payload)
    db.session.add(w)
    db.session.commit()
    return jsonify(w.to_dict()), 201


@bp.route('/api/work_units/<int:wid>', methods=['PUT'])
@role_required('admin')
def update_work_unit(wid):
    w = WorkUnit.query.filter_by(id=wid).filter(WorkUnit.deleted_at.is_(None)).first()
    if not w:
        return jsonify({'error': '单位不存在'}), 404

    data = request.get_json() or {}

    # 先算出更新后的 name/type 用于唯一性校验
    if 'name' in data:
        raw_name = data.get('name')
        new_name = (raw_name if isinstance(raw_name, str) else '').strip()
        if not new_name:
            return jsonify({'error': '单位名称不能为空'}), 400
    else:
        new_name = w.name

    if 'type' in data:
        try:
            new_type = int(data['type'])
        except (TypeError, ValueError):
            return jsonify({'error': '单位类型格式错误'}), 400
    else:
        new_type = w.type

    if 'parent_id' in data:
        err, status = _validate_parent_id(data['parent_id'], new_type, self_id=wid)
        if err:
            return jsonify({'error': err}), status

    # 同类型内名称唯一（排除自己、排除已软删除）
    clash = WorkUnit.query.filter(
        WorkUnit.deleted_at.is_(None),
        WorkUnit.id != wid,
        WorkUnit.type == new_type,
        WorkUnit.name == new_name,
    ).first()
    if clash:
        return jsonify({'error': f'同类型下已存在名称「{new_name}」的单位'}), 400

    for key in _WU_FIELDS:
        if key in data:
            if key == 'name':
                setattr(w, key, new_name)
            elif key == 'type':
                setattr(w, key, new_type)
            else:
                setattr(w, key, data[key])

    db.session.commit()
    return jsonify(w.to_dict())


@bp.route('/api/work_units/<int:wid>', methods=['DELETE'])
@role_required('admin')
def delete_work_unit(wid):
    w = WorkUnit.query.filter_by(id=wid).filter(WorkUnit.deleted_at.is_(None)).first()
    if not w:
        return jsonify({'error': '单位不存在'}), 404

    # 关联检查：有非软删除的项目引用该单位则拒绝
    referenced = Project.query.filter(
        Project.deleted_at.is_(None),
        db.or_(
            Project.operating_unit_id == wid,
            Project.engineering_unit_id == wid,
        ),
    ).first()
    if referenced:
        return jsonify({
            'error': f'仍有项目「{referenced.name}」关联该单位，无法删除'
        }), 400

    w.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


# ── Project CRUD ─────────────────────────────────────────

def _validate_unit(unit_id, expected_type, label):
    """unit_id 已为 int。返回 error_response 或 None。"""
    w = WorkUnit.query.filter_by(id=unit_id).filter(WorkUnit.deleted_at.is_(None)).first()
    if not w or w.type != expected_type:
        return jsonify({'error': f'{label}不存在或类型不匹配'}), 400
    return None


def _coerce_project_payload(data):
    """白名单 + int 强制转换 + 空值归一。
    返回 (payload_dict, None) 或 (None, error_response)。"""
    payload = {}
    for key in _PROJ_FIELDS:
        if key not in data:
            continue
        raw = data[key]
        if key in _PROJ_INT_FIELDS:
            if raw is None or raw == '':
                payload[key] = None
            else:
                try:
                    payload[key] = int(raw)
                except (TypeError, ValueError):
                    return None, (jsonify({'error': f'{key} 参数格式错误'}), 400)
        else:
            # 字符串字段：空字符串归一为 None；否则保留原值（调用方已处理 name 的 trim）
            if raw is None or raw == '':
                payload[key] = None
            else:
                payload[key] = raw
    return payload, None


def _validate_and_build_project_payload(data, existing=None):
    """POST/PUT 共用：name 校验 + int 强制转换 + 单位类型校验。
    existing: None=POST; 传入 Project 实例=PUT。
    返回 (payload, None) 或 (None, error_response)。"""
    # name 校验
    if existing is None:
        # POST: name 必填
        raw = data.get('name')
        name = (raw if isinstance(raw, str) else '').strip()
        if not name:
            return None, (jsonify({'error': '项目名称不能为空'}), 400)
    else:
        # PUT: name 若提供需非空；未提供则跳过
        if 'name' in data:
            raw = data.get('name')
            name = (raw if isinstance(raw, str) else '').strip()
            if not name:
                return None, (jsonify({'error': '项目名称不能为空'}), 400)
        else:
            name = None

    # 白名单 + int 强制转换 + 空值归一
    payload, err = _coerce_project_payload(data)
    if err:
        return None, err

    # 覆盖 name（strip 后的值；PUT 中未提供则不放入 payload）
    if existing is None:
        payload['name'] = name
    elif name is not None:
        payload['name'] = name
    else:
        payload.pop('name', None)

    # 单位类型校验（如果本次请求提交了这些字段且非 None）
    if 'operating_unit_id' in payload and payload['operating_unit_id'] is not None:
        bad = _validate_unit(payload['operating_unit_id'], _UNIT_TYPE_OPERATING, '运营单位')
        if bad:
            return None, bad
    if 'engineering_unit_id' in payload and payload['engineering_unit_id'] is not None:
        bad = _validate_unit(payload['engineering_unit_id'], _UNIT_TYPE_ENGINEERING, '服务单位')
        if bad:
            return None, bad

    return payload, None


def _apply_member_ids(project, data, key, rel_attr):
    """从 data[key] 读 user_id 数组，替换 project.<rel_attr> 的关联。"""
    if key not in data:
        return None  # 未提供 → 不动
    raw = data.get(key) or []
    if not isinstance(raw, list):
        return 'ids must be an array'
    try:
        ids = [int(x) for x in raw]
    except (TypeError, ValueError):
        return 'ids must be integers'
    if not ids:
        setattr(project, rel_attr, [])
        return None
    users = User.query.filter(User.id.in_(ids), User.deleted_at.is_(None)).all()
    if len(users) != len(set(ids)):
        return 'some user_ids not found or deleted'
    setattr(project, rel_attr, users)
    return None


def _generate_project_code():
    """P + YYYYMMDD + 3位序号（基于 MAX(code) 前缀，不依赖 count，避免并发下重复）。"""
    prefix = 'P' + datetime.now(timezone.utc).strftime('%Y%m%d')
    row = db.session.query(db.func.max(Project.code)).filter(
        Project.code.like(f'{prefix}%')
    ).scalar()
    next_seq = 1
    if row and len(row) == len(prefix) + 3:
        try:
            next_seq = int(row[-3:]) + 1
        except ValueError:
            next_seq = 1
    return f'{prefix}{next_seq:03d}'


@bp.route('/api/projects/<int:pid>', methods=['GET'])
@login_required
def get_project(pid):
    p = Project.query.filter_by(id=pid).filter(Project.deleted_at.is_(None)).first()
    if not p:
        return jsonify({'error': '项目不存在'}), 404
    return jsonify(_enrich_projects([p])[0])


@bp.route('/api/projects', methods=['POST'])
@role_required('admin')
def create_project():
    data = request.get_json() or {}

    payload, err = _validate_and_build_project_payload(data, existing=None)
    if err:
        return err

    # 代码生成 + 并发重试（依赖 uq_projects_code_active 唯一索引）
    last_error = None
    for attempt in range(3):
        payload['code'] = _generate_project_code()
        p = Project(**payload)
        db.session.add(p)
        for key, attr in [
            ('engineering_user_ids', 'engineering_users'),
            ('maintenance_user_ids', 'maintenance_users'),
            ('contact_user_ids', 'contact_users'),
        ]:
            member_err = _apply_member_ids(p, data, key, attr)
            if member_err:
                db.session.rollback()
                return jsonify({'error': f'{key}: {member_err}'}), 400
        try:
            db.session.commit()
            return jsonify(_enrich_projects([p])[0]), 201
        except IntegrityError as exc:
            db.session.rollback()
            last_error = exc
            if attempt == 2:
                return jsonify({'error': '项目编码生成冲突，请重试'}), 500
    # 理论不可达
    return jsonify({'error': '项目编码生成冲突，请重试'}), 500


@bp.route('/api/projects/<int:pid>', methods=['PUT'])
@role_required('admin')
def update_project(pid):
    p = Project.query.filter_by(id=pid).filter(Project.deleted_at.is_(None)).first()
    if not p:
        return jsonify({'error': '项目不存在'}), 404

    data = request.get_json() or {}

    payload, err = _validate_and_build_project_payload(data, existing=p)
    if err:
        return err

    # code 不可更新：即使客户端传了也忽略（_PROJ_FIELDS 中本就没有 code）
    for key, value in payload.items():
        setattr(p, key, value)

    for key, attr in [
        ('engineering_user_ids', 'engineering_users'),
        ('maintenance_user_ids', 'maintenance_users'),
        ('contact_user_ids', 'contact_users'),
    ]:
        member_err = _apply_member_ids(p, data, key, attr)
        if member_err:
            db.session.rollback()
            return jsonify({'error': f'{key}: {member_err}'}), 400

    db.session.commit()
    return jsonify(_enrich_projects([p])[0])


@bp.route('/api/projects/<int:pid>', methods=['DELETE'])
@role_required('admin')
def delete_project(pid):
    p = Project.query.filter_by(id=pid).filter(Project.deleted_at.is_(None)).first()
    if not p:
        return jsonify({'error': '项目不存在'}), 404

    # 关联检查顺序：系统 → 部门 → 人员
    sys_ref = System.query.filter(
        System.project_id == pid,
        System.deleted_at.is_(None),
    ).first()
    if sys_ref:
        return jsonify({'error': '仍有关联系统未移除，无法删除项目'}), 400

    dep_ref = Department.query.filter(
        Department.project_id == pid,
        Department.deleted_at.is_(None),
    ).first()
    if dep_ref:
        return jsonify({'error': '仍有关联部门未移除，无法删除项目'}), 400

    try:
        from app.models.personnel import Personnel
        per_ref = Personnel.query.filter(
            Personnel.project_id == pid,
            Personnel.deleted_at.is_(None),
        ).first()
        if per_ref:
            return jsonify({'error': '仍有关联人员未移除，无法删除项目'}), 400
    except ImportError:
        pass

    p.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


@bp.route('/api/projects/<int:pid>/sync-code', methods=['GET'])
@login_required
@role_required('admin')
def get_project_sync_code(pid):
    project = Project.query.filter_by(id=pid).filter(Project.deleted_at.is_(None)).first()
    if not project:
        return jsonify({'error': '项目不存在'}), 404
    try:
        code, ttl = get_or_create_sync_code(pid)
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 503
    return jsonify({'code': code, 'ttl': ttl, 'project_id': pid, 'project_name': project.name})
