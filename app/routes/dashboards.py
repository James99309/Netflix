"""用户看板 CRUD (Sprint S3-2, 2026-05-23).

设备中心 / 实时看板页用. per-user 看板列表 + 看板内卡片管理.
"""
from __future__ import annotations
from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models.user_dashboard import UserDashboard, UserDashboardCard
from app.utils.auth import login_required


bp = Blueprint('dashboards', __name__)
CARD_LIMIT = 16


def _current_user_id() -> int:
    return int(get_jwt_identity())


def _owned_or_response(did):
    """返回 (dashboard, error_response).

    dashboard 取到 + 属当前用户 -> (d, None)
    取不到                    -> (None, 404)
    属他人                    -> (None, 403)
    """
    d = UserDashboard.query.get(did)
    if not d:
        return None, (jsonify({'error': 'dashboard not found'}), 404)
    if d.user_id != _current_user_id():
        return None, (jsonify({'error': 'forbidden'}), 403)
    return d, None


@bp.route('/api/dashboards', methods=['GET'])
@login_required
def list_dashboards():
    uid = _current_user_id()
    items = UserDashboard.query.filter_by(user_id=uid) \
                .order_by(UserDashboard.tab_order, UserDashboard.id).all()
    return jsonify({'items': [d.to_dict() for d in items]})


@bp.route('/api/dashboards', methods=['POST'])
@login_required
def create_dashboard():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    if not name:
        return jsonify({'error': 'name required'}), 400
    uid = _current_user_id()
    max_order = db.session.query(db.func.coalesce(db.func.max(UserDashboard.tab_order), 0)) \
                  .filter_by(user_id=uid).scalar() or 0
    d = UserDashboard(user_id=uid, name=name[:64], tab_order=max_order + 1)
    db.session.add(d)
    db.session.commit()
    return jsonify(d.to_dict()), 201


@bp.route('/api/dashboards/<int:did>', methods=['GET'])
@login_required
def get_dashboard(did):
    d, err = _owned_or_response(did)
    if err:
        return err
    return jsonify(d.to_dict())


@bp.route('/api/dashboards/<int:did>', methods=['PATCH'])
@login_required
def patch_dashboard(did):
    d, err = _owned_or_response(did)
    if err:
        return err
    data = request.get_json() or {}
    if 'name' in data:
        n = (data['name'] or '').strip()
        if not n:
            return jsonify({'error': 'name cannot be empty'}), 400
        d.name = n[:64]
    if 'tab_order' in data:
        try:
            d.tab_order = int(data['tab_order'])
        except (TypeError, ValueError):
            return jsonify({'error': 'tab_order must be int'}), 400
    db.session.commit()
    return jsonify(d.to_dict())


@bp.route('/api/dashboards/<int:did>', methods=['DELETE'])
@login_required
def delete_dashboard(did):
    d, err = _owned_or_response(did)
    if err:
        return err
    db.session.delete(d)
    db.session.commit()
    return jsonify({'ok': True})


@bp.route('/api/dashboards/<int:did>/cards', methods=['POST'])
@login_required
def add_cards(did):
    d, err = _owned_or_response(did)
    if err:
        return err
    data = request.get_json() or {}
    new_cards = data.get('cards') or []
    if not isinstance(new_cards, list):
        return jsonify({'error': 'cards must be a list'}), 400
    existing = len(d.cards)
    if existing + len(new_cards) > CARD_LIMIT:
        return jsonify({
            'error': f'card limit exceeded (max {CARD_LIMIT}, current {existing}, requested +{len(new_cards)})'
        }), 400
    max_order = max([c.card_order for c in d.cards], default=-1)
    for i, c in enumerate(new_cards):
        try:
            dvid = int(c['device_id'])
        except (KeyError, TypeError, ValueError):
            return jsonify({'error': f'card[{i}].device_id missing or invalid'}), 400
        metric = str(c.get('metric', ''))[:64]
        if not metric:
            return jsonify({'error': f'card[{i}].metric required'}), 400
        db.session.add(UserDashboardCard(
            dashboard_id=did,
            device_id=dvid,
            metric=metric,
            display_mode=str(c.get('display_mode', 'current'))[:16],
            card_order=max_order + 1 + i,
        ))
    db.session.commit()
    db.session.refresh(d)
    return jsonify(d.to_dict()), 201


@bp.route('/api/dashboards/<int:did>/cards/<int:cid>', methods=['PATCH'])
@login_required
def patch_card(did, cid):
    d, err = _owned_or_response(did)
    if err:
        return err
    c = UserDashboardCard.query.filter_by(id=cid, dashboard_id=did).first()
    if not c:
        return jsonify({'error': 'card not found'}), 404
    data = request.get_json() or {}
    if 'metric' in data:
        m = str(data['metric'] or '')[:64]
        if not m:
            return jsonify({'error': 'metric cannot be empty'}), 400
        c.metric = m
    if 'display_mode' in data:
        mode = str(data['display_mode'] or 'current')[:16]
        if mode not in ('current', 'avg', 'max', 'min'):
            return jsonify({'error': "display_mode must be one of current/avg/max/min"}), 400
        c.display_mode = mode
    if 'card_order' in data:
        try:
            c.card_order = int(data['card_order'])
        except (TypeError, ValueError):
            return jsonify({'error': 'card_order must be int'}), 400
    db.session.commit()
    return jsonify(c.to_dict())


@bp.route('/api/dashboards/<int:did>/cards/<int:cid>', methods=['DELETE'])
@login_required
def delete_card(did, cid):
    d, err = _owned_or_response(did)
    if err:
        return err
    c = UserDashboardCard.query.filter_by(id=cid, dashboard_id=did).first()
    if not c:
        return jsonify({'error': 'card not found'}), 404
    db.session.delete(c)
    db.session.commit()
    return jsonify({'ok': True})
