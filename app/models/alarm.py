from datetime import datetime, timezone

from app.extensions import db


class AlarmCode(db.Model):
    __tablename__ = 'alarm_codes'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    level = db.Column(db.String(10), nullable=False, default='medium')  # critical/high/medium/low
    icon = db.Column(db.String(100))
    # 2+3 B0 (2026-05-11): 业务类别, 由驱动作者在告警字典里标
    category = db.Column(db.String(16), nullable=False, default='fault')

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'level': self.level,
            'icon': self.icon,
            'category': self.category or 'fault',
        }


class Alarm(db.Model):
    __tablename__ = 'alarms'

    id = db.Column(db.Integer, primary_key=True)

    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))
    alarm_type = db.Column(db.String(20), nullable=False)
    alarm_times = db.Column(db.Integer, nullable=False, default=1)
    # v0.6 (2026-05-22): 5 态状态机 — 默认 'triggered'. String(16) 容 'acknowledged'.
    # 老库迁移: pending→triggered (B.7), handled→resolved 或 closed (B.9).
    status = db.Column(db.String(16), nullable=False, default='triggered')
    # status: triggered → acknowledged → processing → resolved → closed (+ ignored 旁路)

    alarm_name = db.Column(db.String(100))
    system_id = db.Column(db.Integer, nullable=True, default=0)
    # 2+3 B0 (2026-05-11): 业务类别, 告警落库时由来源/规则决定, 默认 fault
    category = db.Column(db.String(16), nullable=False, default='fault')
    # G-027 (2026-05-19): 追溯告警出处的驱动版本 (NULL = 历史数据或反查不到)
    driver_version_id = db.Column(
        db.Integer,
        db.ForeignKey('driver_versions.id', ondelete='SET NULL'),
        nullable=True,
    )
    # 标准化映射 (2026-05-22): 入库时由 _resolve_alarm_metadata 落地, 跨驱动统计切片用.
    # NULL = 未映射, Analytics 归"未分类".
    standard_code = db.Column(db.String(20), nullable=True, index=True)

    location_desc = db.Column(db.String(200))
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'))
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'))
    position_lng = db.Column(db.Float)
    position_lat = db.Column(db.Float)

    handled_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    handled_at = db.Column(db.DateTime)
    handle_note = db.Column(db.Text)

    # G-031 (2026-05-20): 告警降噪字段 6 列
    suppressed_by = db.Column(
        db.Integer,
        db.ForeignKey('alarm_noise_rules.id', ondelete='SET NULL'),
        nullable=True,
    )
    suppressed_reason = db.Column(db.String(16), nullable=True)
    suppressed_at = db.Column(db.DateTime, nullable=True)
    correlation_root = db.Column(
        db.Integer,
        db.ForeignKey('alarms.id', ondelete='SET NULL'),
        nullable=True,
    )
    suppressed_count = db.Column(db.Integer, nullable=False, default=0)
    affects_health = db.Column(db.Boolean, nullable=False, default=True)

    # v0.6 告警中心 (S1.A 2026-05-22 ALTER 已落库): 5 态状态机扩展
    # 状态机: triggered → acknowledged → processing → resolved → closed (+ ignored 旁路)
    # acknowledged/processing 的操作人/时间/备注复用上面 handled_by/handled_at/handle_note
    # DDP-S1 (2026-05-26): level = severity_at_create (创建时快照, 固化语义).
    # 不新增字段, 复用已有 severity_at_create 作为告警等级权威源.
    severity_at_create = db.Column(db.String(16), nullable=True)
    recovered_at = db.Column(db.DateTime, nullable=True)
    recovery_source = db.Column(db.String(16), nullable=True)
    closed_at = db.Column(db.DateTime, nullable=True)
    closed_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    escalated = db.Column(db.Boolean, nullable=False, default=False)
    escalated_at = db.Column(db.DateTime, nullable=True)
    # work_orders 不在 v0.6 对接 (S2 transfer 空挂), 字段保留
    locked_by_workorder = db.Column(db.Boolean, nullable=False, default=False)
    workorder_id = db.Column(db.Integer, nullable=True)
    ignore_reason = db.Column(db.Text, nullable=True)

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
            'category': self.category or 'fault',
            # DDP-S1: level 复用 severity_at_create (创建时快照, 固化语义)
            'level': self.severity_at_create or 'medium',
            'standard_code': self.standard_code,
            'driver_version_id': self.driver_version_id,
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
            'suppressed_by': self.suppressed_by,
            'suppressed_reason': self.suppressed_reason,
            'suppressed_at': self.suppressed_at.isoformat() if self.suppressed_at else None,
            'correlation_root': self.correlation_root,
            'suppressed_count': self.suppressed_count or 0,
            'affects_health': bool(self.affects_health),
            'severity_at_create': self.severity_at_create,
            'recovered_at': self.recovered_at.isoformat() if self.recovered_at else None,
            'recovery_source': self.recovery_source,
            'closed_at': self.closed_at.isoformat() if self.closed_at else None,
            'closed_by': self.closed_by,
            'escalated': bool(self.escalated),
            'escalated_at': self.escalated_at.isoformat() if self.escalated_at else None,
            'locked_by_workorder': bool(self.locked_by_workorder),
            'workorder_id': self.workorder_id,
            'ignore_reason': self.ignore_reason,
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
        # DDP-S1: level 已在主 dict 直读 self.level, code_map 参数保留兼容但不再用
        return d


class AlarmEvent(db.Model):
    # G-031 (2026-05-20): TimescaleDB hypertable for alarm event time-series.
    # Used by flapping detection: count occurred<->cleared flips per (device, code) in window.
    # Write hooks (3 places): routes/alarms.py batch_report_alarms + handle_alarm.
    __tablename__ = 'alarm_events'

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    occurred_at = db.Column(db.DateTime(timezone=True), nullable=False, primary_key=True)
    alarm_id = db.Column(
        db.Integer,
        db.ForeignKey('alarms.id', ondelete='CASCADE'),
        nullable=False,
    )
    device_id = db.Column(db.Integer, nullable=False)
    alarm_code = db.Column(db.String(20), nullable=False)
    event_type = db.Column(db.String(16), nullable=False)
    # 'occurred' | 'cleared' | 'handled' | 'reopened'

    def to_dict(self):
        return {
            'id': self.id,
            'alarm_id': self.alarm_id,
            'device_id': self.device_id,
            'alarm_code': self.alarm_code,
            'event_type': self.event_type,
            'occurred_at': self.occurred_at.isoformat() if self.occurred_at else None,
        }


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


# ── 告警规则模板 (按型号分层 + 克隆/引用) ─────────────
# 模板 = 一个整体配置单元, 下面 N 条 items 表达 "某型号的某告警参量"
# 系统 ↔ 模板 = 一对一 (System.alarm_template_id). 模板可以:
#   - 公共 (owner_system_id = NULL): 多系统可共享引用
#   - 独占 (owner_system_id = 某系统 id): 克隆出来只给该系统用
# 等级分层: device_type (信道机/数字光纤直放站) → product_type_id (型号) → alarm_code (告警参量)

DEVICE_TYPE_CHANNEL_MACHINE = '信道机'
DEVICE_TYPE_DIGITAL_OPTICAL_REPEATER = '数字光纤直放站'
ALLOWED_DEVICE_TYPES = (
    DEVICE_TYPE_CHANNEL_MACHINE,
    DEVICE_TYPE_DIGITAL_OPTICAL_REPEATER,
)
# device_type → product_types.product_type 映射 (UI 层型号过滤用)
DEVICE_TYPE_TO_PRODUCT_CATEGORIES = {
    DEVICE_TYPE_CHANNEL_MACHINE: ['信道机'],
    DEVICE_TYPE_DIGITAL_OPTICAL_REPEATER: ['近端机', '远端机'],
}


class AlarmRuleTemplate(db.Model):
    __tablename__ = 'alarm_rule_templates'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(100), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    is_system = db.Column(db.Boolean, nullable=False, default=False)
    # 克隆独占: 有值则该模板只给此系统用, 不能被别的系统绑
    owner_system_id = db.Column(db.Integer,
                                db.ForeignKey('systems.id', ondelete='SET NULL'),
                                nullable=True)
    # 克隆来源: 仅记录出处, 不做级联
    source_template_id = db.Column(db.Integer,
                                   db.ForeignKey('alarm_rule_templates.id', ondelete='SET NULL'),
                                   nullable=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint('code', name='uq_art_code'),
    )

    def to_dict(self, with_items: bool = False):
        d = {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'description': self.description or '',
            'is_system': bool(self.is_system),
            'owner_system_id': self.owner_system_id,
            'source_template_id': self.source_template_id,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
        if with_items:
            items = AlarmRuleTemplateItem.query.filter_by(template_id=self.id) \
                .order_by(AlarmRuleTemplateItem.device_type,
                          AlarmRuleTemplateItem.product_type_id,
                          AlarmRuleTemplateItem.alarm_code).all()
            d['items'] = [it.to_dict() for it in items]
        return d


class AlarmRuleTemplateItem(db.Model):
    __tablename__ = 'alarm_rule_template_items'

    id = db.Column(db.Integer, primary_key=True)
    template_id = db.Column(db.Integer,
                            db.ForeignKey('alarm_rule_templates.id', ondelete='CASCADE'),
                            nullable=False)
    # G-028 (2026-05-19): 颗粒度调整 — 主语义锚点改为 driver_version_id (驱动版本是配置的真实语义).
    # device_type / product_type_id 保留为 audit/legacy, 不再是唯一性约束的一部分.
    device_type = db.Column(db.String(50), nullable=True)
    product_type_id = db.Column(db.Integer,
                                db.ForeignKey('product_types.id', ondelete='SET NULL'),
                                nullable=True)
    # G-028: 驱动版本 — 跟告警码字典 driver_alarm_codes.driver_version_id 对齐
    driver_version_id = db.Column(db.Integer,
                                  db.ForeignKey('driver_versions.id', ondelete='CASCADE'),
                                  nullable=True, index=True)
    alarm_code = db.Column(db.String(20), nullable=False)    # 对齐 alarm_codes.code (event)
                                                              # 或 driver_params.param_code (parameter)
    # 2+3 重构 A (2026-05-11): event=设备主动上报 (现有), parameter=参数实时值超阈值触发 (新)
    trigger_type = db.Column(db.String(16), nullable=False, default='event')
    level = db.Column(db.String(10), nullable=False, default='medium')  # critical/high/medium/low
    # 2+3 B0 (2026-05-11): 业务类别 (用户配, 决定算分时归到哪一桶)
    category = db.Column(db.String(16), nullable=False, default='fault')
    # 2+3 B2 (2026-05-11): parameter 类型 item 绑定的 event 告警 code (用于去重)
    bound_event_code = db.Column(db.String(20), nullable=True)
    threshold = db.Column(db.JSON, nullable=True)
    notify_roles = db.Column(db.JSON, nullable=True)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        # G-028: 唯一约束改用 driver_version_id (替代 product_type_id)
        db.UniqueConstraint('template_id', 'driver_version_id', 'trigger_type', 'alarm_code',
                            name='uq_arti_tpl_ver_tt_ac'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'template_id': self.template_id,
            'device_type': self.device_type,
            'product_type_id': self.product_type_id,
            'driver_version_id': self.driver_version_id,
            'alarm_code': self.alarm_code,
            'trigger_type': self.trigger_type or 'event',
            'level': self.level,
            'category': self.category or 'fault',
            'bound_event_code': self.bound_event_code,
            'threshold': self.threshold,
            'notify_roles': self.notify_roles,
            'enabled': bool(self.enabled),
        }
