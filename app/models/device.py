from datetime import datetime, timezone

from app.extensions import db


class ProductType(db.Model):
    __tablename__ = 'product_types'

    id = db.Column(db.Integer, primary_key=True)
    product_type = db.Column(db.String(50), nullable=False)       # category: 信道机/近端机/远端机/对讲机/智能座充
    name = db.Column(db.String(100), nullable=False)              # product name: Mark1000 MAX
    model = db.Column(db.String(100))                             # model number: SLR5300
    brand = db.Column(db.String(100))                             # brand: 和源通信
    mn = db.Column(db.String(100))                                # product MN
    spec = db.Column(db.Text)                                     # specification
    description = db.Column(db.Text)                              # description
    capabilities = db.Column(db.JSON, default=list)               # [契约] 能力标签数组
    frequency_range = db.Column(db.String(100))                  # 频率范围, 如 '150-160 MHz'
    transmit_power = db.Column(db.String(50))                    # 发射功率, 如 '10W'
    # Sprint 1 落图相关字段
    positionable = db.Column(db.Boolean, default=False, nullable=False)
    device_category = db.Column(db.String(32))                   # bluetooth_node/rf_communication/...
    icon_asset_id = db.Column(db.Integer, db.ForeignKey('icon_assets.id', ondelete='SET NULL'))
    display_color = db.Column(db.String(7))                      # marker 主色 #RRGGBB, null=用 IconCategory 默认
    # Sprint 0: combiner sub-classification for topology rendering
    sub_type = db.Column(db.String(32))                          # 'same_band'|'cross_band'|'duplexer'|None
    supported_bands = db.Column(db.JSON, default=list)           # ['350M','400M'] for cross-band combiner / single for same-band
    # 补差 (2026-05-11): 绑定驱动版本 — 启用健康度参数维度的真实计算
    driver_version_id = db.Column(db.Integer, db.ForeignKey('driver_versions.id', ondelete='SET NULL'), nullable=True)
    icon_asset = db.relationship('IconAsset', foreign_keys=[icon_asset_id], lazy='joined')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)   # 软删除

    def to_dict(self):
        return {
            'id': self.id,
            'product_type': self.product_type,
            'name': self.name,
            'model': self.model,
            'brand': self.brand,
            'mn': self.mn,
            'spec': self.spec,
            'description': self.description,
            'sub_type': self.sub_type,
            'supported_bands': self.supported_bands or [],
            'driver_version_id': self.driver_version_id,
            'capabilities': self.capabilities or [],
            'frequency_range': self.frequency_range,
            'transmit_power': self.transmit_power,
            'positionable': self.positionable,
            'device_category': self.device_category,
            'icon_asset_id': self.icon_asset_id,
            'display_color': self.display_color,
            'icon_asset': (self.icon_asset.to_dict() if getattr(self, 'icon_asset', None) else None),
        }


class Device(db.Model):
    """设备表.

    Column names track the legacy NetFlex30 `devices` table 1:1 wherever possible
    so that migration SQL is mostly `INSERT ... SELECT` without column renames.
    The full mapping lives in `docs/migration/netflex30-devices.md`. Only one
    true semantic translation remains: `device_type` (varchar) vs old `type`
    (tinyint enum). See `app/migration/legacy_maps.LEGACY_DEVICE_TYPE_MAP`.

    API contract: `to_dict()` preserves the old frontend-facing field names
    (`icon`, `location_desc`, `product_type_id`) even though the DB columns
    were renamed to match legacy (`device_image`, `location`, `device_type_id`).
    """

    __tablename__ = 'devices'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    # LEGACY rename: new `device_type` (varchar) replaces old `type` (tinyint enum).
    # See app/migration/legacy_maps.LEGACY_DEVICE_TYPE_MAP for the translation.
    device_type = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default='offline')
    # LEGACY rename: DB column `device_image` matches old NetFlex30. to_dict() still emits 'icon'.
    device_image = db.Column(db.String(50), default='radio')
    # LEGACY rename: DB column `location` matches old NetFlex30. to_dict() still emits 'location_desc'.
    location = db.Column(db.String(200))
    position_lng = db.Column(db.Float)   # new: outdoor GPS
    position_lat = db.Column(db.Float)
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'))
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'))
    indoor_pos_x = db.Column(db.Float)   # 室内 X 坐标 [契约 v1] 单位=米, 原点=楼层图纸左上, X 向右增, Y 向下增. 蓝牙定位输出落库位置
    indoor_pos_y = db.Column(db.Float)   # 室内 Y 坐标 [契约 v1] 单位=米 (见 indoor_pos_x)
    # LEGACY rename: DB column `device_type_id` matches old NetFlex30 (old table was
    # also called `device_types`; new table is `product_types` — column name alone
    # matches old schema). to_dict() still emits 'product_type_id' for API stability.
    device_type_id = db.Column(db.Integer, db.ForeignKey('product_types.id', ondelete='SET NULL'))

    # ── Legacy-compatible fields (1:1 with NetFlex30 devices table) ──
    parent_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))  # LEGACY: old pid (0 → NULL at migration)
    sn = db.Column(db.String(255))                         # LEGACY: serial number
    device_code = db.Column(db.String(255))                # LEGACY: unique device code (partial-unique index)
    device_ip = db.Column(db.String(255))                  # LEGACY
    device_port = db.Column(db.Integer)                    # LEGACY: old smallint, widened to int
    device_channel_id = db.Column(db.String(255))          # LEGACY rename: old `device_id` (conflicts with PK, must rename)
    address = db.Column(db.String(255))                    # LEGACY
    location_index = db.Column(db.String(255))             # LEGACY
    location_image = db.Column(db.String(255))             # LEGACY
    is_online = db.Column(db.Boolean, default=False)       # LEGACY: old tinyint 0/1 → boolean
    active_time = db.Column(db.BigInteger)                 # LEGACY: activation time (unix seconds)
    source = db.Column(db.String(20), default='manual')           # [契约] manual/edge_confirmed/edge_pending
    gateway_id = db.Column(db.Integer)                            # 来源边缘 SA id
    last_seen_at = db.Column(db.DateTime)                         # alive 检测
    major = db.Column(db.Integer)                                # BLE 信标 major (Sprint A.1)
    minor = db.Column(db.Integer)                                # BLE 信标 minor
    tx_power = db.Column(db.Integer)                             # BLE 标定 RSSI dBm @ 1m
    mac_address = db.Column(db.String(17))                       # MAC (BLE/对讲机用)
    ble_uuid = db.Column(db.String(36))                    # iBeacon UUID
    talkie_id = db.Column(db.Integer)                      # 对讲机 Radio ID, 项目内唯一 (1~65535)
    repeater_id = db.Column(db.Integer)                    # 信道机 Repeater ID, 项目内唯一 (1~65535)
    # Sprint 2.4: 位置归属互斥 (indoor/outdoor) — 取代 calibration_status 派生
    location_mode = db.Column(db.String(10))                # 'indoor' | 'outdoor' | NULL                          # iBeacon/BLE UUID (8-4-4-4-12 hex)
    positioning_capability = db.Column(db.String(32), nullable=True)  # LOC-A 定位能力: static/single_beacon/... (DB 列已存在, 补 ORM 声明)
    remark = db.Column(db.String(255))                     # LEGACY
    tag = db.Column(db.String(255))                        # LEGACY
    sort_order = db.Column(db.Integer, default=50)         # LEGACY rename: old `order` is PG reserved word
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))  # LEGACY: old was varchar, needs CAST at migration
    system_id = db.Column(db.Integer, db.ForeignKey('systems.id', ondelete='SET NULL'))    # LEGACY: 0 → NULL at migration
    zone_id = db.Column(db.Integer)                        # LEGACY: old BIGINT, 0 → NULL
    alarm_type_config = db.Column(db.JSON)                 # LEGACY: old was varchar JSON-string, new is native JSON
    cabinet_no = db.Column(db.String(128))                 # LEGACY: charging cabinet
    cabinet_sub_no = db.Column(db.String(128))             # LEGACY
    cradle_charger_type = db.Column(db.Integer)            # LEGACY

    # Sprint 0: cross-system device flag (cross-band combiner uses these)
    is_cross_system = db.Column(db.Boolean, default=False, nullable=False)
    cross_system_ids = db.Column(db.JSON, default=list)         # [systemId, ...] for cross-band combiner

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)   # new: soft delete

    def _eff_area_id(self):
        """I2: 历史 area_id 空 + floor_id 有值 → 来方反推 area_id"""
        if self.area_id:
            return self.area_id
        if self.floor_id:
            try:
                from app.models.area import Floor
                f = Floor.query.get(self.floor_id)
                if f and f.area_id:
                    return f.area_id
            except Exception:
                pass
        return None

    def to_dict(self):
        # API contract: emit frontend-friendly keys even though DB columns were
        # renamed to match NetFlex30 schema. If you rename an API key, also
        # update frontend/src/views/Devices.vue and friends.
        d = {
            'id': self.id,
            'name': self.name,
            'type': self.device_type,
            'status': self.status,
            'icon': self.device_image,               # API 'icon' ← DB device_image
            'location_desc': self.location,          # API 'location_desc' ← DB location
            'pos': [self.position_lng, self.position_lat] if self.position_lng else None,
            'area_id': self._eff_area_id(),
            'floor_id': self.floor_id,
            'indoorPos': [self.indoor_pos_x, self.indoor_pos_y] if self.indoor_pos_x is not None else None,
            'product_type_id': self.device_type_id,  # API 'product_type_id' ← DB device_type_id
            # Legacy-compatible fields (API name = DB column name)
            'parent_id': self.parent_id,
            'sn': self.sn,
            'device_code': self.device_code,
            'device_ip': self.device_ip,
            'device_port': self.device_port,
            'device_channel_id': self.device_channel_id,
            'address': self.address,
            'location_index': self.location_index,
            'location_image': self.location_image,
            'is_online': self.is_online,
            'active_time': self.active_time,
            'source': self.source or 'manual',
            'gateway_id': self.gateway_id,
            # G-024 S4.1: last_seen_at 是 TIMESTAMP WITHOUT TIME ZONE 存的 UTC, isoformat() 无后缀
            # 浏览器把它当本地时间渲染 → 北京区少 8h, 跟 active_time (bigint UTC 秒, 前端 unix 转本地)
            # 对不齐. 加 'Z' 后缀让浏览器识别 UTC 自动 +8h.
            'last_seen_at': (self.last_seen_at.isoformat() + 'Z') if self.last_seen_at else None,
            'major': self.major,
            'minor': self.minor,
            'tx_power': self.tx_power,
            'mac_address': self.mac_address,
            'ble_uuid': self.ble_uuid,
            'talkie_id': self.talkie_id,
            'repeater_id': self.repeater_id,
            'location_mode': self.location_mode or 'indoor',  # Sprint 2.4: 默认 indoor (老数据兼容)
            'remark': self.remark,
            'tag': self.tag,
            'sort_order': self.sort_order,
            'project_id': self.project_id,
            'system_id': self.system_id,
            'zone_id': self.zone_id,
            'alarm_type_config': self.alarm_type_config,
            'cabinet_no': self.cabinet_no,
            'cabinet_sub_no': self.cabinet_sub_no,
            'cradle_charger_type': self.cradle_charger_type,
            'is_cross_system': bool(self.is_cross_system),
            'cross_system_ids': self.cross_system_ids or [],
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'deleted_at': self.deleted_at.isoformat() if self.deleted_at else None,
        }
        if self.device_type_id:
            pt = ProductType.query.get(self.device_type_id)
            if pt:
                d['product_model'] = pt.model
                d['product_brand'] = pt.brand
                d['product_name'] = pt.name
                d['product_type'] = pt.product_type    # 对讲机 / 信道机 / 远端机 / ...
        return d


class DeviceBinding(db.Model):
    __tablename__ = 'device_bindings'

    id = db.Column(db.Integer, primary_key=True)
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='CASCADE'), nullable=False)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'), nullable=False)
    bound_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    unbound_at = db.Column(db.DateTime, nullable=True)

    personnel = db.relationship('Personnel', backref='device_bindings')
    device = db.relationship('Device', backref='device_bindings')

    def to_dict(self):
        d = {
            'id': self.id,
            'personnel_id': self.personnel_id,
            'device_id': self.device_id,
            'bound_at': self.bound_at.isoformat() if self.bound_at else None,
            'unbound_at': self.unbound_at.isoformat() if self.unbound_at else None,
        }
        if self.personnel:
            d['personnel_name'] = self.personnel.name
            # personnel.department 字符串字段已被 drop, 改用 department_id join 出来
            if self.personnel.department_id:
                from app.models.org import Department
                dep = Department.query.get(self.personnel.department_id)
                d['personnel_department'] = dep.name if dep else None
            else:
                d['personnel_department'] = None
        if self.device:
            d['device_name'] = self.device.name
            d['device_type'] = self.device.device_type
            # 绑定列表里也带上 product_type, 方便前端过滤 "仅对讲机"
            if self.device.device_type_id:
                pt = ProductType.query.get(self.device.device_type_id)
                if pt:
                    d['product_type'] = pt.product_type
                    d['device_code'] = self.device.device_code
        return d
