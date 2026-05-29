"""Area presence snapshot - 每 5 分钟采样 1 次, 每 (project, area) 1 行.

NULL area_id = 室外 (未落任何 area boundary polygon 的 GPS).

服务用途: 仅用于 `/api/projects/<pid>/positions/presence` 端点的 areas[].series 字段.
当前点 (overview.online/offline, areas[].online_count) 实时算, 不查本表.

TTL: 60 天 (本 spec 不实现, 单独 ticket).
"""
from datetime import datetime, timezone

from app.extensions import db


class AreaPresenceSnapshot(db.Model):
    __tablename__ = 'area_presence_snapshots'

    id = db.Column(db.BigInteger, primary_key=True)
    project_id = db.Column(db.Integer, nullable=False, index=True)
    area_id = db.Column(db.Integer, nullable=True)         # NULL = 室外伪行
    ts = db.Column(db.DateTime, nullable=False)            # UTC, 对齐 :00 :05 :10 ...
    online_count = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.Index('idx_aps_proj_ts', 'project_id', 'ts'),
    )

    def to_dict(self):
        return {
            'project_id': self.project_id,
            'area_id': self.area_id,
            'ts': self.ts.isoformat() + 'Z' if self.ts else None,
            'online_count': self.online_count,
        }
