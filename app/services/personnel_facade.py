"""DDP Sprint 2 — 人员查询 facade.

view_mode 语义:
- 'user' (前台): deleted_at IS NULL + status != 'leave' (隐藏离职)
- 'admin' (后台): deleted_at IS NULL (含离职 status='leave', 软删仍隐藏)

业务原则: [[business-layering-principle]]
"""
from __future__ import annotations

import logging
from typing import Optional

from app.extensions import db
from app.models import Personnel
from app.utils.data_scope import apply_project_scope

logger = logging.getLogger(__name__)

VIEW_USER = 'user'
VIEW_ADMIN = 'admin'


def _apply_view_mode_filter(query, view_mode: str):
    """user/admin 共用: 二者都过滤 deleted_at IS NULL. user 额外过滤 status='leave'."""
    query = query.filter(Personnel.deleted_at.is_(None))
    if view_mode == VIEW_USER:
        query = query.filter(db.or_(Personnel.status.is_(None),
                                    Personnel.status != 'leave'))
    return query


def list_personnel(
    project_id: Optional[int] = None,
    view_mode: str = VIEW_USER,
    *,
    q: Optional[str] = None,
    area_id: Optional[int] = None,
    department_id: Optional[int] = None,
    unassigned: bool = False,
    role: Optional[str] = None,
    status: Optional[str] = None,
    online: Optional[bool] = None,
) -> list:
    """人员列表查询.

    Args:
        project_id: 项目 id.
        view_mode: 'user' 或 'admin'.
        q: 姓名模糊搜.
        area_id / department_id / role / status: 精确过滤.
        unassigned: True=仅 department_id IS NULL.
        online: True/False 在线过滤.

    Returns:
        list[personnel_dict]
    """
    query = Personnel.query
    query = _apply_view_mode_filter(query, view_mode)

    if project_id is not None:
        query = query.filter(Personnel.project_id == project_id)
    query = apply_project_scope(query, Personnel.project_id)

    if q:
        query = query.filter(Personnel.name.ilike(f'%{q}%'))
    if area_id is not None:
        query = query.filter(Personnel.area_id == area_id)
    if department_id is not None:
        query = query.filter(Personnel.department_id == department_id)
    if unassigned:
        query = query.filter(Personnel.department_id.is_(None))
    if role:
        query = query.filter(Personnel.role == role)
    if status:
        query = query.filter(Personnel.status == status)
    if online is not None:
        query = query.filter(Personnel.is_online.is_(online))

    return [p.to_dict() for p in query.all()]


def personnel_stats(
    project_id: Optional[int] = None,
    view_mode: str = VIEW_USER,
) -> dict:
    """人员总数 + 在线数. Returns {'total': N, 'online': N}."""
    base = Personnel.query
    base = _apply_view_mode_filter(base, view_mode)
    if project_id is not None:
        base = base.filter(Personnel.project_id == project_id)
    base = apply_project_scope(base, Personnel.project_id)

    total = base.count()
    online = base.filter(Personnel.is_online.is_(True)).count()
    return {'total': total, 'online': online}
