"""PNR2100 终端登录会话 — 登录驱动的 person↔SN设备 活动绑定 (Spec B §5).
归属优先级: 活动 terminal_session > device_bindings 预设."""
from datetime import datetime
from app.extensions import db


class TerminalSession(db.Model):
    __tablename__ = 'terminal_sessions'

    id = db.Column(db.Integer, primary_key=True)
    sn = db.Column(db.String(64), nullable=False, index=True)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id'), nullable=False, index=True)
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id'), nullable=True)
    token = db.Column(db.String(128))
    login_at = db.Column(db.DateTime, default=datetime.utcnow)
    logout_at = db.Column(db.DateTime, nullable=True)      # NULL = 活动会话
    last_seen_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(16), default='active')    # active/closed/superseded

    def to_dict(self):
        return {
            'id': self.id, 'sn': self.sn, 'device_id': self.device_id,
            'personnel_id': self.personnel_id, 'status': self.status,
            'login_at': self.login_at.isoformat() + 'Z' if self.login_at else None,
            'logout_at': self.logout_at.isoformat() + 'Z' if self.logout_at else None,
        }
