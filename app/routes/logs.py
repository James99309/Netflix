"""登录日志 + 操作日志查询端点.

- admin: 可查任意用户, 可不带 user_id 看全局
- 非 admin: 强制只看自己的登录/操作记录 (忽略前端传的 user_id)
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity

from app.models.log import LoginLog, OperationLog
from app.utils.auth import login_required, user_role_slugs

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


def _is_admin(user_id: int) -> bool:
    try:
        return 'admin' in user_role_slugs(user_id)
    except Exception:
        return False


@bp.route('/api/login-logs', methods=['GET'])
@login_required
def list_login_logs():
    uid = int(get_jwt_identity())
    admin = _is_admin(uid)

    q = LoginLog.query
    if admin:
        # admin 可按 user_id 过滤或看全部
        if request.args.get('user_id'):
            q = q.filter_by(user_id=int(request.args['user_id']))
    else:
        # 非 admin 强制只看自己
        q = q.filter_by(user_id=uid)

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
@login_required
def list_operation_logs():
    uid = int(get_jwt_identity())
    admin = _is_admin(uid)

    q = OperationLog.query
    if admin:
        if request.args.get('user_id'):
            q = q.filter_by(user_id=int(request.args['user_id']))
    else:
        q = q.filter_by(user_id=uid)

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
