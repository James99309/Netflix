"""陌生设备访问 — 平台 mirror 表 (G-017)。

边缘 RejectedAttempt 表是 per-edge 的本地表; 平台需要聚合所有网关的视图。
原架构是 ProxyCall (实时调边缘 ops), 缺点:
  - GATEWAY_BASE_URL 硬编码, 不支持多网关
  - 边缘离线 UI 看不到该网关历史

mirror 方案: 边缘每 60s push 全量到平台,平台 upsert 本表,UI 直接读。
PATCH 状态时平台先写 mirror, 再异步透传边缘 (失败下次边缘 push 自我恢复)。

幂等键: (edge_sa_id, edge_attempt_id) UNIQUE — 边缘本地 id 不是全局唯一,加 sa_id 拼成全局键。
"""
from datetime import datetime, timezone

from app.extensions import db


class CachedRejectedAttempt(db.Model):
    __tablename__ = 'cached_rejected_attempts'

    id = db.Column(db.Integer, primary_key=True)

    # 关键 mirror 键 — 标识来源网关 + 边缘本地 id
    edge_sa_id = db.Column(db.Integer,
                           db.ForeignKey('service_accounts.id', ondelete='CASCADE'),
                           nullable=False, index=True)
    edge_attempt_id = db.Column(db.Integer, nullable=False)

    # 业务字段 — 跟边缘 RejectedAttempt 同形
    ip = db.Column(db.String(64), nullable=False, index=True)
    device_type = db.Column(db.String(64), nullable=False, index=True)
    first_attempt_at = db.Column(db.DateTime)
    last_attempt_at = db.Column(db.DateTime, index=True)
    count = db.Column(db.Integer, default=1)
    status = db.Column(db.String(20), nullable=False, default='pending', index=True)
    last_payload = db.Column(db.Text)
    viewed_at = db.Column(db.DateTime, index=True)
    gateway_name = db.Column(db.String(64))
    driver_name = db.Column(db.String(64))
    payload_history = db.Column(db.JSON)

    # 平台 ingest 时刻 — 每次 edge push 更新
    cached_at = db.Column(db.DateTime, nullable=False,
                          default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.UniqueConstraint('edge_sa_id', 'edge_attempt_id', name='uq_edge_attempt'),
    )

    def to_dict(self):
        return {
            'id': self.id,                    # mirror 表 id, 前端 PATCH/DELETE 用此
            'edge_sa_id': self.edge_sa_id,    # 哪个网关
            'edge_attempt_id': self.edge_attempt_id,
            'ip': self.ip,
            'device_type': self.device_type,
            'first_attempt_at': self.first_attempt_at.isoformat() + 'Z' if self.first_attempt_at else None,
            'last_attempt_at': self.last_attempt_at.isoformat() + 'Z' if self.last_attempt_at else None,
            'count': self.count,
            'status': self.status,
            'last_payload': self.last_payload,
            'viewed_at': self.viewed_at.isoformat() + 'Z' if self.viewed_at else None,
            'gateway_name': self.gateway_name,
            'driver_name': self.driver_name,
            'payload_history': self.payload_history,
            'cached_at': self.cached_at.isoformat() + 'Z' if self.cached_at else None,
        }
