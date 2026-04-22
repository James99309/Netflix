"""角色 / 权限 CRUD + 用户角色分配。"""

import logging
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, verify_jwt_in_request

from app.extensions import db
from app.models.role import Role, Permission, RolePermission, UserRole
from app.models.user import User
from app.utils.auth import permission_required, login_required


bp = Blueprint('roles', __name__)
logger = logging.getLogger(__name__)


def _current_user_id():
    try:
        verify_jwt_in_request(optional=True)
        claims = get_jwt() or {}
        sub = claims.get('sub')
        if isinstance(sub, str):
            try: return int(sub)
            except ValueError: return None
        return sub if isinstance(sub, int) else None
    except Exception:
        return None


# ────────────────────────────────────────────────
# Permissions: 只读, 给 UI 渲染权限勾选用
# ────────────────────────────────────────────────

@bp.route('/api/permissions', methods=['GET'])
@permission_required('role:view')
def list_permissions():
    """按 module 分组返回全部权限清单。"""
    items = Permission.query.order_by(Permission.module, Permission.id).all()
    grouped = {}
    for p in items:
        grouped.setdefault(p.module, []).append(p.to_dict())
    return jsonify({'items': [p.to_dict() for p in items], 'by_module': grouped})


# ────────────────────────────────────────────────
# Roles CRUD
# ────────────────────────────────────────────────

@bp.route('/api/roles', methods=['GET'])
@permission_required('role:view')
def list_roles():
    items = Role.query.filter_by(deleted_at=None) \
        .order_by(Role.sort_order.asc(), Role.id.asc()).all()
    return jsonify({'items': [r.to_dict(include_permissions=True) for r in items]})


@bp.route('/api/roles/<int:role_id>', methods=['GET'])
@permission_required('role:view')
def get_role(role_id):
    r = Role.query.filter_by(id=role_id, deleted_at=None).first_or_404()
    return jsonify(r.to_dict(include_permissions=True))


@bp.route('/api/roles', methods=['POST'])
@permission_required('role:create')
def create_role():
    data = request.get_json(silent=True) or {}
    slug = (data.get('slug') or '').strip().lower()
    name = (data.get('name') or '').strip()
    description = (data.get('description') or '').strip() or None
    sort_order = int(data.get('sort_order') or 0)
    perm_codes = data.get('permissions') or []

    if not slug or not name:
        return jsonify({'error': 'slug and name required'}), 400
    # slug 格式: 小写字母/数字/下划线
    import re
    if not re.match(r'^[a-z][a-z0-9_]*$', slug):
        return jsonify({'error': 'slug must match [a-z][a-z0-9_]*'}), 400
    if slug == 'admin':
        return jsonify({'error': 'slug "admin" is reserved'}), 400
    if Role.query.filter_by(slug=slug, deleted_at=None).first():
        return jsonify({'error': f'slug "{slug}" already exists'}), 409

    r = Role(slug=slug, name=name, description=description,
             sort_order=sort_order, is_system=False)
    db.session.add(r)
    db.session.flush()

    if perm_codes:
        perms = Permission.query.filter(Permission.code.in_(perm_codes)).all()
        for p in perms:
            db.session.add(RolePermission(role_id=r.id, permission_id=p.id))
    db.session.commit()
    logger.info('role created: id=%s slug=%s perms=%d', r.id, r.slug, len(perm_codes))
    return jsonify(r.to_dict(include_permissions=True)), 201


@bp.route('/api/roles/<int:role_id>', methods=['PATCH'])
@permission_required('role:edit')
def update_role(role_id):
    r = Role.query.filter_by(id=role_id, deleted_at=None).first_or_404()
    data = request.get_json(silent=True) or {}

    # is_system 角色允许改 name/description/permissions, 禁止改 slug
    if 'slug' in data:
        new_slug = (data['slug'] or '').strip().lower()
        if r.is_system:
            return jsonify({'error': 'cannot change slug of system role'}), 403
        if new_slug != r.slug:
            if Role.query.filter(Role.slug == new_slug, Role.id != r.id,
                                 Role.deleted_at.is_(None)).first():
                return jsonify({'error': 'slug conflict'}), 409
            r.slug = new_slug

    if 'name' in data:
        n = (data['name'] or '').strip()
        if not n:
            return jsonify({'error': 'name cannot be empty'}), 400
        r.name = n
    if 'description' in data:
        r.description = (data['description'] or '').strip() or None
    if 'sort_order' in data:
        r.sort_order = int(data['sort_order'] or 0)

    if 'permissions' in data:
        # admin 角色的权限不可手工改 (永远是全部)
        if r.slug == 'admin':
            return jsonify({'error': 'admin role permissions are implicit (all)'}), 403
        new_codes = data['permissions'] or []
        perms = Permission.query.filter(Permission.code.in_(new_codes)).all()
        new_pids = {p.id for p in perms}
        # 删掉旧的
        RolePermission.query.filter_by(role_id=r.id).delete()
        # 加新的
        for pid in new_pids:
            db.session.add(RolePermission(role_id=r.id, permission_id=pid))

    db.session.commit()
    return jsonify(r.to_dict(include_permissions=True))


@bp.route('/api/roles/<int:role_id>', methods=['DELETE'])
@permission_required('role:delete')
def delete_role(role_id):
    r = Role.query.filter_by(id=role_id, deleted_at=None).first_or_404()
    if r.is_system:
        return jsonify({'error': 'cannot delete system role'}), 403
    # 检查是否有用户还挂着这个角色
    in_use = UserRole.query.filter_by(role_id=role_id).first()
    if in_use:
        return jsonify({'error': 'role is assigned to users; unassign first'}), 409
    r.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


# ────────────────────────────────────────────────
# User × Role 分配
# ────────────────────────────────────────────────

@bp.route('/api/users/<int:user_id>/roles', methods=['GET'])
@permission_required('user:view')
def get_user_roles(user_id):
    u = User.query.filter_by(id=user_id, deleted_at=None).first_or_404()
    rows = db.session.query(Role).join(
        UserRole, UserRole.role_id == Role.id,
    ).filter(UserRole.user_id == user_id, Role.deleted_at.is_(None)).all()
    return jsonify({
        'user_id': user_id,
        'user_account': u.account,
        'roles': [r.to_dict() for r in rows],
    })


@bp.route('/api/users/<int:user_id>/roles', methods=['PUT'])
@permission_required('role:assign')
def set_user_roles(user_id):
    """替换 user 的角色列表。body: {role_ids: [...]}"""
    u = User.query.filter_by(id=user_id, deleted_at=None).first_or_404()
    data = request.get_json(silent=True) or {}
    new_role_ids = set(data.get('role_ids') or [])

    roles = Role.query.filter(
        Role.id.in_(new_role_ids), Role.deleted_at.is_(None)
    ).all()
    found_ids = {r.id for r in roles}
    if new_role_ids - found_ids:
        return jsonify({'error': f'unknown role ids: {list(new_role_ids - found_ids)}'}), 400

    assigner = _current_user_id()
    # 删旧
    UserRole.query.filter_by(user_id=user_id).delete()
    # 加新
    for rid in new_role_ids:
        db.session.add(UserRole(user_id=user_id, role_id=rid, assigned_by=assigner))
    db.session.commit()
    logger.info('user %s roles set: %s (by %s)', user_id, list(new_role_ids), assigner)
    return jsonify({'ok': True, 'role_ids': list(new_role_ids)})


# ────────────────────────────────────────────────
# /api/me: 当前用户信息 + 权限列表 (前端 menu/按钮控制用)
# ────────────────────────────────────────────────

def _me_payload(u: User) -> dict:
    from app.utils.auth import user_permissions, user_role_slugs
    return {
        'id': u.id,
        'account': u.account,
        'realname': u.realname,
        'phone': u.phone,
        'email': u.email,
        'avatar': u.avatar,
        'gender': u.gender,
        'summary': u.summary,
        'province': u.province,
        'city': u.city,
        'county': u.county,
        'push_enabled': bool(u.push_enabled),
        'status': u.status,
        'must_change_password': bool(u.must_change_password),
        'password_changed_at': u.password_changed_at.isoformat() if u.password_changed_at else None,
        'last_login_at': u.last_login_at.isoformat() if u.last_login_at else None,
        'created_at': u.created_at.isoformat() if u.created_at else None,
        'work_unit_id': u.work_unit_id,
        'roles': user_role_slugs(u.id),
        'permissions': sorted(user_permissions(u.id)),
    }


@bp.route('/api/me', methods=['GET'])
@login_required
def get_me():
    claims = get_jwt()
    sub = claims.get('sub')
    if isinstance(sub, str):
        try: sub = int(sub)
        except ValueError: sub = None
    u = User.query.filter_by(id=sub, deleted_at=None).first_or_404()
    return jsonify(_me_payload(u))


@bp.route('/api/me', methods=['PATCH'])
@login_required
def update_me():
    """个人中心: 编辑自己的基本信息 (账号/角色/状态不允许自改)."""
    claims = get_jwt()
    sub = claims.get('sub')
    if isinstance(sub, str):
        try: sub = int(sub)
        except ValueError: sub = None
    u = User.query.filter_by(id=sub, deleted_at=None).first_or_404()
    data = request.get_json() or {}

    # 邮箱 (软删软唯一)
    if 'email' in data:
        new_email = (data.get('email') or '').strip() or None
        if new_email and new_email != u.email:
            exists = User.query.filter(
                User.email == new_email, User.id != u.id, User.deleted_at.is_(None)
            ).first()
            if exists:
                return jsonify({'error': '邮箱已存在'}), 409
        u.email = new_email

    # 允许自改的纯资料字段
    for key in ('realname', 'phone', 'avatar', 'gender', 'summary', 'province', 'city', 'county'):
        if key in data:
            setattr(u, key, data[key])
    if 'push_enabled' in data:
        u.push_enabled = bool(data['push_enabled'])

    db.session.commit()
    return jsonify(_me_payload(u))
