"""多租户/组织地基表：work_units / projects / systems / departments.

对齐自老 NetFlex 数据库，保留所有业务字段；按新系统约定统一补 `deleted_at` 软删。
"""
from datetime import datetime, timezone

from app.extensions import db


project_engineering_users = db.Table(
    'project_engineering_users',
    db.Column('project_id', db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
)

project_maintenance_users = db.Table(
    'project_maintenance_users',
    db.Column('project_id', db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
)

project_contact_users = db.Table(
    'project_contact_users',
    db.Column('project_id', db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
)


class WorkUnit(db.Model):
    """单位（服务/消防/运营）—— 多租户最上层。"""
    __tablename__ = 'work_units'

    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey('work_units.id', ondelete='SET NULL'))  # 老: pid
    type = db.Column(db.Integer, nullable=False, default=0)  # 1服务 2消防 3运营
    level = db.Column(db.Integer, default=0)
    name = db.Column(db.String(255), nullable=False, default='')
    province = db.Column(db.String(20), default='')
    city = db.Column(db.String(20), default='')
    county = db.Column(db.String(20), default='')
    address = db.Column(db.String(255), default='')
    leader = db.Column(db.String(100), default='')
    contact = db.Column(db.String(20), default='')
    sort_order = db.Column(db.Integer, default=50)  # 老: order
    tag = db.Column(db.String(255), default='')
    status = db.Column(db.Integer, default=1)  # 0未启用 1启用

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'parent_id': self.parent_id,
            'type': self.type,
            'level': self.level,
            'name': self.name,
            'province': self.province,
            'city': self.city,
            'county': self.county,
            'address': self.address,
            'leader': self.leader,
            'contact': self.contact,
            'sort_order': self.sort_order,
            'tag': self.tag,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class Project(db.Model):
    """项目（一个单位下可挂多个项目）。"""
    __tablename__ = 'projects'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False, default='')
    type = db.Column(db.Integer, default=0)  # 1-15 项目类型
    code = db.Column(db.String(255), default='')  # 老: project_id (string code)

    province = db.Column(db.String(20), default='')
    city = db.Column(db.String(20), default='')
    county = db.Column(db.String(20), default='')
    address = db.Column(db.String(255), default='')
    location = db.Column(db.JSON, nullable=True)  # 老: text 坐标范围 → JSON (polygon/bounds)

    channel_machine_num = db.Column(db.Integer, default=0)  # 信道机数量
    terminal_num = db.Column(db.Integer, default=0)         # 远近端机数量
    intercom_num = db.Column(db.Integer, default=0)         # 对讲机数量

    engineering_unit_id = db.Column(db.Integer, db.ForeignKey('work_units.id', ondelete='SET NULL'))
    operating_unit_id = db.Column(db.Integer, db.ForeignKey('work_units.id', ondelete='SET NULL'))

    sort_order = db.Column(db.Integer, default=50)
    tag = db.Column(db.String(255), default='')
    status = db.Column(db.Integer, default=1)

    beacon_threshold_min = db.Column(db.Integer, nullable=True)
    beacon_threshold_max = db.Column(db.Integer, nullable=True)
    effective_time = db.Column(db.Integer, default=0)  # 定位有效时间（分钟）

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    engineering_users = db.relationship('User', secondary=project_engineering_users, lazy='selectin')
    maintenance_users = db.relationship('User', secondary=project_maintenance_users, lazy='selectin')
    contact_users = db.relationship('User', secondary=project_contact_users, lazy='selectin')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'code': self.code,
            'province': self.province,
            'city': self.city,
            'county': self.county,
            'address': self.address,
            'location': self.location,
            'channel_machine_num': self.channel_machine_num,
            'terminal_num': self.terminal_num,
            'intercom_num': self.intercom_num,
            'engineering_unit_id': self.engineering_unit_id,
            'operating_unit_id': self.operating_unit_id,
            'sort_order': self.sort_order,
            'tag': self.tag,
            'status': self.status,
            'beacon_threshold_min': self.beacon_threshold_min,
            'beacon_threshold_max': self.beacon_threshold_max,
            'effective_time': self.effective_time,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'engineering_user_ids': [u.id for u in self.engineering_users if u.deleted_at is None],
            'maintenance_user_ids': [u.id for u in self.maintenance_users if u.deleted_at is None],
            'contact_user_ids': [u.id for u in self.contact_users if u.deleted_at is None],
        }


class System(db.Model):
    """系统（一个项目下可挂多个对讲/信号系统）。"""
    __tablename__ = 'systems'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(255), nullable=False, default='')
    code = db.Column(db.String(255), default='')  # unique via partial index
    is_fire_system = db.Column(db.Boolean, default=False)
    spectrum_type = db.Column(db.Integer, default=0)  # 1-88M 2-150M 3-350M 4-400M 5-800M
    spectrum = db.Column(db.String(255), default='')
    sort_order = db.Column(db.Integer, default=50)
    tag = db.Column(db.String(255), default='')
    status = db.Column(db.Integer, default=1)
    is_online = db.Column(db.Boolean, default=False)

    # 告警规则模板 (一对一): NULL = 不应用任何规则; 有值 = 引用的模板 (公共或独占)
    alarm_template_id = db.Column(
        db.Integer,
        db.ForeignKey('alarm_rule_templates.id', ondelete='SET NULL'),
        nullable=True,
    )

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'name': self.name,
            'code': self.code,
            'is_fire_system': self.is_fire_system,
            'spectrum_type': self.spectrum_type,
            'spectrum': self.spectrum,
            'sort_order': self.sort_order,
            'tag': self.tag,
            'status': self.status,
            'is_online': self.is_online,
            'alarm_template_id': self.alarm_template_id,
        }


class Department(db.Model):
    """部门（项目内部组织单位）。"""
    __tablename__ = 'departments'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(255), nullable=False, default='')
    status = db.Column(db.Integer, default=1)
    sort_order = db.Column(db.Integer, default=50)
    tag = db.Column(db.String(255), default='')

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'project_id': self.project_id,
            'name': self.name,
            'status': self.status,
            'sort_order': self.sort_order,
            'tag': self.tag,
        }
