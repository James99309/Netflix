"""G-031 (2026-05-20): 告警降噪规则 ORM models.

包含:
- AlarmNoiseRule: 降噪规则 (flapping / storm / maintenance / silence / correlation / rate_limit)
- AlarmMaintenanceWindow: 维护窗口子表 (一对一关联到 maintenance 规则)

设计文档: ~/.claude/plans/g031-alarm-noise-reduction.md
"""
from datetime import datetime, timezone

from app.extensions import db


# 6 类降噪规则类型枚举 (跟 alarms.suppressed_reason 同集合)
RULE_TYPES = ('flapping', 'storm', 'maintenance', 'silence', 'correlation', 'rate_limit')

# scope 4 选 1
SCOPE_TYPES = ('global', 'project', 'system', 'device')


class AlarmNoiseRule(db.Model):
    __tablename__ = 'alarm_noise_rules'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, default='')

    rule_type = db.Column(db.String(16), nullable=False)
    # 'flapping' | 'storm' | 'maintenance' | 'silence' | 'correlation' | 'rate_limit'

    scope_type = db.Column(db.String(16), nullable=False, default='global')
    # 'global' | 'project' | 'system' | 'device'
    scope_id = db.Column(db.Integer, nullable=True)
    # NULL when global; 否则指 project_id / system_id / device_id

    # 过滤: alarm_codes 留空 = 全部 (correlation 规则强制非空, 见 routes/alarm_noise.py 校验)
    alarm_codes = db.Column(db.JSON, nullable=True, default=list)
    driver_version_id = db.Column(
        db.Integer,
        db.ForeignKey('driver_versions.id', ondelete='SET NULL'),
        nullable=True,
    )

    # 规则参数 (按 rule_type 解释):
    #   flapping:  {window_sec, flip_threshold}
    #   storm:     {window_sec, count_threshold}
    #   maintenance: {} (实际起止在 alarm_maintenance_windows 子表)
    #   silence:   {daily_start, daily_end} 或 {absolute_until}
    #   correlation: {} (无参数, alarm_codes 必填)
    #   rate_limit: {count_threshold}
    params = db.Column(db.JSON, nullable=False, default=dict)

    # 健康度联动 (D4 + R5): 默认 True = 命中后告警 affects_health=False = 不算分
    exclude_from_health = db.Column(db.Boolean, nullable=False, default=True)

    enabled = db.Column(db.Boolean, nullable=False, default=True)
    # 多规则命中时按 priority 升序取首条 (数字小=高优, 默认 100)
    priority = db.Column(db.Integer, nullable=False, default=100)

    created_by = db.Column(db.Integer,
                           db.ForeignKey('users.id', ondelete='SET NULL'),
                           nullable=True)
    created_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description or '',
            'rule_type': self.rule_type,
            'scope_type': self.scope_type,
            'scope_id': self.scope_id,
            'alarm_codes': self.alarm_codes or [],
            'driver_version_id': self.driver_version_id,
            'params': self.params or {},
            'exclude_from_health': bool(self.exclude_from_health),
            'enabled': bool(self.enabled),
            'priority': self.priority,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class AlarmMaintenanceWindow(db.Model):
    """维护窗口: 一条 maintenance 规则对应一条窗口 (V1 不做周期性, V2 加)."""
    __tablename__ = 'alarm_maintenance_windows'

    id = db.Column(db.Integer, primary_key=True)
    rule_id = db.Column(db.Integer,
                        db.ForeignKey('alarm_noise_rules.id', ondelete='CASCADE'),
                        nullable=False,
                        index=True)
    start_at = db.Column(db.DateTime, nullable=False)
    end_at = db.Column(db.DateTime, nullable=False)
    note = db.Column(db.Text)
    created_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'rule_id': self.rule_id,
            'start_at': self.start_at.isoformat() if self.start_at else None,
            'end_at': self.end_at.isoformat() if self.end_at else None,
            'note': self.note or '',
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
