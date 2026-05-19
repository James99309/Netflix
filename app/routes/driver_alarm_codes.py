"""驱动告警码字典管理 (G-027 2026-05-19).

入口: 平台后台让 admin 按 driver_version 独立给每个 alarm_code 打 category.
该 category 被 batch_report_alarms 入库时作为 2 层 fallback (template > 此 > 全局字典).

端点:
  GET   /api/driver-alarm-codes              — 按 (driver_type / driver / version) 分组列出全部
  PATCH /api/driver-alarm-codes/<int:cid>    — 改单条 category
  POST  /api/driver-alarm-codes/batch        — 批量打 (ids 数组 + category)
"""
from flask import Blueprint, request, jsonify

from app.extensions import db
from app.models.driver import DriverAlarmCode, DriverVersion, Driver, DriverType
from app.utils.auth import login_required, role_required

bp = Blueprint('driver_alarm_codes', __name__)

_ALLOWED_CATEGORIES = ('fault', 'performance', 'connectivity', 'environment')


@bp.route('/api/driver-alarm-codes', methods=['GET'])
@login_required
def list_all_grouped():
    """按驱动版本分组返回全部告警码字典.

    Response:
      [{driver_type, driver_type_slug, driver_name, driver_id, version, version_id,
        codes: [{id, code, name, level, category, description}]}]
    """
    rows = (
        db.session.query(DriverAlarmCode, DriverVersion, Driver, DriverType)
        .join(DriverVersion, DriverAlarmCode.driver_version_id == DriverVersion.id)
        .join(Driver, DriverVersion.driver_id == Driver.id)
        .join(DriverType, Driver.type_id == DriverType.id)
        .filter(Driver.deleted_at.is_(None), DriverVersion.deleted_at.is_(None))
        .order_by(DriverType.sort_order, Driver.id,
                  DriverVersion.uploaded_at.desc(), DriverAlarmCode.code)
        .all()
    )
    groups: dict = {}
    for dac, ver, drv, dt in rows:
        key = ver.id
        if key not in groups:
            groups[key] = {
                'driver_type': dt.name,
                'driver_type_slug': dt.slug,
                'driver_name': drv.name,
                'driver_id': drv.id,
                'version': ver.version,
                'version_id': ver.id,
                'codes': [],
            }
        groups[key]['codes'].append({
            'id': dac.id,
            'code': dac.code,
            'name': dac.name,
            'level': dac.level,
            'description': dac.description,
            'category': dac.category,
        })
    return jsonify(list(groups.values()))


@bp.route('/api/driver-alarm-codes/<int:cid>', methods=['PATCH'])
@role_required('admin')
def update_category(cid):
    """改单条 category (传空字符串/null 清除)."""
    dac = DriverAlarmCode.query.get_or_404(cid)
    data = request.get_json() or {}
    raw = data.get('category')
    cat = (raw or '').lower().strip() if isinstance(raw, str) else None
    if cat and cat not in _ALLOWED_CATEGORIES:
        return jsonify({'error': f'category must be one of {_ALLOWED_CATEGORIES}'}), 400
    dac.category = cat or None
    db.session.commit()
    return jsonify(dac.to_dict())


@bp.route('/api/driver-alarm-codes/batch', methods=['POST'])
@role_required('admin')
def batch_category():
    """批量打 category. body: {ids: [int], category: str|null}."""
    data = request.get_json() or {}
    ids = data.get('ids') or []
    if not isinstance(ids, list) or not ids:
        return jsonify({'error': 'ids 必须是非空数组'}), 400
    raw = data.get('category')
    cat = (raw or '').lower().strip() if isinstance(raw, str) else None
    if cat and cat not in _ALLOWED_CATEGORIES:
        return jsonify({'error': f'category must be one of {_ALLOWED_CATEGORIES}'}), 400
    cat_val = cat or None
    rows = DriverAlarmCode.query.filter(DriverAlarmCode.id.in_(ids)).all()
    for r in rows:
        r.category = cat_val
    db.session.commit()
    return jsonify({'updated': len(rows), 'category': cat_val})
