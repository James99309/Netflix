from datetime import datetime, timezone

from app.extensions import db


class AlarmCode(db.Model):
    __tablename__ = 'alarm_codes'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    level = db.Column(db.String(10), nullable=False, default='medium')  # critical/high/medium/low
    icon = db.Column(db.String(100))

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'level': self.level,
            'icon': self.icon,
        }


class Alarm(db.Model):
    __tablename__ = 'alarms'

    id = db.Column(db.Integer, primary_key=True)

    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))
    alarm_type = db.Column(db.String(20), nullable=False)
    alarm_times = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(10), nullable=False, default='pending')
    # status: 'pending'（旧 "0" 未处理）/ 'processing'（旧 "2" 处理中）/ 'handled'（旧 "1" 已处理）

    alarm_name = db.Column(db.String(100))
    system_id = db.Column(db.Integer, nullable=True, default=0)

    location_desc = db.Column(db.String(200))
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'))
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'))
    position_lng = db.Column(db.Float)
    position_lat = db.Column(db.Float)

    handled_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    handled_at = db.Column(db.DateTime)
    handle_note = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self, device_map=None, user_map=None, code_map=None):
        d = {
            'id': self.id,
            'device_id': self.device_id,
            'system_id': self.system_id,
            'alarm_type': self.alarm_type,
            'alarm_name': self.alarm_name,
            'alarm_times': self.alarm_times,
            'status': self.status,
            'location_desc': self.location_desc,
            'area_id': self.area_id,
            'floor_id': self.floor_id,
            'pos': [self.position_lng, self.position_lat] if self.position_lng is not None else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'handled_at': self.handled_at.isoformat() if self.handled_at else None,
            'handled_by': self.handled_by,
            'handle_note': self.handle_note,
        }
        if device_map and self.device_id in device_map:
            dev = device_map[self.device_id]
            d['device_name'] = dev.name
            d['device_type'] = dev.device_type
            if dev.device_type_id:
                from app.models.device import ProductType
                pt = ProductType.query.get(dev.device_type_id)
                if pt:
                    d['product_name'] = pt.name
        if user_map and self.handled_by and self.handled_by in user_map:
            u = user_map[self.handled_by]
            d['handled_by_name'] = u.realname or u.account
        if code_map and self.alarm_type in code_map:
            d['level'] = code_map[self.alarm_type].level
        return d


class AlarmRule(db.Model):
    __tablename__ = 'alarm_rules'

    id = db.Column(db.Integer, primary_key=True)
    device_type = db.Column(db.String(50), nullable=False)
    alarm_code = db.Column(db.String(20), nullable=False)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    threshold = db.Column(db.JSON)
    notify_roles = db.Column(db.JSON)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint('device_type', 'alarm_code', name='uq_alarm_rules_type_code'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'device_type': self.device_type,
            'alarm_code': self.alarm_code,
            'enabled': self.enabled,
            'threshold': self.threshold,
            'notify_roles': self.notify_roles,
        }
