"""@audit_log 装饰器：为 2xx 响应自动写 OperationLog."""
from functools import wraps

from flask import request
from flask_jwt_extended import get_jwt_identity

from app.extensions import db
from app.models.log import OperationLog


def audit_log(op_type, content_template=None):
    """在装饰端点成功返回 2xx 后写一条 OperationLog。

    content_template 可用 {account} / {uid} 等 placeholder 引用
    request.json 和 view_args（kwargs）中的值。渲染失败时退化为 op_type。
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            resp = fn(*args, **kwargs)
            status = resp[1] if isinstance(resp, tuple) and len(resp) >= 2 else 200
            if 200 <= status < 300:
                try:
                    identity = get_jwt_identity()
                    user_id = int(identity) if identity else None
                    payload = request.get_json(silent=True) or {}
                    try:
                        content = (content_template or op_type).format(**payload, **kwargs)
                    except (KeyError, IndexError):
                        content = op_type
                    db.session.add(OperationLog(
                        user_id=user_id,
                        type=op_type,
                        content=content[:500],
                        ip=request.remote_addr or '',
                    ))
                    db.session.commit()
                except Exception:
                    db.session.rollback()
            return resp
        return wrapper
    return decorator
