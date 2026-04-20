"""网关运行状态阈值配置 — 单例表,1 行决定全平台的 5 态切换阈值。

用"周期数 (periods)"表达阈值, 便于直观理解"丢几次心跳算离线"。
实际秒数 = heartbeat_period_sec * *_threshold_periods

status_at(age_sec):
  age < unstable_threshold_periods * heartbeat_period_sec: 'online'
  age < offline_threshold_periods * heartbeat_period_sec:  'unstable'
  age < long_offline_threshold_periods * heartbeat_period_sec: 'offline'
  else: 'offline_long'
"""

from datetime import datetime, timezone

from app.extensions import db


class GatewayStatusConfig(db.Model):
    __tablename__ = 'gateway_status_config'

    id = db.Column(db.Integer, primary_key=True)
    # 边缘心跳周期 (秒)。边缘侧 heartbeat_worker 读此值决定发送频率;配置变更需边缘重启或下次 tick 生效
    heartbeat_period_sec = db.Column(db.Integer, nullable=False, default=3)

    # 阈值 (以心跳周期为单位)
    unstable_threshold_periods = db.Column(db.Integer, nullable=False, default=3)     # 默认 9s → 网络不稳
    offline_threshold_periods = db.Column(db.Integer, nullable=False, default=10)     # 默认 30s → 离线
    long_offline_threshold_periods = db.Column(db.Integer, nullable=False, default=60) # 默认 3min → 长时间离线

    updated_at = db.Column(db.DateTime, nullable=False,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    updated_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'),
                           nullable=True)

    def to_dict(self):
        p = self.heartbeat_period_sec
        return {
            'heartbeat_period_sec': p,
            'unstable_threshold_periods': self.unstable_threshold_periods,
            'offline_threshold_periods': self.offline_threshold_periods,
            'long_offline_threshold_periods': self.long_offline_threshold_periods,
            # 便于前端展示: 折算秒数
            'unstable_threshold_sec': p * self.unstable_threshold_periods,
            'offline_threshold_sec': p * self.offline_threshold_periods,
            'long_offline_threshold_sec': p * self.long_offline_threshold_periods,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'updated_by': self.updated_by,
        }

    @classmethod
    def get_or_create(cls):
        cfg = cls.query.get(1)
        if cfg is None:
            cfg = cls(id=1)
            db.session.add(cfg)
            db.session.commit()
        return cfg
