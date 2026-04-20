"""驱动注册 / 派发模型 — 云端权威仓库 + 每边缘目标版本。"""

from datetime import datetime, timezone

from app.extensions import db


class Driver(db.Model):
    """驱动版本仓库 — 同名多版本永久保留,管理员手工指派给边缘。"""
    __tablename__ = 'drivers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False, index=True)
    version = db.Column(db.String(32), nullable=False)
    description = db.Column(db.Text, nullable=True)

    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    sha256 = db.Column(db.String(64), nullable=False, index=True)

    spring_port = db.Column(db.Integer, nullable=True)
    application_name = db.Column(db.String(128), nullable=True)
    device_models = db.Column(db.JSON, nullable=True)

    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    __table_args__ = (
        db.Index('idx_drivers_name_version_active', 'name', 'version'),
    )

    def to_dict(self, include_counts=False):
        d = {
            'id': self.id,
            'name': self.name,
            'version': self.version,
            'description': self.description,
            'file_size': self.file_size,
            'sha256': self.sha256,
            'spring_port': self.spring_port,
            'application_name': self.application_name,
            'device_models': self.device_models or [],
            'uploaded_by': self.uploaded_by,
            'uploaded_at': self.uploaded_at.isoformat() if self.uploaded_at else None,
        }
        if include_counts:
            d['alarm_count'] = DriverAlarmCode.query.filter_by(driver_id=self.id).count()
            d['param_count'] = DriverParam.query.filter_by(driver_id=self.id).count()
        return d


class DriverAlarmCode(db.Model):
    """驱动告警码字典 — xml_parser 解析 device-xml.xml 后入库,边缘按需镜像。"""
    __tablename__ = 'driver_alarm_codes'

    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id', ondelete='CASCADE'),
                          nullable=False, index=True)
    code = db.Column(db.String(64), nullable=False)
    name = db.Column(db.String(128), nullable=False)
    level = db.Column(db.String(16), nullable=True)
    description = db.Column(db.Text, nullable=True)

    __table_args__ = (
        db.UniqueConstraint('driver_id', 'code', name='uq_driver_alarm_code'),
    )

    def to_dict(self):
        return {
            'code': self.code,
            'name': self.name,
            'level': self.level,
            'description': self.description,
        }


class DriverParam(db.Model):
    """驱动参数定义模板 — 来自 device-xml.xml 的 <deviceParam> 节。"""
    __tablename__ = 'driver_params'

    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id', ondelete='CASCADE'),
                          nullable=False, index=True)
    param_code = db.Column(db.String(64), nullable=False)
    param_name = db.Column(db.String(128), nullable=True)
    val_type = db.Column(db.String(32), nullable=True)
    val_scope = db.Column(db.String(255), nullable=True)
    def_value = db.Column(db.String(255), nullable=True)
    unit = db.Column(db.String(32), nullable=True)
    power_rw = db.Column(db.String(8), nullable=True)
    param_type = db.Column(db.String(32), nullable=True)

    __table_args__ = (
        db.UniqueConstraint('driver_id', 'param_code', name='uq_driver_param'),
    )

    def to_dict(self):
        return {
            'param_code': self.param_code,
            'param_name': self.param_name,
            'val_type': self.val_type,
            'val_scope': self.val_scope,
            'def_value': self.def_value,
            'unit': self.unit,
            'power_rw': self.power_rw,
            'param_type': self.param_type,
        }


class DriverTarget(db.Model):
    """每边缘的"该装哪个版本"指令表 — 管理员通过 UI 指派。

    edge_sa_id 复用 service_accounts.id (边缘网关本来就是 service_account)。
    """
    __tablename__ = 'driver_targets'

    id = db.Column(db.Integer, primary_key=True)
    edge_sa_id = db.Column(db.Integer, db.ForeignKey('service_accounts.id', ondelete='CASCADE'),
                           nullable=False, index=True)
    driver_name = db.Column(db.String(64), nullable=False, index=True)
    desired_driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id', ondelete='RESTRICT'),
                                  nullable=False)

    assigned_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    assigned_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    applied_driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id', ondelete='SET NULL'),
                                  nullable=True)
    applied_at = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(16), nullable=False, default='pending')
    last_error = db.Column(db.Text, nullable=True)

    # 边缘实际监听端口(由边缘 probe 发现后上报,不由云端指定)
    applied_spring_port = db.Column(db.Integer, nullable=True)
    # 端口冲突时对方进程 cmdline(截断 200 字符),仅 status=port_conflict 时有值
    port_conflict_with = db.Column(db.String(255), nullable=True)

    __table_args__ = (
        db.UniqueConstraint('edge_sa_id', 'driver_name', name='uq_edge_driver_target'),
    )

    def to_dict(self, desired=None, applied=None):
        return {
            'id': self.id,
            'edge_sa_id': self.edge_sa_id,
            'driver_name': self.driver_name,
            'desired_driver_id': self.desired_driver_id,
            'desired_version': desired.version if desired else None,
            'applied_driver_id': self.applied_driver_id,
            'applied_version': applied.version if applied else None,
            'status': self.status,
            'assigned_by': self.assigned_by,
            'assigned_at': self.assigned_at.isoformat() if self.assigned_at else None,
            'applied_at': self.applied_at.isoformat() if self.applied_at else None,
            'last_error': self.last_error,
            'applied_spring_port': self.applied_spring_port,
            'port_conflict_with': self.port_conflict_with,
        }
