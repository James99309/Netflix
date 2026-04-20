"""DriverType CRUD — 管理员维护的驱动类型词汇表。"""

import re
from datetime import datetime, timezone

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models import DriverType, Driver, DriverVersion, DriverTarget
from app.utils.auth import role_required


bp = Blueprint('driver_types', __name__)


def _utcnow():
    return datetime.now(timezone.utc)


_SLUG_RE = re.compile(r'^[a-z0-9][a-z0-9_\-]*$')


@bp.route('/api/driver-types', methods=['GET'])
@role_required('admin', 'edge_gateway')
def list_types():
    q = DriverType.query.filter_by(deleted_at=None).order_by(
        DriverType.sort_order.asc(), DriverType.id.asc()
    )
    items = []
    for t in q.all():
        d = t.to_dict()
        d['driver_count'] = Driver.query.filter_by(type_id=t.id, deleted_at=None).count()
        items.append(d)
    return jsonify({'items': items, 'total': len(items)})


@bp.route('/api/driver-types', methods=['POST'])
@role_required('admin')
def create_type():
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    slug = (data.get('slug') or '').strip().lower()
    description = (data.get('description') or '').strip() or None
    sort_order = int(data.get('sort_order') or 0)

    if not name:
        return jsonify({'error': 'name required'}), 400
    if not slug or not _SLUG_RE.match(slug):
        return jsonify({'error': 'slug must match [a-z0-9][a-z0-9_-]*'}), 400

    if DriverType.query.filter_by(name=name, deleted_at=None).first():
        return jsonify({'error': f'type name "{name}" exists'}), 409
    if DriverType.query.filter_by(slug=slug, deleted_at=None).first():
        return jsonify({'error': f'type slug "{slug}" exists'}), 409

    t = DriverType(name=name, slug=slug, description=description, sort_order=sort_order)
    db.session.add(t)
    db.session.commit()
    return jsonify(t.to_dict()), 201


@bp.route('/api/driver-types/<int:type_id>', methods=['PATCH'])
@role_required('admin')
def update_type(type_id):
    t = DriverType.query.filter_by(id=type_id, deleted_at=None).first_or_404()
    data = request.get_json(silent=True) or {}

    if 'name' in data:
        new_name = (data['name'] or '').strip()
        if not new_name:
            return jsonify({'error': 'name cannot be empty'}), 400
        dup = DriverType.query.filter(
            DriverType.name == new_name,
            DriverType.id != type_id,
            DriverType.deleted_at.is_(None),
        ).first()
        if dup:
            return jsonify({'error': 'name conflict'}), 409
        t.name = new_name

    if 'slug' in data:
        new_slug = (data['slug'] or '').strip().lower()
        if not new_slug or not _SLUG_RE.match(new_slug):
            return jsonify({'error': 'invalid slug'}), 400
        if new_slug != t.slug:
            # slug 变更会断开边缘现有槽位, 需显式确认
            force = request.args.get('force_slug_change', '').lower() in ('1', 'true', 'yes')
            in_use = DriverTarget.query.filter_by(type_id=type_id, deleted_at=None).first()
            if in_use and not force:
                return jsonify({
                    'error': 'slug change would reset edge slots',
                    'hint': 'pass ?force_slug_change=true if intentional',
                }), 409
            dup = DriverType.query.filter(
                DriverType.slug == new_slug,
                DriverType.id != type_id,
                DriverType.deleted_at.is_(None),
            ).first()
            if dup:
                return jsonify({'error': 'slug conflict'}), 409
            t.slug = new_slug

    if 'description' in data:
        t.description = (data['description'] or '').strip() or None

    if 'sort_order' in data:
        t.sort_order = int(data['sort_order'] or 0)

    db.session.commit()
    return jsonify(t.to_dict())


@bp.route('/api/driver-types/<int:type_id>', methods=['DELETE'])
@role_required('admin')
def delete_type(type_id):
    t = DriverType.query.filter_by(id=type_id, deleted_at=None).first_or_404()

    drv_count = Driver.query.filter_by(type_id=type_id, deleted_at=None).count()
    tgt_count = DriverTarget.query.filter_by(type_id=type_id, deleted_at=None).count()

    if drv_count or tgt_count:
        return jsonify({
            'error': 'type still in use',
            'driver_count': drv_count,
            'target_count': tgt_count,
            'hint': 'reassign drivers to another type first',
        }), 409

    t.deleted_at = _utcnow()
    db.session.commit()
    return jsonify({'ok': True})


@bp.route('/api/driver-types/<int:type_id>/drivers', methods=['GET'])
@role_required('admin', 'edge_gateway')
def list_type_drivers(type_id):
    """列出某类型下的所有驱动 + 各自最新版本摘要。"""
    t = DriverType.query.filter_by(id=type_id, deleted_at=None).first_or_404()

    drivers = Driver.query.filter_by(type_id=type_id, deleted_at=None) \
        .order_by(Driver.created_at.desc()).all()

    items = []
    for d in drivers:
        versions = DriverVersion.query.filter_by(driver_id=d.id, deleted_at=None) \
            .order_by(DriverVersion.uploaded_at.desc()).all()
        latest = versions[0] if versions else None
        items.append({
            'id': d.id,
            'name': d.name,
            'description': d.description,
            'version_count': len(versions),
            'latest_version': latest.version if latest else None,
            'latest_version_id': latest.id if latest else None,
            'latest_description': latest.description if latest else None,
            'latest_uploaded_at': latest.uploaded_at.isoformat() if latest and latest.uploaded_at else None,
            'spring_port': latest.spring_port if latest else None,
            'application_name': latest.application_name if latest else None,
            'device_models': latest.device_models if latest else [],
        })

    return jsonify({'type': t.to_dict(), 'drivers': items})
