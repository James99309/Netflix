"""平台标准告警码字典 (2026-05-22).

30 条平台标准码 = 跨驱动归类的"权威"; driver_alarm_codes.standard_code 软引用此表.

URL:
  GET    /api/alarm_codes              - 列出 + 每条 mapped_count
  POST   /api/alarm_codes              - admin 新建
  PATCH  /api/alarm_codes/<id>         - admin 编辑
  DELETE /api/alarm_codes/<id>         - admin 删除; 若 mapped_count>0 拒绝 (409)
"""

import logging

from flask import Blueprint, jsonify, request
from sqlalchemy import text

from app.extensions import db
from app.models import AlarmCode
from app.utils.auth import login_required, role_required

bp = Blueprint('alarm_codes', __name__)
logger = logging.getLogger(__name__)


def _mapped_counts():
    """返回 {code: mapped_count} — driver_alarm_codes.standard_code 引用数."""
    rows = db.session.execute(text("""
        SELECT standard_code, COUNT(*) AS cnt
          FROM driver_alarm_codes
         WHERE standard_code IS NOT NULL
         GROUP BY standard_code
    """)).fetchall()
    return {r[0]: int(r[1]) for r in rows}


def _sort_key(ac):
    """code 是数字时按数字升序, 非数字往后字典序."""
    try:
        return (0, int(ac.code))
    except (TypeError, ValueError):
        return (1, ac.code or '')


@bp.route('/api/alarm_codes', methods=['GET'])
@login_required
def list_alarm_codes():
    """30 条平台标准码 + mapped_count, 按 code 数字升序."""
    counts = _mapped_counts()
    codes = sorted(AlarmCode.query.all(), key=_sort_key)
    out = []
    for ac in codes:
        d = ac.to_dict()
        d['mapped_count'] = counts.get(ac.code, 0)
        out.append(d)
    return jsonify(out)


@bp.route('/api/alarm_codes', methods=['POST'])
@role_required('admin', 'super_admin')
def create_alarm_code():
    data = request.get_json(silent=True) or {}
    code = str(data.get('code', '')).strip()
    name = str(data.get('name', '')).strip()
    if not code or not name:
        return jsonify({'error': 'invalid_input',
                        'message': 'code 和 name 必填'}), 400
    if AlarmCode.query.filter_by(code=code).first():
        return jsonify({'error': 'duplicate',
                        'message': f'code {code} 已存在'}), 409
    ac = AlarmCode(
        code=code[:20],
        name=name[:100],
        level=str(data.get('level', 'medium'))[:10],
        icon=(str(data.get('icon', ''))[:100] or None),
        category=str(data.get('category', 'fault'))[:16],
    )
    db.session.add(ac)
    db.session.commit()
    d = ac.to_dict()
    d['mapped_count'] = 0
    return jsonify(d), 201


@bp.route('/api/alarm_codes/<int:ac_id>', methods=['PATCH'])
@role_required('admin', 'super_admin')
def patch_alarm_code(ac_id):
    ac = AlarmCode.query.get(ac_id)
    if not ac:
        return jsonify({'error': 'not_found'}), 404
    data = request.get_json(silent=True) or {}

    if 'code' in data:
        new_code = str(data['code']).strip()
        if not new_code:
            return jsonify({'error': 'invalid_input', 'message': 'code 不能为空'}), 400
        if new_code != ac.code:
            if AlarmCode.query.filter_by(code=new_code).first():
                return jsonify({'error': 'duplicate',
                                'message': f'code {new_code} 已存在'}), 409
            # 同步更新所有引用 (软引用, 手工级联)
            db.session.execute(text("""
                UPDATE driver_alarm_codes SET standard_code = :new_code
                 WHERE standard_code = :old_code
            """).bindparams(new_code=new_code, old_code=ac.code))
            db.session.execute(text("""
                UPDATE alarms SET standard_code = :new_code
                 WHERE standard_code = :old_code
            """).bindparams(new_code=new_code, old_code=ac.code))
            ac.code = new_code[:20]
    if 'name' in data and data['name']:
        ac.name = str(data['name']).strip()[:100]
    if 'level' in data:
        ac.level = str(data['level'])[:10]
    if 'icon' in data:
        ic = data['icon']
        ac.icon = (str(ic).strip()[:100] if ic else None)
    if 'category' in data:
        ac.category = str(data['category'])[:16]

    db.session.commit()
    d = ac.to_dict()
    counts = _mapped_counts()
    d['mapped_count'] = counts.get(ac.code, 0)
    return jsonify(d)


@bp.route('/api/alarm_codes/<int:ac_id>', methods=['DELETE'])
@role_required('admin', 'super_admin')
def delete_alarm_code(ac_id):
    ac = AlarmCode.query.get(ac_id)
    if not ac:
        return jsonify({'error': 'not_found'}), 404
    counts = _mapped_counts()
    mapped = counts.get(ac.code, 0)
    if mapped > 0:
        return jsonify({
            'error': 'in_use',
            'mapped_count': mapped,
            'message': f'该标准码已被 {mapped} 条驱动码引用, 请先解除映射',
        }), 409
    db.session.delete(ac)
    db.session.commit()
    return jsonify({'ok': True})
