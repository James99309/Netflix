"""设备白名单操作日志 — H.7+ 引入."""
from datetime import datetime, timezone
from app.extensions import db


class DeviceOpLog(db.Model):
    __tablename__ = 'device_op_logs'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, index=True)
    device_id = db.Column(db.Integer, index=True)
    device_alias = db.Column(db.String(100))
    device_ip = db.Column(db.String(64))
    action = db.Column(db.String(20), nullable=False)
    result = db.Column(db.String(20), nullable=False)
    detail = db.Column(db.Text)
    operator = db.Column(db.String(64))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'device_id': self.device_id,
            'device_alias': self.device_alias,
            'device_ip': self.device_ip,
            'action': self.action,
            'result': self.result,
            'detail': self.detail,
            'operator': self.operator,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
