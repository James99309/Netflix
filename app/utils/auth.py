from datetime import datetime, timezone
from functools import wraps
import ipaddress
from flask import jsonify, request
from flask_jwt_extended import get_jwt, verify_jwt_in_request


def _is_valid_ipv4(s: str) -> bool:
    if not s:
        return False
    try:
        ipaddress.IPv4Address(s)
        return True
    except (ValueError, ipaddress.AddressValueError):
        return False


def _coerce_user_id(raw):
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str):
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None
    return None


def user_permissions(user_id) -> set:
    """返回 user 所有角色叠加的权限 code 集合。
    admin slug 的角色直接放行全部 (跳过 role_permissions 表查询)。"""
    user_id = _coerce_user_id(user_id)
    if user_id is None:
        return set()
    from app.models.role import Role, RolePermission, UserRole, Permission
    from app.extensions import db
    role_rows = db.session.query(Role).join(
        UserRole, UserRole.role_id == Role.id,
    ).filter(UserRole.user_id == user_id, Role.deleted_at.is_(None)).all()
    if not role_rows:
        return set()
    if any(r.slug == 'admin' for r in role_rows):
        from app.utils.permissions_catalog import get_all_permission_codes
        return set(get_all_permission_codes())
    role_ids = [r.id for r in role_rows]
    perm_rows = db.session.query(Permission.code).join(
        RolePermission, RolePermission.permission_id == Permission.id,
    ).filter(RolePermission.role_id.in_(role_ids)).distinct().all()
    return {c[0] for c in perm_rows}


def user_role_slugs(user_id) -> list:
    """返回 user 所有角色 slug (用于 role_required 兼容和 UI 展示)。"""
    user_id = _coerce_user_id(user_id)
    if user_id is None:
        return []
    from app.models.role import Role, UserRole
    from app.extensions import db
    rows = db.session.query(Role.slug).join(
        UserRole, UserRole.role_id == Role.id,
    ).filter(UserRole.user_id == user_id, Role.deleted_at.is_(None)).all()
    return [r[0] for r in rows]


def login_required(fn):
    """Require a valid admin-console JWT.

    Rejects applet tokens (type='applet') so applet clients can't reach admin
    endpoints. Service-account tokens (type='service_account') are also
    rejected here — they are machine clients and should only hit endpoints
    gated by role_required() that explicitly whitelist their role.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        token_type = get_jwt().get('type')
        if token_type == 'applet':
            return jsonify({'error': 'admin token required'}), 403
        if token_type == 'service_account':
            return jsonify({'error': 'admin token required'}), 403
        return fn(*args, **kwargs)
    return wrapper


def permission_required(*required):
    """操作级权限检查。service_account JWT 不走此路径(它们用 role_required)。

    用法: @permission_required('user:create')
          @permission_required('system:create', 'system:edit')  # 要求同时具备
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            if claims.get('type') == 'applet':
                return jsonify({'error': 'admin token required'}), 403
            if claims.get('type') == 'service_account':
                return jsonify({'error': 'user token required'}), 403
            user_id = _coerce_user_id(claims.get('sub'))
            perms = user_permissions(user_id)
            missing = [p for p in required if p not in perms]
            if missing:
                return jsonify({'error': '权限不足', 'missing_permissions': missing}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator


def role_required(*roles):
    """[Legacy] 过渡期保留。允许 service_account role OR user 身上任一角色 slug 匹配。

    新代码应改用 @permission_required。
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            if claims.get('type') == 'applet':
                return jsonify({'error': 'admin token required'}), 403
            jwt_role = claims.get('role')
            authorized = jwt_role in roles

            # service_account 走老路径
            if claims.get('type') == 'service_account':
                if not authorized:
                    return jsonify({'error': '权限不足'}), 403
                from app.models.service_account import ServiceAccount
                sa_id = claims.get('sa_id')
                sa = ServiceAccount.query.filter_by(
                    id=sa_id, enabled=True, deleted_at=None
                ).first()
                if not sa:
                    return jsonify({'error': 'service account disabled'}), 403
                now = datetime.now(timezone.utc)
                last = sa.last_used_at
                if last and last.tzinfo is None:
                    last = last.replace(tzinfo=timezone.utc)
                if not last or (now - last).total_seconds() > 1:
                    sa.last_used_at = now
                    forwarded = (request.headers.get('X-Edge-LAN-IP') or '').strip()
                    if _is_valid_ipv4(forwarded):
                        sa.last_used_ip = forwarded
                    elif not sa.last_used_ip:
                        sa.last_used_ip = request.remote_addr
                    from app.extensions import db
                    db.session.commit()
                return fn(*args, **kwargs)

            # 用户 JWT: 若 JWT role 不匹配, 再查 user_roles 表做兼容
            if not authorized:
                user_id = _coerce_user_id(claims.get('sub'))
                if user_id and set(user_role_slugs(user_id)) & set(roles):
                    authorized = True
            if not authorized:
                return jsonify({'error': '权限不足'}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator
