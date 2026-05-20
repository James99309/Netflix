"""Sprint 1: 健康度评分体系 ORM models.

包含:
- HealthRuleSet: 健康度规则集 (global / product_type 覆盖)
- HealthScoreHistory: 健康度历史 (TimescaleDB hypertable, PK 含 ts)
- DeviceTelemetryTs: 设备时序遥测 (TimescaleDB hypertable, 一期 Mock)
"""
from datetime import datetime
from app import db


class HealthRuleSet(db.Model):
    __tablename__ = 'health_rule_sets'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(128), nullable=False)
    scope_type = db.Column(db.String(16), nullable=False)
    scope_id = db.Column(db.Integer, nullable=True)
    weights = db.Column(db.JSON, nullable=False)
    param_thresholds = db.Column(db.JSON, nullable=True)
    alarm_severity_weights = db.Column(db.JSON, nullable=True)
    # Sprint 1 修正: 规则级设备白名单 (空数组 = 不过滤 = 所有设备参与)
    included_device_ids = db.Column(db.JSON, nullable=True, default=list)
    # 2+3 D (2026-05-11): 规则级告警代码白名单 (空数组 = 全部告警都算)
    included_alarm_codes = db.Column(db.JSON, nullable=True, default=list)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    version = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'scope_type': self.scope_type,
            'scope_id': self.scope_id,
            'weights': self.weights or {},
            'param_thresholds': self.param_thresholds or {},
            'alarm_severity_weights': self.alarm_severity_weights or {},
            'included_device_ids': self.included_device_ids or [],
            'included_alarm_codes': self.included_alarm_codes or [],
            'is_active': bool(self.is_active),
            'version': self.version,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class HealthScoreHistory(db.Model):
    __tablename__ = 'health_score_history'

    ts = db.Column(db.DateTime, nullable=False, primary_key=True)
    scope_type = db.Column(db.String(16), nullable=False, primary_key=True)
    scope_id = db.Column(db.Integer, nullable=False, primary_key=True)
    score = db.Column(db.Numeric(5, 2), nullable=False)
    rule_set_version = db.Column(db.Integer, nullable=False)
    breakdown = db.Column(db.JSON, nullable=True)
    # G-031 (2026-05-20): 标记是否按降噪算分
    denoise_enabled = db.Column(db.Boolean, nullable=False, default=False)

    def to_dict(self):
        return {
            'ts': self.ts.isoformat() if self.ts else None,
            'scope_type': self.scope_type,
            'scope_id': self.scope_id,
            'score': float(self.score) if self.score is not None else None,
            'rule_set_version': self.rule_set_version,
            'breakdown': self.breakdown or {},
            'denoise_enabled': bool(self.denoise_enabled),
        }


class DeviceTelemetryTs(db.Model):
    __tablename__ = 'device_telemetry_ts'

    ts = db.Column(db.DateTime, nullable=False, primary_key=True)
    device_id = db.Column(db.Integer, nullable=False, primary_key=True)
    metric = db.Column(db.String(64), nullable=False, primary_key=True)
    value = db.Column(db.Numeric, nullable=True)

    def to_dict(self):
        return {
            'ts': self.ts.isoformat() if self.ts else None,
            'device_id': self.device_id,
            'metric': self.metric,
            'value': float(self.value) if self.value is not None else None,
        }
