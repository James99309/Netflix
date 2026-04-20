"""配对码: 短码 → 兑换 api_key + 硬件指纹绑定 (首次接入网关)。"""

from datetime import datetime, timezone

from app.extensions import db


class PairingCode(db.Model):
    """短码一次性兑换凭证。

    工作流:
      1. admin POST /api/admin/pairing-codes → 生成 code + 预留 (name, project_id)
      2. 运维在边缘机输入 code + hw_fingerprint → POST /api/gateway/claim
      3. 平台校验 code 有效期 + 未被兑换 → 创建 SA + 签发 api_key + 锁定指纹
      4. 标记 claimed_at / claimed_sa_id / claimed_fingerprint,防二次兑换
    """
    __tablename__ = 'pairing_codes'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(32), nullable=False, unique=True, index=True)

    # 预留的网关配置 - 兑换时用来创建 SA
    name = db.Column(db.String(64), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=True)
    description = db.Column(db.Text, nullable=True)

    created_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'),
                           nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)

    claimed_at = db.Column(db.DateTime, nullable=True)
    claimed_sa_id = db.Column(db.Integer,
                              db.ForeignKey('service_accounts.id', ondelete='SET NULL'),
                              nullable=True)
    claimed_fingerprint = db.Column(db.String(64), nullable=True)
    claimed_ip = db.Column(db.String(64), nullable=True)

    revoked_at = db.Column(db.DateTime, nullable=True)

    def status(self) -> str:
        now = datetime.now(timezone.utc)
        if self.revoked_at:
            return 'revoked'
        if self.claimed_at:
            return 'claimed'
        exp = self.expires_at
        if exp and exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp and exp < now:
            return 'expired'
        return 'pending'

    def to_dict(self, include_code=False):
        d = {
            'id': self.id,
            'name': self.name,
            'project_id': self.project_id,
            'description': self.description,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'claimed_at': self.claimed_at.isoformat() if self.claimed_at else None,
            'claimed_sa_id': self.claimed_sa_id,
            'claimed_fingerprint_prefix': (self.claimed_fingerprint[:12] + '…')
                if self.claimed_fingerprint else None,
            'claimed_ip': self.claimed_ip,
            'revoked_at': self.revoked_at.isoformat() if self.revoked_at else None,
            'status': self.status(),
        }
        if include_code:
            d['code'] = self.code
        return d
