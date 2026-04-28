from datetime import datetime, timezone

from sqlalchemy import UniqueConstraint
from app.extensions import db


class Beacon(db.Model):
    __tablename__ = 'beacons'
    __table_args__ = (
        UniqueConstraint('floor_id', 'major', 'minor', name='uq_beacons_floor_major_minor'),
    )

    id = db.Column(db.Integer, primary_key=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='CASCADE'), nullable=False)
    anchor_x = db.Column(db.Float, nullable=False)   # 信标位置 X, 单位=米, 原点=楼层图纸左上 [契约 v1]
    anchor_y = db.Column(db.Float, nullable=False)   # 信标位置 Y, 单位=米
    major = db.Column(db.Integer, nullable=False)    # iBeacon major (0-65535)
    minor = db.Column(db.Integer, nullable=False)    # iBeacon minor (0-65535)
    tx_power = db.Column(db.Integer, nullable=True, default=-59)  # 校准 RSSI @ 1米, dBm
    name = db.Column(db.String(100), nullable=True)
    mac_address = db.Column(db.String(17), nullable=True)  # BLE MAC (XX:XX:XX:XX:XX:XX)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'floor_id': self.floor_id,
            'anchor_x': self.anchor_x,
            'anchor_y': self.anchor_y,
            'major': self.major,
            'minor': self.minor,
            'tx_power': self.tx_power,
            'name': self.name,
            'mac_address': self.mac_address,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
