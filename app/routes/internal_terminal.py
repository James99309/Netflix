"""terminal-north 专用内部 API (Spec B §7). X-Internal-Token 保护, 仅 terminal-north 调用."""
import os
import secrets
from functools import wraps

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models import Device, Personnel
from app.services import terminal_identity as ti

bp = Blueprint('internal_terminal', __name__)

_INTERNAL_TOKEN = os.environ.get('INTERNAL_API_TOKEN', 'internal_test')


def _internal_only(fn):
    @wraps(fn)
    def w(*a, **k):
        if request.headers.get('X-Internal-Token') != _INTERNAL_TOKEN:
            return jsonify({'code': 401, 'message': 'internal_unauthorized', 'data': None}), 401
        return fn(*a, **k)
    return w


def _user_info_for_person(p):
    return {
        'user_id': p.id, 'real_name': p.name,
        'job_number': p.employee_id or '', 'role': p.role,
        'project': {'id': p.project_id}, 'department': {'id': p.department_id},
    }


def _authenticate(data):
    """密码登录 → Personnel (终端业务凭证). 找不到/密码错 → None."""
    username = (data.get('username') or '').strip()
    password = data.get('password') or ''
    if not username:
        return None
    p = Personnel.query.filter_by(terminal_username=username).filter(
        Personnel.deleted_at.is_(None)).first()
    if p is None or not p.check_terminal_password(password):
        return None
    return p


@bp.route('/internal/terminal/login', methods=['POST'])
@_internal_only
def terminal_login():
    data = request.get_json(silent=True) or {}
    sn = data.get('sn')
    device_id = ti.device_id_by_sn(sn)
    if device_id is None:
        return jsonify({'code': 404, 'message': 'device_not_registered', 'data': None}), 404
    person = _authenticate(data)
    if person is None:
        return jsonify({'code': 401, 'message': 'invalid_credentials', 'data': None}), 401
    token = 'tk-' + secrets.token_urlsafe(18)
    ti.open_session(sn=sn, device_id=device_id, personnel_id=person.id, token=token)
    return jsonify({'code': 0, 'message': 'ok',
                    'data': {'token': token, 'user_info': _user_info_for_person(person)}})


@bp.route('/internal/terminal/logout', methods=['POST'])
@_internal_only
def terminal_logout():
    data = request.get_json(silent=True) or {}
    ti.close_session(sn=data.get('sn'), reason='closed')
    return jsonify({'code': 0, 'message': 'ok', 'data': {}})


@bp.route('/internal/terminal/session', methods=['POST'])
@_internal_only
def terminal_session():
    data = request.get_json(silent=True) or {}
    sn = data.get('sn'); kind = data.get('kind')
    device_id = ti.device_id_by_sn(sn)
    if device_id is not None:
        dev = Device.query.get(device_id)
        if dev is not None:
            dev.status = 'online' if kind == 'online' else 'offline'
        if kind in ('offline', 'superseded'):
            ti.close_session(sn=sn, reason=kind)
        elif kind == 'online':
            ti.touch(sn)
        db.session.commit()
    return jsonify({'code': 0, 'message': 'ok', 'data': {}})


@bp.route('/internal/terminal/user-info', methods=['GET'])
@_internal_only
def terminal_user_info():
    sn = request.args.get('sn')
    device_id = ti.device_id_by_sn(sn)
    pid = ti.resolve_personnel_for_device(device_id) if device_id else None
    p = Personnel.query.get(pid) if pid else None
    if p is None:
        return jsonify({'code': 404, 'message': 'no_user', 'data': None}), 404
    return jsonify({'code': 0, 'message': 'ok', 'data': _user_info_for_person(p)})


@bp.route('/internal/positioning/observe', methods=['POST'])
@_internal_only
def positioning_observe():
    from app.positioning import pipeline
    from app.positioning.adapters.pnr2100 import PNR2100Adapter
    payload = request.get_json(silent=True) or {}
    obs = PNR2100Adapter().to_observation(payload)
    if obs is None:
        return jsonify({'code': 404, 'message': 'device_not_registered', 'data': None}), 404
    try:
        pipeline.process(obs)
    except Exception as e:
        import logging
        logging.getLogger(__name__).warning('observe pipeline error: %s', e)
    return jsonify({'code': 0, 'message': 'ok', 'data': {'next_second': 10}})


@bp.route('/internal/terminal/feature-state', methods=['POST'])
@_internal_only
def terminal_feature_state():
    # 本期: 仅 ack (记录/落表后续 sprint). 不匹配触发 feature.set 由后续接.
    return jsonify({'code': 0, 'message': 'ok', 'data': {}})
