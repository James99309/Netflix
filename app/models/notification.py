from datetime import datetime, timezone

from app.extensions import db


class Notification(db.Model):
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    type = db.Column(db.String(50), nullable=False)        # alarm / work_order / patrol
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text)
    ref_type = db.Column(db.String(50), nullable=True)     # work_order / alarm / patrol_exception
    ref_id = db.Column(db.Integer, nullable=True)
    read_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'type': self.type,
            'title': self.title,
            'message': self.message,
            'ref_type': self.ref_type,
            'ref_id': self.ref_id,
            'read': self.read_at is not None,
            'read_at': self.read_at.isoformat() if self.read_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
