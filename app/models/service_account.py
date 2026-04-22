"""服务账号 (Service Account) - 机器身份,用于边缘网关等非人客户端。

与 users 表独立,不混淆"人"与"机器"。鉴权入口:
- POST /api/auth/service-token (api_key + hw_fingerprint -> JWT)

参见:docs/plans/2026-04-14-cloud-edge-bridge.md §2
"""
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash

from app.extensions import db


class ServiceAccount(db.Model):
    __tablename__ = 'service_accounts'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), nullable=False)              # unique via partial index
    role = db.Column(db.String(32), nullable=False)              # 'edge_gateway' 等
    api_key_hash = db.Column(db.String(255), nullable=False)
    api_key_prefix = db.Column(db.String(16), nullable=False)    # 前 8 位明文便于排查
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=True)
    # 阶段 3: 网关归属的业务系统 (System). 一个网关属于一个系统,
    # 一个系统可挂多个网关(冗余/主备)。系统被删除时 SET NULL, 网关仍保留。
    system_id = db.Column(db.Integer, db.ForeignKey('systems.id', ondelete='SET NULL'),
                          nullable=True, index=True)

    # 硬件指纹绑定 (§2.6)
    hw_fingerprint = db.Column(db.String(64), nullable=True)
    fingerprint_locked_at = db.Column(db.DateTime, nullable=True)

    enabled = db.Column(db.Boolean, default=True, nullable=False)

    # 审计
    last_used_at = db.Column(db.DateTime, nullable=True)
    last_used_ip = db.Column(db.String(64), nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(
        db.DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    deleted_at = db.Column(db.DateTime, nullable=True)

    def set_api_key(self, api_key: str) -> None:
        self.api_key_hash = generate_password_hash(api_key)
        self.api_key_prefix = api_key[:8]

    def check_api_key(self, api_key: str) -> bool:
        return check_password_hash(self.api_key_hash, api_key)

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'name': self.name,
            'role': self.role,
            'api_key_prefix': self.api_key_prefix,
            'project_id': self.project_id,
            'system_id': self.system_id,
            'hw_fingerprint_set': self.hw_fingerprint is not None,
            'fingerprint_locked_at': self.fingerprint_locked_at.isoformat() if self.fingerprint_locked_at else None,
            'enabled': self.enabled,
            'last_used_at': self.last_used_at.isoformat() if self.last_used_at else None,
            'last_used_ip': self.last_used_ip,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
