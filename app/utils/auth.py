from datetime import datetime, timezone
from functools import wraps
import ipaddress
from flask import jsonify, request
from flask_jwt_extended import get_jwt, verify_jwt_in_request


def _is_valid_ipv4(s: str) -> bool:
    if not s:
        return False
    try:
        ipaddress.IPv4Address(s)
        return True
    except (ValueError, ipaddress.AddressValueError):
        return False


def login_required(fn):
    """Require a valid admin-console JWT.

    Rejects applet tokens (type='applet') so applet clients can't reach admin
    endpoints. Service-account tokens (type='service_account') are also
    rejected here — they are machine clients and should only hit endpoints
    gated by role_required() that explicitly whitelist their role.
    """
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        token_type = get_jwt().get('type')
        if token_type == 'applet':
            return jsonify({'error': 'admin token required'}), 403
        if token_type == 'service_account':
            return jsonify({'error': 'admin token required'}), 403
        return fn(*args, **kwargs)
    return wrapper


def role_required(*roles):
    """Require the current identity (user OR service account) to have one of the specified roles.

    Supports two identity types:
    - type='admin' / missing: user JWT, role taken from user record
    - type='service_account': machine JWT (edge gateway etc), role from service_accounts table

    Both share the same JWT verification infrastructure; only the identity source differs.
    Applet tokens are always rejected from role-gated endpoints.
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            if claims.get('type') == 'applet':
                return jsonify({'error': 'admin token required'}), 403
            if claims.get('role') not in roles:
                return jsonify({'error': '权限不足'}), 403
            # For service accounts, additionally verify the account is still enabled
            # (short-circuit revocation — don't wait for JWT to expire)
            if claims.get('type') == 'service_account':
                from app.models.service_account import ServiceAccount
                sa_id = claims.get('sa_id')
                sa = ServiceAccount.query.filter_by(
                    id=sa_id, enabled=True, deleted_at=None
                ).first()
                if not sa:
                    return jsonify({'error': 'service account disabled'}), 403
                # G-009: 每次 API 调用更新 last_used_at (去抖: >30s 才 commit,避免每请求 UPDATE)
                # 修复之前只在换 token 时更新的 bug,这导致 last_used_at 是 12h 粒度,
                # UI 用它判定在线/离线会误报离线。
                now = datetime.now(timezone.utc)
                last = sa.last_used_at
                # DB 里 TIMESTAMP WITHOUT TIME ZONE 存的是 naive UTC,
                # 比较前必须统一时区 (naive-naive 或 aware-aware)
                if last and last.tzinfo is None:
                    last = last.replace(tzinfo=timezone.utc)
                # 去抖从 10s 降到 1s, 支持 G-014 秒级心跳
                if not last or (now - last).total_seconds() > 1:
                    sa.last_used_at = now
                    # G-015: 真实 LAN IP 上报。边缘在 token 换发 (每 12h) 时带 X-Edge-LAN-IP.
                    # 该 header 存在就更新 last_used_ip; 普通请求没 header 时保留原值
                    # (避免 Docker 网桥 IP 覆盖掉真实 IP)。
                    # 仅 last_used_ip 还是空时, 才用 remote_addr 做兜底。
                    forwarded = (request.headers.get('X-Edge-LAN-IP') or '').strip()
                    if _is_valid_ipv4(forwarded):
                        sa.last_used_ip = forwarded
                    elif not sa.last_used_ip:
                        sa.last_used_ip = request.remote_addr
                    from app.extensions import db
                    db.session.commit()
            return fn(*args, **kwargs)
        return wrapper
    return decorator
