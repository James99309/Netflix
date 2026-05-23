"""user_dashboard.py — 用户自定义实时监控看板 (Sprint S3, 2026-05-23).

设备中心 / 实时看板页用. 一个用户多个看板 (Tab), 每个看板下若干 card.
看板/卡片均通过 ON DELETE CASCADE 关联 users / devices, 由 DB 维护一致性.
"""
from datetime import datetime, timezone
from app.extensions import db


class UserDashboard(db.Model):
    __tablename__ = 'user_dashboards'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'),
                        nullable=False, index=True)
    name = db.Column(db.String(64), nullable=False)
    tab_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    cards = db.relationship('UserDashboardCard', backref='dashboard',
                             cascade='all, delete-orphan',
                             order_by='UserDashboardCard.card_order')

    def to_dict(self, include_cards=True):
        d = {'id': self.id, 'name': self.name, 'tab_order': self.tab_order}
        if include_cards:
            d['cards'] = [c.to_dict() for c in self.cards]
        return d


class UserDashboardCard(db.Model):
    __tablename__ = 'user_dashboard_cards'

    id = db.Column(db.Integer, primary_key=True)
    dashboard_id = db.Column(db.Integer, db.ForeignKey('user_dashboards.id', ondelete='CASCADE'),
                              nullable=False, index=True)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'),
                           nullable=False, index=True)
    metric = db.Column(db.String(64), nullable=False)
    display_mode = db.Column(db.String(16), nullable=False, default='current')  # current/avg/max/min
    card_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'dashboard_id': self.dashboard_id,
            'device_id': self.device_id,
            'metric': self.metric,
            'display_mode': self.display_mode,
            'card_order': self.card_order,
        }
