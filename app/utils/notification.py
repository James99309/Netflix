from app.extensions import db
from app.models.notification import Notification


def notify(user_id, type, title, message=None, ref_type=None, ref_id=None):
    """Create a notification for a single user. Call within an existing session."""
    db.session.add(Notification(
        user_id=user_id,
        type=type,
        title=title,
        message=message,
        ref_type=ref_type,
        ref_id=ref_id,
    ))


def notify_admins(type, title, message=None, ref_type=None, ref_id=None):
    """Create a notification for all admin users."""
    from app.models.user import User
    admins = User.query.filter_by(role='admin').filter(User.deleted_at.is_(None)).all()
    for u in admins:
        notify(u.id, type, title, message, ref_type, ref_id)


def notify_users(user_ids, type, title, message=None, ref_type=None, ref_id=None):
    """Create a notification for multiple users by ID list."""
    for uid in user_ids:
        notify(uid, type, title, message, ref_type, ref_id)
