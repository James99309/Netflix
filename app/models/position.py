# app/models/position.py
from datetime import datetime, timezone
from app.extensions import db


class DevicePositionCurrent(db.Model):
    """定位中台快照表 — 每设备 1 行, UPSERT 维护."""
    __tablename__ = 'device_position_current'

    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'), primary_key=True)
    project_id = db.Column(db.Integer, nullable=True, index=True)
    ts = db.Column(db.DateTime(timezone=True), nullable=False)
    mode = db.Column(db.String(16), nullable=False)
    source = db.Column(db.String(64), nullable=False)
    accuracy_m = db.Column(db.Float, nullable=True)
    lng = db.Column(db.Float, nullable=True)
    lat = db.Column(db.Float, nullable=True)
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'), nullable=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'), nullable=True)
    indoor_x = db.Column(db.Float, nullable=True)
    indoor_y = db.Column(db.Float, nullable=True)
    nearest_beacon_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'), nullable=True)
    algo_metadata = db.Column(db.JSON, nullable=True)
    last_update_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    is_stale = db.Column(db.Boolean, default=False, nullable=False)


class DevicePositionTs(db.Model):
    """定位中台时序表 — 追加写, Timescale hypertable."""
    __tablename__ = 'device_positions_ts'

    ts = db.Column(db.DateTime(timezone=True), nullable=False, primary_key=True)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'), nullable=False, primary_key=True)
    project_id = db.Column(db.Integer, nullable=True)
    mode = db.Column(db.String(16), nullable=False)
    source = db.Column(db.String(64), nullable=False)
    accuracy_m = db.Column(db.Float, nullable=True)
    lng = db.Column(db.Float, nullable=True)
    lat = db.Column(db.Float, nullable=True)
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'), nullable=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'), nullable=True)
    indoor_x = db.Column(db.Float, nullable=True)
    indoor_y = db.Column(db.Float, nullable=True)
    nearest_beacon_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'), nullable=True)
    algo_metadata = db.Column(db.JSON, nullable=True)


class LocationRule(db.Model):
    """配置中心 — 7 类 scope (global/scene/wall/beacon_default/coverage/kpi/floor_mapping)."""
    __tablename__ = 'location_rules'

    id = db.Column(db.Integer, primary_key=True)
    scope = db.Column(db.String(32), nullable=False, index=True)
    key = db.Column(db.String(64), nullable=True)
    name = db.Column(db.String(128), nullable=True)
    parameters = db.Column(db.JSON, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)


class LocationCalibration(db.Model):
    """校准采样 (本 spec 阶段空表, Sprint 3+ MapManagement 录入)."""
    __tablename__ = 'location_calibrations'

    id = db.Column(db.Integer, primary_key=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='CASCADE'), nullable=False)
    x_m = db.Column(db.Float, nullable=False)
    y_m = db.Column(db.Float, nullable=False)
    rssi_vector = db.Column(db.JSON, nullable=False)
    sampled_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    sampled_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    status = db.Column(db.String(16), default='active', nullable=False)
    notes = db.Column(db.Text, nullable=True)


class FloorZone(db.Model):
    """楼层多边形分区 (本 spec 阶段空表, Sprint 3+ MapManagement 编辑)."""
    __tablename__ = 'floor_zones'

    id = db.Column(db.Integer, primary_key=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(128), nullable=True)
    polygon = db.Column(db.JSON, nullable=False)
    scene_key = db.Column(db.String(64), nullable=False)
    override_n = db.Column(db.Float, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
