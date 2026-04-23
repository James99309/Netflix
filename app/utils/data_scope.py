"""按角色计算用户可见项目 id。

2026-04-23 项目信息重构: 本地单项目部署, 旧的"按 work_unit 过滤可见项目"机制
(来自老云平台多租户) 已退役。这里改为 **admin / 非 admin 都返回 None**
(= 不过滤, 所有用户看到本地唯一项目)。操作权限由 RBAC `permissions` 控制,
不走这里。

保留函数签名不动, 其它模块大量调用了 `apply_project_scope`, 维持向后兼容。
"""
from __future__ import annotations

from flask_jwt_extended import get_jwt_identity

from app.models.user import User


def visible_project_ids(user: User) -> list[int] | None:
    """本地单项目场景: 任何登录用户都能看到这个唯一项目 (返回 None 表示不限)。"""
    if user is None:
        return []
    return None


def current_user() -> User | None:
    """取当前 JWT 对应的 user 行; applet/service_account 均返回 None。"""
    try:
        uid = get_jwt_identity()
    except Exception:
        return None
    if not uid:
        return None
    try:
        uid_int = int(uid)
    except (TypeError, ValueError):
        return None
    return User.query.filter_by(id=uid_int).filter(User.deleted_at.is_(None)).first()


def apply_project_scope(query, project_column, user: User | None = None):
    """给 query 挂上 `project_column IN (visible_ids)` 过滤(admin 放行)。

    本地单项目场景实际总是放行 (visible_project_ids 返 None)。保留 API 供后续扩展。
    """
    if user is None:
        user = current_user()
    if user is None:
        return query
    vids = visible_project_ids(user)
    if vids is None:
        return query
    # 下面分支本地单项目不会进入, 保留逻辑备用
    if not vids:
        return query.filter(project_column.in_([0]))
    return query.filter(project_column.in_(vids))
