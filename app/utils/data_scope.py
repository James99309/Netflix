"""按角色计算用户可见项目 id。

对齐老系统 `UserController.projects()` 的四分支过滤:
- admin (work_unit_type=0): 不限(返回 None)
- service (1):           三张 M2M(engineering/maintenance/contact)的并集
- fire (2):              按 work_unit.province/county + 含 is_fire_system 的项目
- operator (3):          按 work_unit 及其子节点的 operating_unit_id

约定:返回 None 表示 "admin 全开,不过滤";返回 list(可能为空)表示需要 `WHERE project_id IN (...)`.
"""
from __future__ import annotations

from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models.org import (
    Project,
    System,
    WorkUnit,
    project_contact_users,
    project_engineering_users,
    project_maintenance_users,
)
from app.models.user import User


_UNIT_TYPE_OPERATING = 3


def _collect_operating_unit_ids(root_id: int) -> list[int]:
    """递归收集 root_id 自身及所有后代 work_unit id(BFS,带循环防护)。"""
    if not root_id:
        return []
    seen = {root_id}
    frontier = [root_id]
    while frontier:
        rows = WorkUnit.query.filter(
            WorkUnit.parent_id.in_(frontier),
            WorkUnit.deleted_at.is_(None),
        ).all()
        next_frontier = [w.id for w in rows if w.id not in seen]
        seen.update(next_frontier)
        frontier = next_frontier
    return sorted(seen)


def visible_project_ids(user: User) -> list[int] | None:
    """返回该用户可见的项目 id 列表;admin 返回 None 表示不限。"""
    if user is None:
        return []
    role = (user.role or '').lower()

    if role == 'admin':
        return None

    ids: set[int] = set()

    # 所有非 admin 都吃三张 M2M 关联
    for tbl in (project_engineering_users, project_maintenance_users, project_contact_users):
        rows = db.session.query(tbl.c.project_id).filter(tbl.c.user_id == user.id).all()
        ids.update(r[0] for r in rows)

    if role == 'fire' and user.work_unit_id:
        wu = WorkUnit.query.filter_by(id=user.work_unit_id).filter(
            WorkUnit.deleted_at.is_(None)
        ).first()
        if wu:
            fq = Project.query.filter(Project.deleted_at.is_(None))
            if wu.province:
                fq = fq.filter(Project.province == wu.province)
            if wu.county:
                fq = fq.filter(Project.county == wu.county)
            fq = fq.join(System, System.project_id == Project.id).filter(
                System.deleted_at.is_(None),
                System.is_fire_system.is_(True),
            ).distinct()
            ids.update(p.id for p in fq.all())

    if role == 'operator' and user.work_unit_id:
        unit_ids = _collect_operating_unit_ids(user.work_unit_id)
        if unit_ids:
            oq = Project.query.filter(
                Project.deleted_at.is_(None),
                Project.operating_unit_id.in_(unit_ids),
            )
            ids.update(p.id for p in oq.all())

    return sorted(ids)


def current_user() -> User | None:
    """取当前 JWT 对应的 user 行;applet/service_account 均返回 None。"""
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

    - user 省略时从当前 JWT 取
    - 可见列表为空时注入 `project_column IN (0)` 使结果必空(不要 raise,列表页返回空数组即可)
    """
    if user is None:
        user = current_user()
    if user is None:
        # 非用户 token 调用(edge/applet),由调用方自行 scope,不在这里干预
        return query
    vids = visible_project_ids(user)
    if vids is None:
        return query
    if not vids:
        return query.filter(project_column.in_([0]))
    return query.filter(project_column.in_(vids))
