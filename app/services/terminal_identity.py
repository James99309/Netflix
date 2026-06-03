"""PNR2100 终端身份/会话 — 登录驱动绑定 + 归属解析 (Spec B §5)."""
from datetime import datetime
from typing import Optional

from app.extensions import db
from app.models import Device, DeviceBinding
from app.models.terminal_session import TerminalSession


def device_id_by_sn(sn: str) -> Optional[int]:
    if not sn:
        return None
    d = Device.query.filter_by(sn=sn).filter(Device.deleted_at.is_(None)).first()
    return d.id if d else None


def open_session(sn: str, device_id: int, personnel_id: Optional[int], token: str) -> TerminalSession:
    """建/刷新活动会话: 先关该设备其它活动会话(部分唯一索引保证至多 1), 再开新会话."""
    _close_active(device_id, reason='superseded')
    s = TerminalSession(sn=sn, device_id=device_id, personnel_id=personnel_id,
                        token=token, login_at=datetime.utcnow(),
                        last_seen_at=datetime.utcnow(), status='active')
    db.session.add(s)
    db.session.commit()
    return s


def close_session(sn: str = None, device_id: int = None, reason: str = 'closed') -> int:
    q = TerminalSession.query.filter(TerminalSession.logout_at.is_(None))
    if device_id is not None:
        q = q.filter(TerminalSession.device_id == device_id)
    if sn is not None:
        q = q.filter(TerminalSession.sn == sn)
    n = 0
    for s in q.all():
        s.logout_at = datetime.utcnow()
        s.status = reason
        n += 1
    db.session.commit()
    return n


def _close_active(device_id: int, reason: str) -> None:
    for s in TerminalSession.query.filter(
            TerminalSession.device_id == device_id,
            TerminalSession.logout_at.is_(None)).all():
        s.logout_at = datetime.utcnow()
        s.status = reason


def touch(sn: str) -> None:
    s = TerminalSession.query.filter_by(sn=sn).filter(
        TerminalSession.logout_at.is_(None)).first()
    if s:
        s.last_seen_at = datetime.utcnow()
        db.session.commit()


def resolve_personnel_for_device(device_id: int) -> Optional[int]:
    """归属解析: 活动 terminal_session 优先, 否则回退 device_bindings 预设."""
    s = TerminalSession.query.filter_by(device_id=device_id).filter(
        TerminalSession.logout_at.is_(None)).first()
    if s and s.personnel_id is not None:
        return s.personnel_id
    b = DeviceBinding.query.filter_by(device_id=device_id, unbound_at=None).first()
    return b.personnel_id if b else None
