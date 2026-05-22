from datetime import datetime, timezone

from app.extensions import db


class AlarmHandleLog(db.Model):
    """告警处理操作流水 (S1.A 2026-05-22)

    每次用户对告警的操作 (acknowledge/start/resolve/close/ignore/transfer/comment)
    都落一条, 供审计 + MTTA/MTTR 统计.
    """
    __tablename__ = 'alarm_handle_logs'

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    alarm_id = db.Column(
        db.Integer,
        db.ForeignKey('alarms.id', ondelete='CASCADE'),
        nullable=False,
        index=True,
    )
    user_id = db.Column(db.Integer, nullable=False, index=True)
    action = db.Column(db.String(32), nullable=False)
    # action: acknowledge / start_processing / resolve / close / ignore /
    #         transfer_workorder / comment / escalate / auto_recover / auto_close
    from_status = db.Column(db.String(16), nullable=True)
    to_status = db.Column(db.String(16), nullable=True)
    comment = db.Column(db.Text, nullable=True)
    extra = db.Column(db.JSON, nullable=True)
    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    def to_dict(self, user_map=None):
        d = {
            'id': self.id,
            'alarm_id': self.alarm_id,
            'user_id': self.user_id,
            'action': self.action,
            'from_status': self.from_status,
            'to_status': self.to_status,
            'comment': self.comment,
            'extra': self.extra,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if user_map and self.user_id in user_map:
            u = user_map[self.user_id]
            d['user_name'] = u.realname or u.account
        return d
