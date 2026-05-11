"""多租户/组织地基表：work_units / projects / systems / departments.

对齐自老 NetFlex 数据库，保留所有业务字段；按新系统约定统一补 `deleted_at` 软删。
"""
from datetime import datetime, timezone

from app.extensions import db


# 注: 以下 3 张 M2M 表 (project_engineering_users / project_maintenance_users /
# project_contact_users) 已于 2026-04-23 项目信息重构时废弃, 运行时 DROP。
# 项目的"建设/工程/运营"三方直接用 WorkUnit + Project.construction_unit_id /
# engineering_unit_id / operating_unit_id 承载, 不再关联 User。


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

    description = db.Column(db.Text, default='')  # 项目概况描述

    # 三方单位 (直接内嵌文本, 不再用字典. 每个单位 4 字段: 单位名 / 联系人 / 电话 / 邮箱)
    construction_unit_name = db.Column(db.String(255), default='')   # 建设单位
    construction_unit_leader = db.Column(db.String(100), default='')
    construction_unit_phone = db.Column(db.String(64), default='')
    construction_unit_email = db.Column(db.String(128), default='')

    engineering_unit_name = db.Column(db.String(255), default='')    # 工程单位
    engineering_unit_leader = db.Column(db.String(100), default='')
    engineering_unit_phone = db.Column(db.String(64), default='')
    engineering_unit_email = db.Column(db.String(128), default='')

    operating_unit_name = db.Column(db.String(255), default='')      # 运营单位
    operating_unit_leader = db.Column(db.String(100), default='')
    operating_unit_phone = db.Column(db.String(64), default='')
    operating_unit_email = db.Column(db.String(128), default='')

    sort_order = db.Column(db.Integer, default=50)
    tag = db.Column(db.String(255), default='')
    status = db.Column(db.Integer, default=1)

    beacon_threshold_min = db.Column(db.Integer, nullable=True)
    beacon_threshold_max = db.Column(db.Integer, nullable=True)
    effective_time = db.Column(db.Integer, default=0)  # 定位有效时间（分钟）

    # Sprint -1: project timezone for overview module (DB stores UTC, UI shows project tz)
    timezone = db.Column(db.String(64), default='Asia/Shanghai')

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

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
            'description': self.description or '',
            'channel_machine_num': self.channel_machine_num,
            'terminal_num': self.terminal_num,
            'intercom_num': self.intercom_num,
            'construction_unit_name': self.construction_unit_name or '',
            'construction_unit_leader': self.construction_unit_leader or '',
            'construction_unit_phone': self.construction_unit_phone or '',
            'construction_unit_email': self.construction_unit_email or '',
            'engineering_unit_name': self.engineering_unit_name or '',
            'engineering_unit_leader': self.engineering_unit_leader or '',
            'engineering_unit_phone': self.engineering_unit_phone or '',
            'engineering_unit_email': self.engineering_unit_email or '',
            'operating_unit_name': self.operating_unit_name or '',
            'operating_unit_leader': self.operating_unit_leader or '',
            'operating_unit_phone': self.operating_unit_phone or '',
            'operating_unit_email': self.operating_unit_email or '',
            'sort_order': self.sort_order,
            'tag': self.tag,
            'status': self.status,
            'beacon_threshold_min': self.beacon_threshold_min,
            'beacon_threshold_max': self.beacon_threshold_max,
            'effective_time': self.effective_time,
            'timezone': self.timezone or 'Asia/Shanghai',
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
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
    """部门（项目内部组织单位，支持树形嵌套）。"""
    __tablename__ = 'departments'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), nullable=False)
    parent_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='SET NULL'), nullable=True)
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
            'parent_id': self.parent_id,
            'name': self.name,
            'status': self.status,
            'sort_order': self.sort_order,
            'tag': self.tag,
        }
