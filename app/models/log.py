"""用户模块审计表：登录日志 + 操作日志。

对齐自老 NetFlex `user_login_logs` / `operation_logs`；日志表不软删。
"""
from datetime import datetime, timezone

from app.extensions import db


class LoginLog(db.Model):
    __tablename__ = 'user_login_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    ip = db.Column(db.String(45), default='')        # 老: varchar(20)，新扩到 IPv6
    platform = db.Column(db.String(30), default='')  # web / mobile / api
    client = db.Column(db.String(200), default='')   # user-agent 摘要
    type = db.Column(db.String(20), default='login')  # login / logout
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'ip': self.ip,
            'platform': self.platform,
            'client': self.client,
            'type': self.type,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class OperationLog(db.Model):
    __tablename__ = 'operation_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'))
    type = db.Column(db.String(50), default='')     # create_user / update_user / ...
    content = db.Column(db.String(500), default='')  # 模板渲染后的说明
    ip = db.Column(db.String(45), default='')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'type': self.type,
            'content': self.content,
            'ip': self.ip,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
