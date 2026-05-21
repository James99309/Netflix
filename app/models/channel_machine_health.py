"""Sprint F2 (2026-05-21): 云端接收网关上报的信道机健康状态事件."""
from datetime import datetime, timezone

from app.extensions import db


class ChannelMachineHealthEvent(db.Model):
    """信道机健康状态转换事件 (上云端审计).

    网关 monitor 每 60s 检测一次, 状态变化时推一条到 /api/edge/channel-machine-health,
    云端落 events + 维护 active_degraded 视图. 前端 /call-recordings 顶部 banner 查
    active_degraded 渲染.
    """
    __tablename__ = 'channel_machine_health_events'

    id = db.Column(db.Integer, primary_key=True)
    driver_name = db.Column(db.String(64), nullable=False, index=True)
    channel_machine_sn = db.Column(db.String(64), nullable=True, index=True)
    state = db.Column(db.String(16), nullable=False)  # 'degraded' / 'healthy'
    sample_total = db.Column(db.Integer, nullable=True)
    sample_zero_speaker = db.Column(db.Integer, nullable=True)
    detected_at = db.Column(db.DateTime, nullable=True, index=True)  # 网关本地探测时间
    received_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                            nullable=False, index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'driver_name': self.driver_name,
            'channel_machine_sn': self.channel_machine_sn,
            'state': self.state,
            'sample_total': self.sample_total,
            'sample_zero_speaker': self.sample_zero_speaker,
            'detected_at': self.detected_at.isoformat() if self.detected_at else None,
            'received_at': self.received_at.isoformat() if self.received_at else None,
        }
