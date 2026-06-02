"""定位配置中心 API (spec §8.2 + §8.3). 7 config + 2 read-only.

写操作 (PUT/POST/DELETE/restore) 限管理员等价角色。

角色检查: 本项目同时存在两套角色体系 ——
  1. 合并字段 User.role (admin/service/fire/operator) — 旧但仍在用
  2. RBAC 角色 slug (admin/engineer/operator/viewer) via app.utils.auth.user_role_slugs
配置中心写权限取「管理员等价」: User.role in ('admin','service') 或 RBAC slug 含 'admin'。
"""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from app.utils.auth import login_required, user_role_slugs
from app.positioning.storage import rules_repo, calibration_repo, zone_repo

bp = Blueprint('location_rules', __name__)

# 合并字段 User.role 上的管理员等价值
_WRITE_LEGACY_ROLES = ('admin', 'service')
# RBAC 角色 slug 上的管理员等价值
_WRITE_SLUGS = ('admin',)


def _can_write():
    uid = get_jwt_identity()
    from app.models import User
    u = User.query.get(uid)
    if u is not None and getattr(u, 'role', None) in _WRITE_LEGACY_ROLES:
        return True
    slugs = user_role_slugs(uid)
    return any(s in _WRITE_SLUGS for s in slugs)


# ---------------------------------------------------------------------------
# S2-9: GET (全量 / 按 scope)
# ---------------------------------------------------------------------------
@bp.route('/api/location-rules', methods=['GET'])
@login_required
def get_location_rules():
    scope = request.args.get('scope')
    if scope:
        return jsonify(rules_repo.get_by_scope(scope))
    return jsonify(rules_repo.get_all())


# ---------------------------------------------------------------------------
# S2-10: 写 endpoint
# ---------------------------------------------------------------------------
@bp.route('/api/location-rules', methods=['PUT'])
@login_required
def put_location_rules():
    if not _can_write():
        return jsonify({'error': 'forbidden'}), 403
    payload = request.get_json(silent=True) or {}
    try:
        rules_repo.put_all(payload, get_jwt_identity())
    except Exception as e:
        return jsonify({'error': str(e)}), 400
    return jsonify(rules_repo.get_all())


# NOTE: 静态规则 /api/location-rules/restore-defaults (POST) 与动态
# /api/location-rules/<scope> (POST) 共存。Werkzeug URL map 静态规则优先级
# 高于动态规则, 故 restore-defaults 不会被 <scope> 吞 (已通过测试验证路由命中)。
@bp.route('/api/location-rules/restore-defaults', methods=['POST'])
@login_required
def restore_location_rule_defaults():
    if not _can_write():
        return jsonify({'error': 'forbidden'}), 403
    scope = (request.get_json(silent=True) or {}).get('scope', 'all')
    rules_repo.restore_defaults(scope, get_jwt_identity())
    return jsonify(rules_repo.get_all())


@bp.route('/api/location-rules/<scope>', methods=['POST'])
@login_required
def create_location_rule(scope):
    if not _can_write():
        return jsonify({'error': 'forbidden'}), 403
    item = request.get_json(silent=True) or {}
    try:
        rid = rules_repo.create_one(scope, item, get_jwt_identity())
    except Exception as e:
        return jsonify({'error': str(e)}), 400
    return jsonify({'id': rid}), 201


@bp.route('/api/location-rules/<int:rid>', methods=['PUT'])
@login_required
def update_location_rule(rid):
    if not _can_write():
        return jsonify({'error': 'forbidden'}), 403
    item = request.get_json(silent=True) or {}
    if not rules_repo.update_one(rid, item, get_jwt_identity()):
        return jsonify({'error': 'not found'}), 404
    return jsonify({'id': rid})


@bp.route('/api/location-rules/<int:rid>', methods=['DELETE'])
@login_required
def delete_location_rule(rid):
    if not _can_write():
        return jsonify({'error': 'forbidden'}), 403
    try:
        ok = rules_repo.delete_one(rid)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    if not ok:
        return jsonify({'error': 'not found'}), 404
    return jsonify({'deleted': rid})


# ---------------------------------------------------------------------------
# S2-11: 校准 + 分区 read-only
# ---------------------------------------------------------------------------
@bp.route('/api/calibrations', methods=['GET'])
@login_required
def get_calibrations():
    floor_id = request.args.get('floor_id', type=int)
    if floor_id is None:
        return jsonify({'error': 'floor_id required'}), 400
    return jsonify({'items': calibration_repo.list_by_floor(floor_id)})


@bp.route('/api/floor-zones', methods=['GET'])
@login_required
def get_floor_zones():
    floor_id = request.args.get('floor_id', type=int)
    if floor_id is None:
        return jsonify({'error': 'floor_id required'}), 400
    return jsonify({'items': zone_repo.list_by_floor(floor_id)})
