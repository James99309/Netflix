from datetime import datetime, timezone

from app.extensions import db


class Personnel(db.Model):
    __tablename__ = 'personnel'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    department = db.Column(db.String(100))
    location_desc = db.Column(db.String(200))
    position_lng = db.Column(db.Float)
    position_lat = db.Column(db.Float)
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'))
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'))
    indoor_pos_x = db.Column(db.Float)
    indoor_pos_y = db.Column(db.Float)
    phone = db.Column(db.String(20))                              # 手机号
    gender = db.Column(db.String(10))                             # 性别: 男/女
    age = db.Column(db.Integer)                                   # 年龄
    employee_id = db.Column(db.String(50))                        # 工号
    nickname = db.Column(db.String(50))                           # 昵称
    avatar = db.Column(db.String(255))                            # 头像 URL
    email = db.Column(db.String(100))                             # 邮箱
    birthday = db.Column(db.Date)                                 # 生日
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    role = db.Column(db.String(20), default='engineer')           # engineer 工程人员 / security 保安
    status = db.Column(db.String(20), default='active')           # active / disabled
    remark = db.Column(db.Text)                                   # 备注
    last_active_at = db.Column(db.DateTime)                       # 最后活跃时间
    bound_device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))  # 绑定的对讲机
    is_online = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        from app.models.device import Device
        d = {
            'id': self.id,
            'name': self.name,
            'nickname': self.nickname,
            'avatar': self.avatar,
            'phone': self.phone,
            'email': self.email,
            'gender': self.gender,
            'age': self.age,
            'birthday': self.birthday.isoformat() if self.birthday else None,
            'employee_id': self.employee_id,
            'role': self.role,
            'status': self.status,
            'remark': self.remark,
            'last_active_at': self.last_active_at.isoformat() if self.last_active_at else None,
            'department': self.department,
            'location_desc': self.location_desc,
            'pos': [self.position_lng, self.position_lat] if self.position_lng else None,
            'online': self.is_online,
            'bound_device_id': self.bound_device_id,
            'is_bind': self.bound_device_id is not None,
        }
        if self.bound_device_id:
            dev = Device.query.get(self.bound_device_id)
            if dev:
                d['bound_device_name'] = dev.name
                d['bound_device_type'] = dev.device_type
        if self.area_id:
            d['area_id'] = self.area_id
        if self.floor_id:
            d['floor_id'] = self.floor_id
        if self.indoor_pos_x is not None:
            d['indoorPos'] = [self.indoor_pos_x, self.indoor_pos_y]
        return d
