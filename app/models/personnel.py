from datetime import datetime, timezone

from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db


class Personnel(db.Model):
    __tablename__ = 'personnel'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    # 新: 部门 FK + 职务 (2026-04-23 重构; 同时 drop 原 department 字符串字段)
    # 2026-05-25 重构: 强制必填 + RESTRICT (组织构建唯一数据源, 删部门前必须先迁人员)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='RESTRICT'), nullable=False)
    title = db.Column(db.String(100), default='')
    location_desc = db.Column(db.String(200))
    position_lng = db.Column(db.Float)
    position_lat = db.Column(db.Float)
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'))
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'))
    indoor_pos_x = db.Column(db.Float)   # 室内 X 坐标 [契约 v1] 单位=米, 原点=楼层图纸左上, X 向右增, Y 向下增
    indoor_pos_y = db.Column(db.Float)   # 室内 Y 坐标 [契约 v1] 单位=米
    phone = db.Column(db.String(20))                              # 手机号
    gender = db.Column(db.String(10))                             # 性别: 男/女
    age = db.Column(db.Integer)                                   # 年龄
    employee_id = db.Column(db.String(50))                        # 工号
    terminal_username = db.Column(db.String(64))            # 终端业务登录账号 (与平台 User 账号分开)
    terminal_password_hash = db.Column(db.String(256))      # 终端业务登录密码 hash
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

    def set_terminal_password(self, password):
        self.terminal_password_hash = generate_password_hash(password)

    def check_terminal_password(self, password):
        if not self.terminal_password_hash:
            return False
        return check_password_hash(self.terminal_password_hash, password)

    def to_dict(self):
        from app.models.device import Device, DeviceBinding
        from app.models.org import Department
        # 活动绑定以 device_bindings 为唯一真相源 (一人可多绑, 跨系统)
        active_bindings = DeviceBinding.query.filter_by(
            personnel_id=self.id, unbound_at=None,
        ).all()
        active_devs = []
        if active_bindings:
            dev_ids = [b.device_id for b in active_bindings]
            devs = {d.id: d for d in Device.query.filter(Device.id.in_(dev_ids)).all()}
            for b in active_bindings:
                dv = devs.get(b.device_id)
                if not dv: continue
                active_devs.append({
                    'binding_id': b.id,
                    'device_id': dv.id,
                    'device_name': dv.name,
                    'device_code': dv.device_code,
                    'talkie_id': dv.talkie_id,
                    'device_type': dv.device_type,
                    'system_id': dv.system_id,
                    'bound_at': b.bound_at.isoformat() if b.bound_at else None,
                })

        # 部门名派生
        dep_name = None
        if self.department_id:
            dep = Department.query.get(self.department_id)
            if dep and dep.deleted_at is None:
                dep_name = dep.name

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
            'department_id': self.department_id,
            'department_name': dep_name,
            'title': self.title or '',
            'location_desc': self.location_desc,
            'pos': [self.position_lng, self.position_lat] if self.position_lng else None,
            'online': self.is_online,
            'terminal_username': self.terminal_username,
            'terminal_login_enabled': bool(self.terminal_username and self.terminal_password_hash),
            # active_bindings 是完整列表; bound_device_id / is_bind 保留但派生自第一条活动绑定 (兼容老前端)
            'active_bindings': active_devs,
            'bound_device_id': active_devs[0]['device_id'] if active_devs else None,
            'is_bind': bool(active_devs),
        }
        if active_devs:
            first = active_devs[0]
            d['bound_device_name'] = first['device_name']
            d['bound_device_type'] = first['device_type']
        if self.area_id:
            d['area_id'] = self.area_id
        if self.floor_id:
            d['floor_id'] = self.floor_id
        if self.indoor_pos_x is not None:
            d['indoorPos'] = [self.indoor_pos_x, self.indoor_pos_y]
        return d
