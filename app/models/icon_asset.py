from datetime import datetime, timezone
from app.extensions import db


class IconAsset(db.Model):
    """图标资源 (PNG/SVG, 用户可上传)"""
    __tablename__ = "icon_assets"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)            # "信道机-A100" / "AED 急救箱"
    category_id = db.Column(db.Integer,
                            db.ForeignKey("icon_categories.id", ondelete="CASCADE"),
                            nullable=False, index=True)

    file_path = db.Column(db.String(256))                       # 服务端路径
    file_url = db.Column(db.String(256))                        # 对外 URL
    file_format = db.Column(db.String(8))                       # "png" | "svg" | "jpg" | "emoji"
    file_size = db.Column(db.Integer)

    display_color = db.Column(db.String(7))                     # 覆盖 IconCategory.icon_color
    width_px = db.Column(db.Integer, default=32)
    height_px = db.Column(db.Integer, default=32)
    bg_opacity = db.Column(db.Integer, default=20)  # 背景色透明度 0-100

    is_system = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    created_by = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))

    category = db.relationship("IconCategory", backref="assets", lazy="joined")

    def to_dict(self, include_category=True):
        d = {
            "id": self.id,
            "name": self.name,
            "category_id": self.category_id,
            "file_url": self.file_url,
            "file_format": self.file_format,
            "file_size": self.file_size,
            "display_color": self.display_color,
            "width_px": self.width_px,
            "height_px": self.height_px,
            "bg_opacity": self.bg_opacity if self.bg_opacity is not None else 20,
            "is_system": self.is_system,
            "is_active": self.is_active,
            "notes": self.notes,
        }
        # 反向查关联的 ProductType (单选)
        try:
            from app.models.device import ProductType
            pt = ProductType.query.filter_by(icon_asset_id=self.id).first()
            d["product_type_id"] = pt.id if pt else None
        except Exception:
            d["product_type_id"] = None
        if include_category and self.category:
            d["category"] = self.category.to_dict()
        return d
