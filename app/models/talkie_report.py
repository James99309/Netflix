from datetime import datetime, timezone

from app.extensions import db


class TalkieReport(db.Model):
    """对讲机位置/电量上报 — 由边缘网关从老驱动采集后上云。"""
    __tablename__ = 'talkie_reports'

    id = db.Column(db.Integer, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'),
                          nullable=True, index=True)
    device_code = db.Column(db.String(64), nullable=True, index=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'),
                           nullable=True, index=True)

    battery = db.Column(db.Integer, nullable=True)
    lng = db.Column(db.Float, nullable=True)
    lat = db.Column(db.Float, nullable=True)

    reported_at = db.Column(db.DateTime, nullable=True, index=True)
    raw = db.Column(db.JSON, nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self, device_map=None):
        d = {
            'id': self.id,
            'device_id': self.device_id,
            'device_code': self.device_code,
            'device_name': None,
            'project_id': self.project_id,
            'battery': self.battery,
            'lng': self.lng,
            'lat': self.lat,
            'reported_at': self.reported_at.isoformat() if self.reported_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if device_map and self.device_id in device_map:
            d['device_name'] = device_map[self.device_id].name
        return d
