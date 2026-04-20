"""设备参数最新值(值存储表)

区别于 driver_params(驱动参数定义模板):本表按设备粒度保存"当前值",
由边缘网关在 /connect/updateDriveInfo 收到驱动参数上报后 upsert 并
通过 POST /api/devices/by-code/<code>/params 上云到此表。
"""

from datetime import datetime, timezone

from app.extensions import db


class DeviceParamValue(db.Model):
    """单设备单参数的最新值 — (device_id, param_code) 唯一。"""

    __tablename__ = 'device_param_values'

    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(
        db.Integer,
        db.ForeignKey('devices.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    param_code = db.Column(db.String(64), nullable=False)
    param_name = db.Column(db.String(128), nullable=True)
    value = db.Column(db.String(255), nullable=True)
    unit = db.Column(db.String(32), nullable=True)
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    __table_args__ = (
        db.UniqueConstraint('device_id', 'param_code', name='uq_device_param_values'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'device_id': self.device_id,
            'param_code': self.param_code,
            'param_name': self.param_name,
            'value': self.value,
            'unit': self.unit,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
