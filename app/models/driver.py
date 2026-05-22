"""驱动三级模型: DriverType(类型) → Driver(产品身份) → DriverVersion(版本).

指派模型: DriverTarget 多行一槽,一行 is_active.
边缘契约兼容: 对外接口 driver_name ← type.slug, desired_driver_id ← version.id.
"""

from datetime import datetime, timezone

from app.extensions import db


class DriverType(db.Model):
    """驱动类型词汇表 — 管理员手工维护的分类。"""
    __tablename__ = 'driver_types'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)
    slug = db.Column(db.String(64), nullable=False)
    description = db.Column(db.Text, nullable=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'slug': self.slug,
            'description': self.description,
            'sort_order': self.sort_order,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class Driver(db.Model):
    """产品身份 (versionless) — 挂在 DriverType 下。"""
    __tablename__ = 'drivers'

    id = db.Column(db.Integer, primary_key=True)
    type_id = db.Column(db.Integer, db.ForeignKey('driver_types.id'), nullable=False, index=True)
    name = db.Column(db.String(128), nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    driver_type = db.relationship('DriverType', foreign_keys=[type_id])

    def to_dict(self):
        return {
            'id': self.id,
            'type_id': self.type_id,
            'name': self.name,
            'description': self.description,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class DriverVersion(db.Model):
    """版本艺术物 — 每个 ZIP 一行。"""
    __tablename__ = 'driver_versions'

    id = db.Column(db.Integer, primary_key=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id', ondelete='CASCADE'),
                          nullable=False, index=True)
    version = db.Column(db.String(32), nullable=False)

    file_path = db.Column(db.String(500), nullable=True)
    file_size = db.Column(db.BigInteger, nullable=True)
    sha256 = db.Column(db.String(64), nullable=True, index=True)

    spring_port = db.Column(db.Integer, nullable=True)
    application_name = db.Column(db.String(128), nullable=True)
    device_models = db.Column(db.JSON, nullable=True)

    description = db.Column(db.Text, nullable=True)

    uploaded_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    uploaded_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    driver = db.relationship('Driver', foreign_keys=[driver_id])

    def to_dict(self, include_counts=False):
        d = {
            'id': self.id,
            'driver_id': self.driver_id,
            'version': self.version,
            'file_path': self.file_path,
            'file_size': self.file_size,
            'sha256': self.sha256,
            'spring_port': self.spring_port,
            'application_name': self.application_name,
            'device_models': self.device_models or [],
            'description': self.description,
            'uploaded_by': self.uploaded_by,
            'uploaded_at': self.uploaded_at.isoformat() if self.uploaded_at else None,
        }
        if include_counts:
            d['alarm_count'] = DriverAlarmCode.query.filter_by(driver_version_id=self.id).count()
            d['param_count'] = DriverParam.query.filter_by(driver_version_id=self.id).count()
        return d


class DriverAlarmCode(db.Model):
    """告警码字典 — 按版本独立(不同版本可能定义不同告警)。"""
    __tablename__ = 'driver_alarm_codes'

    id = db.Column(db.Integer, primary_key=True)
    driver_version_id = db.Column(db.Integer,
                                  db.ForeignKey('driver_versions.id', ondelete='CASCADE'),
                                  nullable=False, index=True)
    code = db.Column(db.String(64), nullable=False)
    name = db.Column(db.String(128), nullable=False)
    level = db.Column(db.String(16), nullable=True)
    description = db.Column(db.Text, nullable=True)
    # G-027 (2026-05-19): 业务类别 (fault/performance/connectivity/environment).
    # admin 在字典管理 UI 按驱动版本独立标; alarms 入库时 fallback 优先级 = template > 此 > 全局字典.
    category = db.Column(db.String(16), nullable=True)
    # 标准化映射 (2026-05-22): 指向 alarm_codes.code (软引用), 跨驱动统一切片用.
    # NULL = 未映射, Analytics 归"未分类".
    standard_code = db.Column(db.String(20), nullable=True, index=True)

    __table_args__ = (
        db.UniqueConstraint('driver_version_id', 'code', name='uq_driver_alarm_code_version'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'driver_version_id': self.driver_version_id,
            'code': self.code,
            'name': self.name,
            'level': self.level,
            'description': self.description,
            'category': self.category,
            'standard_code': self.standard_code,
        }


class DriverParam(db.Model):
    """参数定义 — 按版本独立。"""
    __tablename__ = 'driver_params'

    id = db.Column(db.Integer, primary_key=True)
    driver_version_id = db.Column(db.Integer,
                                  db.ForeignKey('driver_versions.id', ondelete='CASCADE'),
                                  nullable=False, index=True)
    param_code = db.Column(db.String(64), nullable=False)
    param_name = db.Column(db.String(128), nullable=True)
    val_type = db.Column(db.String(32), nullable=True)
    val_scope = db.Column(db.String(255), nullable=True)
    def_value = db.Column(db.String(255), nullable=True)
    unit = db.Column(db.String(32), nullable=True)
    power_rw = db.Column(db.String(8), nullable=True)
    param_type = db.Column(db.String(32), nullable=True)

    # Sprint 1: 健康度元数据 (2026-05-11)
    is_health_metric = db.Column(db.Boolean, nullable=False, default=False)
    is_common_metric = db.Column(db.Boolean, nullable=False, default=False)
    health_default_thresholds = db.Column(db.JSON, nullable=True)

    # G-019.5: 数据形态分类 (config/telemetry/status) — XML 标记, 老驱动为 NULL 兜底
    # 用途: 详情抽屉分块 / 未来时序库写入策略 / 健康度算法选择
    data_class = db.Column(db.String(16), nullable=True)

    __table_args__ = (
        db.UniqueConstraint('driver_version_id', 'param_code', name='uq_driver_param_version'),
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
            'is_health_metric': bool(self.is_health_metric),
            'is_common_metric': bool(self.is_common_metric),
            'health_default_thresholds': self.health_default_thresholds or None,
            'data_class': self.data_class,
        }


class DriverTarget(db.Model):
    """边缘指派 — 多行一槽(edge_sa_id, type_id),一行 is_active。

    槽位语义: 每个(网关, 类型)对保留多条指派历史,当前仅一条 is_active=True。
    切换激活 = 把老 active 转 False, 新行设 True。
    """
    __tablename__ = 'driver_targets'

    id = db.Column(db.Integer, primary_key=True)
    edge_sa_id = db.Column(db.Integer, db.ForeignKey('service_accounts.id', ondelete='CASCADE'),
                           nullable=False, index=True)
    type_id = db.Column(db.Integer, db.ForeignKey('driver_types.id'), nullable=False, index=True)
    driver_id = db.Column(db.Integer, db.ForeignKey('drivers.id'), nullable=False)
    version_id = db.Column(db.Integer, db.ForeignKey('driver_versions.id'), nullable=False)

    is_active = db.Column(db.Boolean, nullable=False, default=False)
    applied_version_id = db.Column(db.Integer,
                                   db.ForeignKey('driver_versions.id', ondelete='SET NULL'),
                                   nullable=True)
    status = db.Column(db.String(16), nullable=False, default='pending')
    last_error = db.Column(db.Text, nullable=True)
    applied_spring_port = db.Column(db.Integer, nullable=True)
    port_conflict_with = db.Column(db.String(255), nullable=True)

    assigned_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    assigned_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    activated_at = db.Column(db.DateTime, nullable=True)
    deactivated_at = db.Column(db.DateTime, nullable=True)
    deleted_at = db.Column(db.DateTime, nullable=True)

    driver_type = db.relationship('DriverType', foreign_keys=[type_id])
    driver = db.relationship('Driver', foreign_keys=[driver_id])
    version = db.relationship('DriverVersion', foreign_keys=[version_id])
    applied_version = db.relationship('DriverVersion', foreign_keys=[applied_version_id])

    def to_dict(self):
        return {
            'id': self.id,
            'edge_sa_id': self.edge_sa_id,
            'type_id': self.type_id,
            'driver_id': self.driver_id,
            'version_id': self.version_id,
            'is_active': self.is_active,
            'applied_version_id': self.applied_version_id,
            'status': self.status,
            'last_error': self.last_error,
            'applied_spring_port': self.applied_spring_port,
            'port_conflict_with': self.port_conflict_with,
            'assigned_by': self.assigned_by,
            'assigned_at': self.assigned_at.isoformat() if self.assigned_at else None,
            'activated_at': self.activated_at.isoformat() if self.activated_at else None,
            'deactivated_at': self.deactivated_at.isoformat() if self.deactivated_at else None,
        }
