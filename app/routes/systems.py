"""业务系统 (System) 管理: 项目下的对讲机系统, 每个系统可挂多个网关。"""

import logging
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.org import System, Project
from app.models.service_account import ServiceAccount
from app.utils.auth import permission_required


bp = Blueprint('systems', __name__)
logger = logging.getLogger(__name__)


def _utcnow():
    return datetime.now(timezone.utc)


def _enrich(sys_obj: System) -> dict:
    d = sys_obj.to_dict()
    # 附带网关数
    gw_count = ServiceAccount.query.filter_by(
        system_id=sys_obj.id, role='edge_gateway', deleted_at=None,
    ).count()
    d['gateway_count'] = gw_count
    return d


@bp.route('/api/systems', methods=['GET'])
@permission_required('system:view')
def list_systems():
    """所有业务系统 (可选按 project_id 过滤)."""
    project_id = request.args.get('project_id', type=int)
    q = System.query.filter(System.deleted_at.is_(None))
    if project_id:
        q = q.filter(System.project_id == project_id)
    items = q.order_by(System.sort_order.asc(), System.id.asc()).all()
    return jsonify({'items': [_enrich(s) for s in items], 'total': len(items)})


@bp.route('/api/systems/<int:system_id>', methods=['GET'])
@permission_required('system:view')
def get_system(system_id):
    s = System.query.filter_by(id=system_id, deleted_at=None).first_or_404()
    return jsonify(_enrich(s))


@bp.route('/api/systems', methods=['POST'])
@permission_required('system:create')
def create_system():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    code = (data.get('code') or '').strip() or None
    project_id = data.get('project_id')

    if not name:
        return jsonify({'error': 'name required'}), 400
    if not project_id:
        # 本地单项目: 自动归到第一个项目, 不需要用户指定
        proj = Project.query.filter(Project.deleted_at.is_(None)) \
            .order_by(Project.id.asc()).first()
        if not proj:
            return jsonify({'error': '尚未创建任何项目, 请先建项目'}), 400
        project_id = proj.id
    else:
        if not Project.query.filter_by(id=project_id, deleted_at=None).first():
            return jsonify({'error': f'project {project_id} not found'}), 404

    # code 唯一性 (项目内)
    if code:
        dup = System.query.filter_by(project_id=project_id, code=code,
                                     deleted_at=None).first()
        if dup:
            return jsonify({'error': f'code "{code}" 在该项目已存在'}), 409

    s = System(
        project_id=project_id,
        name=name,
        code=code or '',
        is_fire_system=bool(data.get('is_fire_system')),
        spectrum_type=int(data.get('spectrum_type') or 0),
        spectrum=(data.get('spectrum') or '').strip(),
        sort_order=int(data.get('sort_order') or 50),
        tag=(data.get('tag') or '').strip(),
        status=int(data.get('status') if data.get('status') is not None else 1),
    )
    db.session.add(s)
    db.session.commit()
    logger.info('system created: id=%s name=%s project=%s', s.id, s.name, s.project_id)
    return jsonify(_enrich(s)), 201


@bp.route('/api/systems/<int:system_id>', methods=['PATCH'])
@permission_required('system:edit')
def update_system(system_id):
    s = System.query.filter_by(id=system_id, deleted_at=None).first_or_404()
    data = request.get_json(silent=True) or {}

    if 'name' in data:
        name = (data['name'] or '').strip()
        if not name:
            return jsonify({'error': 'name cannot be empty'}), 400
        s.name = name

    if 'code' in data:
        new_code = (data['code'] or '').strip()
        if new_code and new_code != s.code:
            dup = System.query.filter(
                System.project_id == s.project_id,
                System.code == new_code,
                System.id != s.id,
                System.deleted_at.is_(None),
            ).first()
            if dup:
                return jsonify({'error': f'code "{new_code}" 在该项目已存在'}), 409
        s.code = new_code

    for k in ('is_fire_system',):
        if k in data:
            setattr(s, k, bool(data[k]))
    for k in ('spectrum_type', 'sort_order', 'status'):
        if k in data and data[k] is not None:
            setattr(s, k, int(data[k]))
    for k in ('spectrum', 'tag'):
        if k in data:
            setattr(s, k, (data[k] or '').strip())

    db.session.commit()
    return jsonify(_enrich(s))


@bp.route('/api/systems/<int:system_id>', methods=['DELETE'])
@permission_required('system:delete')
def delete_system(system_id):
    s = System.query.filter_by(id=system_id, deleted_at=None).first_or_404()
    gw_count = ServiceAccount.query.filter_by(
        system_id=system_id, role='edge_gateway', deleted_at=None,
    ).count()
    if gw_count:
        return jsonify({
            'error': f'该系统下还挂着 {gw_count} 个网关, 请先把网关转到其他系统或删除',
            'gateway_count': gw_count,
        }), 409
    s.deleted_at = _utcnow()
    db.session.commit()
    return jsonify({'ok': True})


@bp.route('/api/systems/<int:system_id>/gateways', methods=['GET'])
@permission_required('gateway:view')
def list_gateways_in_system(system_id):
    """列出某系统下的网关 (给系统与网关页的右侧列表用)."""
    System.query.filter_by(id=system_id, deleted_at=None).first_or_404()
    gws = ServiceAccount.query.filter_by(
        system_id=system_id, role='edge_gateway', deleted_at=None,
    ).order_by(ServiceAccount.id.asc()).all()
    return jsonify({
        'items': [g.to_dict() for g in gws],
        'total': len(gws),
    })


# 调整网关的 system_id (从某系统移出/移入)
@bp.route('/api/admin/service-accounts/<int:sa_id>/system', methods=['PATCH'])
@permission_required('gateway:edit')
def set_gateway_system(sa_id):
    """改变网关所属的业务系统。body: {system_id: <int or null>}"""
    sa = ServiceAccount.query.filter_by(
        id=sa_id, role='edge_gateway', deleted_at=None,
    ).first_or_404()
    data = request.get_json(silent=True) or {}
    new_sid = data.get('system_id')
    if new_sid is not None:
        s = System.query.filter_by(id=new_sid, deleted_at=None).first()
        if not s:
            return jsonify({'error': 'target system not found'}), 404
        sa.system_id = new_sid
    else:
        sa.system_id = None
    db.session.commit()
    return jsonify(sa.to_dict())
