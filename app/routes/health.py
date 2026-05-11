"""Sprint 1: 健康度规则 + 项目健康度 + 历史 API.

Endpoints (plan section 4.1/4.4/4.5):
- GET    /api/health-rules                       列表 (login)
- POST   /api/health-rules                       新增 (admin)
- PUT    /api/health-rules/<int:id>              修改 (admin)
- POST   /api/health-rules/preview               预览算分 (login, body: 规则草稿 + device_id)
- GET    /api/overview/health/<int:project_id>   项目健康度 (含 systems 层级 breakdown)
- GET    /api/health/history                     历史评分 (query: scope_type, scope_id, from, to)
"""
from __future__ import annotations

from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.device import Device
from app.models.health import HealthRuleSet, HealthScoreHistory
from app.services.health_calculator import (
    compute_device_score, compute_project_score, grade,
)
from app.utils.auth import login_required, role_required


bp = Blueprint('health', __name__)


# ── 1. 规则 CRUD ──
@bp.route('/api/health-rules', methods=['GET'])
@login_required
def list_rules():
    """列出所有规则集 — 任何登录用户可读 (UI 选规则)."""
    rules = (
        db.session.query(HealthRuleSet)
        .filter(HealthRuleSet.is_active.is_(True))
        .order_by(HealthRuleSet.scope_type.desc(), HealthRuleSet.id.asc())
        .all()
    )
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
    if scope_type not in ('global', 'product_type'):
        return jsonify({'error': "scope_type must be 'global' or 'product_type'"}), 400
    weights = body.get('weights') or {'online': 0.4, 'alarm': 0.3, 'param': 0.2, 'link': 0.1}
    if not isinstance(weights, dict):
        return jsonify({'error': 'weights must be dict'}), 400
    rule = HealthRuleSet(
        name=name,
        scope_type=scope_type,
        scope_id=body.get('scope_id'),
        weights=weights,
        param_thresholds=body.get('param_thresholds') or {},
        alarm_severity_weights=body.get('alarm_severity_weights') or {},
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
    if 'scope_id' in body:
        rule.scope_id = body['scope_id']
    rule.version = (rule.version or 1) + 1
    rule.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(rule.to_dict())


# ── 2. 预览算分 ──
@bp.route('/api/health-rules/preview', methods=['POST'])
@login_required
def preview_rule():
    """传规则草稿 + device_id, 预览此规则下该设备评分.

    body: { device_id, weights?, param_thresholds?, alarm_severity_weights? }
    不写入 DB.
    """
    body = request.get_json(silent=True) or {}
    device_id = body.get('device_id')
    if not device_id:
        return jsonify({'error': 'device_id required'}), 400
    device = db.session.get(Device, int(device_id))
    if device is None or device.deleted_at is not None:
        return jsonify({'error': 'device not found'}), 404

    # 用临时 HealthRuleSet (未入库) — 不 add 到 session
    draft = HealthRuleSet(
        name='__preview__',
        scope_type='global',
        weights=body.get('weights') or {'online': 0.4, 'alarm': 0.3, 'param': 0.2, 'link': 0.1},
        param_thresholds=body.get('param_thresholds') or {},
        alarm_severity_weights=body.get('alarm_severity_weights') or {},
        is_active=True,
        version=0,
    )
    result = compute_device_score(device, rule_set=draft)
    return jsonify(result)


# ── 3. 项目健康度 ──
@bp.route('/api/overview/health/<int:project_id>', methods=['GET'])
@login_required
def project_health(project_id: int):
    """plan 4.1: 项目健康度. 含 systems 层级聚合 + 跨频合路器跳过统计."""
    # 用 default-global 规则
    rule = (
        db.session.query(HealthRuleSet)
        .filter(HealthRuleSet.name == 'default-global', HealthRuleSet.is_active.is_(True))
        .first()
    )
    return jsonify(compute_project_score(project_id, rule_set=rule))


# ── 4. 历史 ──
@bp.route('/api/health/history', methods=['GET'])
@login_required
def health_history():
    """plan 4.5: 健康度历史.

    query: scope_type (device|system|project), scope_id, from (iso), to (iso, 默认 now)
    """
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

    # naive vs aware: hypertable 存 naive UTC, 比较前转 naive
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
