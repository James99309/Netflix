from datetime import datetime, timezone
from app.extensions import db


class DeviceTypeDict(db.Model):
    """设备类型字典 (Sprint A.1)
    替代散落在前后端代码的 device_type 字符串硬编码.
    """
    __tablename__ = 'device_type_dict'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), nullable=False, unique=True)
    name = db.Column(db.String(64), nullable=False)
    icon = db.Column(db.String(50))
    sort_order = db.Column(db.Integer, default=50)
    deleted_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'icon': self.icon,
            'sort_order': self.sort_order,
        }
