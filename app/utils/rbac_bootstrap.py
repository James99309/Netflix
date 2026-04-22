"""RBAC 种子 + 现有 users.role 到 user_roles 的一次性迁移。

每次 app 启动时运行: 幂等, 只补缺失的数据, 不覆盖用户自定义。
"""

import logging

from app.models.role import Role, Permission, RolePermission, UserRole
from app.models.user import User
from app.utils.permissions_catalog import (
    PERMISSION_CATALOG, BUILTIN_ROLES, LEGACY_ROLE_MAP, get_all_permission_codes,
)

logger = logging.getLogger(__name__)


def _seed_permissions(session):
    existing = {p.code for p in session.query(Permission).all()}
    created = 0
    for code, module, label, description in PERMISSION_CATALOG:
        if code in existing:
            continue
        session.add(Permission(code=code, module=module, label=label,
                               description=description))
        created += 1
    if created:
        session.commit()
        logger.info('rbac: seeded %d permissions', created)


def _seed_builtin_roles(session):
    for role_def in BUILTIN_ROLES:
        slug = role_def['slug']
        r = session.query(Role).filter_by(slug=slug).first()
        if r is None:
            r = Role(slug=slug, name=role_def['name'],
                    description=role_def['description'],
                    sort_order=role_def['sort_order'],
                    is_system=True)
            session.add(r)
            session.flush()
            logger.info('rbac: created builtin role "%s"', slug)

        # admin 不走 role_permissions 表 (隐式全权)
        if slug == 'admin':
            continue

        perm_codes = role_def['permissions']
        if perm_codes == '__all__':
            perm_codes = get_all_permission_codes()

        # 对比当前权限集合 vs 应有集合, 只补缺失的
        existing_pids = {
            rp.permission_id for rp in
            session.query(RolePermission).filter_by(role_id=r.id).all()
        }
        want_perms = session.query(Permission).filter(
            Permission.code.in_(perm_codes)
        ).all()
        to_add = [p for p in want_perms if p.id not in existing_pids]
        for p in to_add:
            session.add(RolePermission(role_id=r.id, permission_id=p.id))
        if to_add:
            logger.info('rbac: added %d perms to role "%s"', len(to_add), slug)

    session.commit()


def _migrate_legacy_user_roles(session):
    """把现有 users.role 字符串批量映射到 user_roles 表。仅针对尚未有任何角色的用户。"""
    users = session.query(User).filter(User.deleted_at.is_(None)).all()
    migrated = 0
    for u in users:
        if not u.role:
            continue
        # 已有角色 → 跳过 (避免覆盖用户手工调整)
        existing = session.query(UserRole).filter_by(user_id=u.id).first()
        if existing:
            continue
        target_slug = LEGACY_ROLE_MAP.get(u.role)
        if not target_slug:
            logger.warning('rbac: unknown legacy role "%s" on user %s, skipped',
                           u.role, u.account)
            continue
        r = session.query(Role).filter_by(slug=target_slug).first()
        if not r:
            logger.warning('rbac: target role "%s" missing, skipped user %s',
                           target_slug, u.account)
            continue
        session.add(UserRole(user_id=u.id, role_id=r.id))
        migrated += 1
    if migrated:
        session.commit()
        logger.info('rbac: migrated %d legacy users.role → user_roles', migrated)


def bootstrap_rbac(session):
    """幂等地初始化 RBAC: 补全权限表 + 内置角色 + 现有 users 映射。"""
    try:
        _seed_permissions(session)
        _seed_builtin_roles(session)
        _migrate_legacy_user_roles(session)
    except Exception as e:
        session.rollback()
        logger.error('rbac bootstrap failed: %s', e, exc_info=True)
        raise
