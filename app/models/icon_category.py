from datetime import datetime, timezone
from app.extensions import db


class IconCategory(db.Model):
    """图标子类型字典 (用户可增减)"""
    __tablename__ = "icon_categories"
    __table_args__ = (
        db.UniqueConstraint("category", "sub_category", name="uq_icon_categories_cat_sub"),
    )

    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(32), nullable=False)        # "device" | "building_marker" | "system"
    sub_category = db.Column(db.String(32), nullable=False)    # "rf_communication" / "fire_safety" / ...
    name = db.Column(db.String(64), nullable=False)            # 中文名: "通信射频"
    icon_color = db.Column(db.String(7))                       # 默认色 #RRGGBB
    sort_order = db.Column(db.Integer, default=100)
    is_system = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))

    def to_dict(self):
        return {
            "id": self.id,
            "category": self.category,
            "sub_category": self.sub_category,
            "name": self.name,
            "icon_color": self.icon_color,
            "sort_order": self.sort_order,
            "is_system": self.is_system,
            "is_active": self.is_active,
            "notes": self.notes,
        }
