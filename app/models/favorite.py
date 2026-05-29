from datetime import datetime, timezone

from app.extensions import db


class Favorite(db.Model):
    """User favorites - composite entity (person/device).

    Cross-entity favorites with composite key matching tracking store:
    "<entity_type>:<entity_id>".
    """
    __tablename__ = "favorites"
    __table_args__ = (
        db.UniqueConstraint("user_id", "entity_type", "entity_id", name="uq_favorites_user_entity"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = db.Column(db.String(20), nullable=False)  # person | device
    entity_id = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
