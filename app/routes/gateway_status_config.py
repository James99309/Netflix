"""网关运行状态阈值配置端点 (periods-based)."""

import logging

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt, verify_jwt_in_request
from flask_jwt_extended.exceptions import NoAuthorizationError

from app.extensions import db
from app.models.gateway_status_config import GatewayStatusConfig
from app.models.log import OperationLog
from app.utils.auth import role_required


bp = Blueprint('gateway_status_config', __name__)
logger = logging.getLogger(__name__)


def _current_user_id():
    try:
        verify_jwt_in_request(optional=True)
        claims = get_jwt() or {}
        sub = claims.get('sub')
        return sub if isinstance(sub, int) else None
    except NoAuthorizationError:
        return None


@bp.route('/api/admin/gateway-status-config', methods=['GET'])
@role_required('admin', 'edge_gateway')
def get_status_config():
    cfg = GatewayStatusConfig.get_or_create()
    return jsonify(cfg.to_dict())


@bp.route('/api/admin/gateway-status-config', methods=['PATCH'])
@role_required('admin')
def update_status_config():
    data = request.get_json(silent=True) or {}
    cfg = GatewayStatusConfig.get_or_create()

    def _coerce(key, min_v, max_v):
        if key in data:
            v = int(data[key])
            if v < min_v or v > max_v:
                raise ValueError(f'{key} out of range [{min_v},{max_v}]')
            return v
        return None

    try:
        period = _coerce('heartbeat_period_sec', 1, 300)
        unstable = _coerce('unstable_threshold_periods', 1, 100000)
        offline = _coerce('offline_threshold_periods', 1, 100000)
        long_off = _coerce('long_offline_threshold_periods', 1, 100000)
    except (ValueError, TypeError) as e:
        return jsonify({'error': str(e)}), 400

    new_unstable = unstable if unstable is not None else cfg.unstable_threshold_periods
    new_offline = offline if offline is not None else cfg.offline_threshold_periods
    new_long = long_off if long_off is not None else cfg.long_offline_threshold_periods
    if not (new_unstable < new_offline < new_long):
        return jsonify({
            'error': f'thresholds must be strictly increasing: '
                     f'unstable({new_unstable}) < offline({new_offline}) < long_offline({new_long}) (周期)',
        }), 400

    if period is not None: cfg.heartbeat_period_sec = period
    if unstable is not None: cfg.unstable_threshold_periods = unstable
    if offline is not None: cfg.offline_threshold_periods = offline
    if long_off is not None: cfg.long_offline_threshold_periods = long_off
    cfg.updated_by = _current_user_id()
    db.session.commit()

    try:
        db.session.add(OperationLog(
            user_id=_current_user_id(),
            type='update_gateway_status_config',
            content=f'period={cfg.heartbeat_period_sec}s unstable={cfg.unstable_threshold_periods}p '
                    f'offline={cfg.offline_threshold_periods}p '
                    f'long_offline={cfg.long_offline_threshold_periods}p',
            ip=request.remote_addr or '',
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()

    return jsonify(cfg.to_dict())
