from datetime import datetime, timezone

from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models.notification import Notification
from app.utils.auth import login_required

bp = Blueprint('notifications', __name__)


def _utcnow():
    return datetime.now(timezone.utc)


@bp.route('/api/notifications', methods=['GET'])
@login_required
def list_notifications():
    uid = int(get_jwt_identity())
    q = Notification.query.filter_by(user_id=uid)

    unread_only = request.args.get('unread')
    if unread_only == '1':
        q = q.filter(Notification.read_at.is_(None))

    ntype = request.args.get('type')
    if ntype:
        q = q.filter(Notification.type == ntype)

    q = q.order_by(Notification.created_at.desc())
    page = max(1, request.args.get('page', 1, type=int))
    page_size = min(100, max(1, request.args.get('page_size', 20, type=int)))
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return jsonify({
        'items': [n.to_dict() for n in items],
        'total': total,
        'page': page,
        'page_size': page_size,
    })


@bp.route('/api/notifications/unread-count', methods=['GET'])
@login_required
def unread_count():
    uid = int(get_jwt_identity())
    count = Notification.query.filter_by(user_id=uid).filter(
        Notification.read_at.is_(None)
    ).count()
    return jsonify({'count': count})


@bp.route('/api/notifications/<int:nid>/read', methods=['PUT'])
@login_required
def mark_read(nid):
    uid = int(get_jwt_identity())
    n = Notification.query.filter_by(id=nid, user_id=uid).first()
    if not n:
        return jsonify({'error': '通知不存在'}), 404
    if not n.read_at:
        n.read_at = _utcnow()
        db.session.commit()
    return jsonify(n.to_dict())


@bp.route('/api/notifications/read-all', methods=['PUT'])
@login_required
def mark_all_read():
    uid = int(get_jwt_identity())
    Notification.query.filter_by(user_id=uid).filter(
        Notification.read_at.is_(None)
    ).update({'read_at': _utcnow()}, synchronize_session=False)
    db.session.commit()
    return jsonify({'ok': True})
