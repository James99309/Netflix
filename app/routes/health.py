"""Sprint 1: 健康度规则 + 项目健康度 + 历史 API. (2026-05-11 修正版)

修正点:
- 反馈 1: scope_type 新增 'system' 维度, GET 加 scope_type/scope_id 过滤
- 反馈 4: POST/PUT 接 included_device_ids
- 反馈 5: preview 加 scope='device'|'system' 双模式
- 反馈 1 续: DELETE 端点 (保护 default-global)
"""
from __future__ import annotations

from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.device import Device
from app.models.health import HealthRuleSet, HealthScoreHistory
from app.services.health_calculator import (
    compute_device_score, compute_project_score, compute_system_score, grade,
)
from app.utils.auth import login_required, role_required


bp = Blueprint('health', __name__)

ALLOWED_SCOPE_TYPES = ('global', 'system', 'product_type')


# ── 1. 规则 CRUD ──
@bp.route('/api/health-rules', methods=['GET'])
@login_required
def list_rules():
    """列出规则集. 可选过滤: ?scope_type=&scope_id=

    例: GET /api/health-rules?scope_type=system&scope_id=3 → 仅返绑定 system 3 的规则
    """
    q = db.session.query(HealthRuleSet).filter(HealthRuleSet.is_active.is_(True))
    scope_type = (request.args.get('scope_type') or '').strip()
    if scope_type:
        if scope_type not in ALLOWED_SCOPE_TYPES:
            return jsonify({'error': f'scope_type must be one of {ALLOWED_SCOPE_TYPES}'}), 400
        q = q.filter(HealthRuleSet.scope_type == scope_type)
    scope_id = request.args.get('scope_id', type=int)
    if scope_id is not None:
        q = q.filter(HealthRuleSet.scope_id == scope_id)
    rules = q.order_by(HealthRuleSet.scope_type.desc(), HealthRuleSet.id.asc()).all()
    return jsonify({'items': [r.to_dict() for r in rules]})


@bp.route('/api/health-rules', methods=['POST'])
@role_required('admin')
def create_rule():
    """新增规则 (admin). version 默认 1."""
    body = request.get_json(silent=True) or {}
    name = (body.get('name') or '').strip()
    scope_type = (body.get('scope_type') or 'global').strip()
    if not name:
        return jsonify({'error': 'name required'}), 400
    if scope_type not in ALLOWED_SCOPE_TYPES:
        return jsonify({'error': f'scope_type must be one of {ALLOWED_SCOPE_TYPES}'}), 400
    if scope_type in ('system', 'product_type') and not body.get('scope_id'):
        return jsonify({'error': f"scope_id required when scope_type='{scope_type}'"}), 400

    weights = body.get('weights') or {'online': 0.4, 'alarm': 0.3, 'param': 0.2, 'link': 0.1}
    if not isinstance(weights, dict):
        return jsonify({'error': 'weights must be dict'}), 400
    included = body.get('included_device_ids') or []
    if not isinstance(included, list):
        return jsonify({'error': 'included_device_ids must be list'}), 400

    rule = HealthRuleSet(
        name=name,
        scope_type=scope_type,
        scope_id=body.get('scope_id'),
        weights=weights,
        param_thresholds=body.get('param_thresholds') or {},
        alarm_severity_weights=body.get('alarm_severity_weights') or {},
        included_device_ids=included,
        is_active=True,
        version=1,
    )
    db.session.add(rule)
    db.session.commit()
    return jsonify(rule.to_dict()), 201


@bp.route('/api/health-rules/<int:rid>', methods=['PUT'])
@role_required('admin')
def update_rule(rid: int):
    """修改规则 (admin). version 自增."""
    rule = db.session.get(HealthRuleSet, rid)
    if rule is None or not rule.is_active:
        return jsonify({'error': 'rule not found'}), 404
    body = request.get_json(silent=True) or {}
    if 'name' in body:
        name = (body.get('name') or '').strip()
        if not name:
            return jsonify({'error': 'name cannot be empty'}), 400
        rule.name = name
    if 'weights' in body:
        if not isinstance(body['weights'], dict):
            return jsonify({'error': 'weights must be dict'}), 400
        rule.weights = body['weights']
    if 'param_thresholds' in body:
        rule.param_thresholds = body['param_thresholds'] or {}
    if 'alarm_severity_weights' in body:
        rule.alarm_severity_weights = body['alarm_severity_weights'] or {}
    if 'included_device_ids' in body:
        if not isinstance(body['included_device_ids'], list):
            return jsonify({'error': 'included_device_ids must be list'}), 400
        rule.included_device_ids = body['included_device_ids']
    if 'scope_id' in body:
        rule.scope_id = body['scope_id']
    if 'scope_type' in body:
        st = (body.get('scope_type') or '').strip()
        if st not in ALLOWED_SCOPE_TYPES:
            return jsonify({'error': f'scope_type must be one of {ALLOWED_SCOPE_TYPES}'}), 400
        rule.scope_type = st
    rule.version = (rule.version or 1) + 1
    rule.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(rule.to_dict())


@bp.route('/api/health-rules/<int:rid>', methods=['DELETE'])
@role_required('admin')
def delete_rule(rid: int):
    """软删规则. default-global 受保护不让删."""
    rule = db.session.get(HealthRuleSet, rid)
    if rule is None or not rule.is_active:
        return jsonify({'error': 'rule not found'}), 404
    if rule.name == 'default-global':
        return jsonify({'error': 'default-global rule is built-in, cannot delete'}), 403
    rule.is_active = False
    rule.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify({'deleted': True, 'id': rid})


# ── 2. 预览算分 (反馈 5: 拆系统/设备双模式) ──
@bp.route('/api/health-rules/preview', methods=['POST'])
@login_required
def preview_rule():
    """预览算分. body 任选:
      - scope='device' + device_id  → 单设备分
      - scope='system' + system_id  → 系统聚合 (走 included_device_ids 过滤)
    其余字段 (weights / param_thresholds / alarm_severity_weights / included_device_ids) 任传, 不入库.
    """
    body = request.get_json(silent=True) or {}
    scope = (body.get('scope') or 'device').strip()

    # 构造临时 rule (未入 session)
    draft = HealthRuleSet(
        name='__preview__',
        scope_type='global',
        weights=body.get('weights') or {'online': 0.4, 'alarm': 0.3, 'param': 0.2, 'link': 0.1},
        param_thresholds=body.get('param_thresholds') or {},
        alarm_severity_weights=body.get('alarm_severity_weights') or {},
        included_device_ids=body.get('included_device_ids') or [],
        is_active=True,
        version=0,
    )

    if scope == 'device':
        device_id = body.get('device_id')
        if not device_id:
            return jsonify({'error': "device_id required when scope='device'"}), 400
        device = db.session.get(Device, int(device_id))
        if device is None or device.deleted_at is not None:
            return jsonify({'error': 'device not found'}), 404
        return jsonify(compute_device_score(device, rule_set=draft))

    if scope == 'system':
        system_id = body.get('system_id')
        if not system_id:
            return jsonify({'error': "system_id required when scope='system'"}), 400
        return jsonify(compute_system_score(int(system_id), rule_set=draft))

    return jsonify({'error': "scope must be 'device' or 'system'"}), 400


# ── 3. 项目健康度 ──
@bp.route('/api/overview/health/<int:project_id>', methods=['GET'])
@login_required
def project_health(project_id: int):
    """plan 4.1: 项目健康度. 各系统按 scope_type=system 规则分层查 (反馈 1)."""
    return jsonify(compute_project_score(project_id, rule_set=None))


# ── 4. 历史 ──
@bp.route('/api/health/history', methods=['GET'])
@login_required
def health_history():
    scope_type = (request.args.get('scope_type') or '').strip()
    scope_id = request.args.get('scope_id', type=int)
    if scope_type not in ('device', 'system', 'project') or not scope_id:
        return jsonify({'error': 'scope_type (device|system|project) + scope_id required'}), 400
    to_str = request.args.get('to')
    from_str = request.args.get('from')
    try:
        to_ts = datetime.fromisoformat(to_str.replace('Z', '+00:00')) if to_str else datetime.utcnow()
        from_ts = (
            datetime.fromisoformat(from_str.replace('Z', '+00:00')) if from_str
            else to_ts - timedelta(days=7)
        )
    except ValueError:
        return jsonify({'error': 'invalid datetime format (use ISO 8601)'}), 400

    if to_ts.tzinfo is not None:
        to_ts = to_ts.replace(tzinfo=None)
    if from_ts.tzinfo is not None:
        from_ts = from_ts.replace(tzinfo=None)

    rows = (
        db.session.query(HealthScoreHistory)
        .filter(
            HealthScoreHistory.scope_type == scope_type,
            HealthScoreHistory.scope_id == scope_id,
            HealthScoreHistory.ts >= from_ts,
            HealthScoreHistory.ts <= to_ts,
        )
        .order_by(HealthScoreHistory.ts.asc())
        .all()
    )
    return jsonify({
        'scope_type': scope_type,
        'scope_id': scope_id,
        'from': from_ts.isoformat(),
        'to': to_ts.isoformat(),
        'items': [r.to_dict() for r in rows],
    })
