"""通信日志 — 平台侧聚合。

数据来源:
1. 边缘 sync_worker 定时批量上传本地 comm_logs(通过 POST /api/comm-logs/batch)
2. 平台 6 个入站端点的 @log_edge_inbound hook 实时记录(平台视角 recv)

展示:
    /api/edges/<id>/targets/<driver_name>/comm-logs 按 (edge_sa_id, driver_name, ts) 查
"""

from datetime import datetime, timezone

from app.extensions import db


class CommLog(db.Model):
    __tablename__ = 'comm_logs'

    id = db.Column(db.BigInteger, primary_key=True)
    ts = db.Column(db.DateTime, nullable=False,
                   default=lambda: datetime.now(timezone.utc), index=True)

    # 聚合键 — 边缘 service_account id + 驱动名
    edge_sa_id = db.Column(
        db.Integer,
        db.ForeignKey('service_accounts.id', ondelete='SET NULL'),
        nullable=True, index=True,
    )
    driver_name = db.Column(db.String(64), nullable=True, index=True)

    # 设备关联(可选,只有能反查到才填)
    device_code = db.Column(db.String(64), nullable=True, index=True)
    device_id = db.Column(db.Integer, nullable=True)

    # 链路三要素
    source = db.Column(db.String(16), nullable=False)       # device / edge / platform
    target = db.Column(db.String(16), nullable=False)       # device / edge / platform
    direction = db.Column(db.String(8), nullable=False)     # send / recv (基于 source 视角)

    # 协议/端点
    protocol = db.Column(db.String(16), nullable=False)     # udp / http
    endpoint = db.Column(db.String(255), nullable=True)     # HTTP path 或 "UDP:0x48D0"

    # 载荷
    payload = db.Column(db.Text, nullable=True)             # 截断 4KB
    payload_size = db.Column(db.Integer, nullable=True)
    status_code = db.Column(db.Integer, nullable=True)      # HTTP 响应码
    error = db.Column(db.Text, nullable=True)

    # G-016: 边缘生成的幂等键 (uuid4().hex), 与 edge_sa_id 共同唯一
    # 老数据 NULL, 不受 UNIQUE 约束 (partial index WHERE client_id IS NOT NULL)
    client_id = db.Column(db.String(32), nullable=True, index=True)

    # G-022: 该日志产生时, 网关 active 的驱动版本 (用于按当时字典解释 paramCode 等)
    # 老数据 NULL; FK 不加约束避免删 version 时级联难定
    effective_version_id = db.Column(db.Integer, nullable=True, index=True)

    __table_args__ = (
        db.Index('idx_comm_logs_edge_driver_ts', 'edge_sa_id', 'driver_name', 'ts'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'ts': self.ts.isoformat() + 'Z' if self.ts else None,
            'edge_sa_id': self.edge_sa_id,
            'driver_name': self.driver_name,
            'device_code': self.device_code,
            'device_id': self.device_id,
            'source': self.source,
            'target': self.target,
            'direction': self.direction,
            'protocol': self.protocol,
            'endpoint': self.endpoint,
            'payload': self.payload,
            'payload_size': self.payload_size,
            'status_code': self.status_code,
            'error': self.error,
            'client_id': self.client_id,
            'effective_version_id': self.effective_version_id,
        }
