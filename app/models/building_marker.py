from datetime import datetime, timezone
from app.extensions import db


class BuildingMarker(db.Model):
    """建筑标识物 - 楼梯/电梯/出口/大门 等楼层图非设备对象"""
    __tablename__ = "building_markers"

    id = db.Column(db.Integer, primary_key=True)
    floor_id = db.Column(db.Integer,
                         db.ForeignKey("floors.id", ondelete="CASCADE"),
                         nullable=True, index=True)  # Sprint 2.5: outdoor bm 时为空
    icon_asset_id = db.Column(db.Integer,
                              db.ForeignKey("icon_assets.id", ondelete="RESTRICT"),
                              nullable=False, index=True)
    # Sprint 2.5: outdoor 支持
    project_id = db.Column(db.Integer, index=True)  # outdoor bm 归属项目
    location_mode = db.Column(db.String(10), default='indoor')  # 'indoor' | 'outdoor'
    outdoor_pos_lng = db.Column(db.Float)
    outdoor_pos_lat = db.Column(db.Float)

    name = db.Column(db.String(64))
    indoor_pos_x = db.Column(db.Float, nullable=True)  # Sprint 2.5: NULL 化
    indoor_pos_y = db.Column(db.Float, nullable=True)
    rotation_deg = db.Column(db.Float, default=0)
    direction = db.Column(db.String(16))           # "in" | "out" | "two_way"
    capacity = db.Column(db.Integer)
    notes = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    icon_asset = db.relationship("IconAsset", lazy="joined")

    def to_dict(self):
        d = {
            "id": self.id,
            "floor_id": self.floor_id,
            "icon_asset_id": self.icon_asset_id,
            "name": self.name,
            "indoor_pos_x": self.indoor_pos_x,
            "indoor_pos_y": self.indoor_pos_y,
            "rotation_deg": self.rotation_deg,
            "direction": self.direction,
            "capacity": self.capacity,
            "notes": self.notes,
            "project_id": self.project_id,
            "location_mode": self.location_mode or 'indoor',
            "outdoor_pos": [self.outdoor_pos_lng, self.outdoor_pos_lat] if self.outdoor_pos_lng is not None else None,
        }
        if self.icon_asset:
            d["icon_asset"] = self.icon_asset.to_dict()
        return d
