"""登录日志 + 操作日志查询端点 (admin 专属)."""
from flask import Blueprint, request, jsonify

from app.models.log import LoginLog, OperationLog
from app.utils.auth import role_required

bp = Blueprint('logs', __name__)


def _paginate(query, default_size=20, max_size=100):
    try:
        page = max(int(request.args.get('page', 1)), 1)
    except ValueError:
        page = 1
    try:
        size = min(max(int(request.args.get('page_size', default_size)), 1), max_size)
    except ValueError:
        size = default_size
    total = query.count()
    items = query.offset((page - 1) * size).limit(size).all()
    return items, total, page, size


@bp.route('/api/login-logs', methods=['GET'])
@role_required('admin')
def list_login_logs():
    q = LoginLog.query
    if request.args.get('user_id'):
        q = q.filter_by(user_id=int(request.args['user_id']))
    if request.args.get('type'):
        q = q.filter_by(type=request.args['type'])
    q = q.order_by(LoginLog.created_at.desc())

    items, total, page, size = _paginate(q)
    return jsonify({
        'items': [x.to_dict() for x in items],
        'total': total,
        'page': page,
        'page_size': size,
    })


@bp.route('/api/operation-logs', methods=['GET'])
@role_required('admin')
def list_operation_logs():
    q = OperationLog.query
    if request.args.get('user_id'):
        q = q.filter_by(user_id=int(request.args['user_id']))
    if request.args.get('type'):
        q = q.filter_by(type=request.args['type'])
    q = q.order_by(OperationLog.created_at.desc())

    items, total, page, size = _paginate(q)
    return jsonify({
        'items': [x.to_dict() for x in items],
        'total': total,
        'page': page,
        'page_size': size,
    })
