from datetime import datetime, timezone

from app.extensions import db


class Recording(db.Model):
    """录音记录表 — 对齐老系统 RecordingModel 字段."""
    __tablename__ = 'recordings'

    id = db.Column(db.Integer, primary_key=True)

    # 对讲机 (老系统 device_id varchar, 新系统改为 FK)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'), nullable=True)
    # 通话目标人员
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='SET NULL'), nullable=True)

    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))

    # 录音类型 — 老系统: 0=全呼 1=私呼 2=组呼
    call_type = db.Column(db.Integer, nullable=False, default=0)

    # 时长(秒) — 老系统 duration unsigned int
    duration = db.Column(db.Integer, nullable=True)

    # 开始/结束时间 — 老系统 start_time/over_time 存 unix timestamp, 新系统用 DateTime
    start_time = db.Column(db.DateTime, nullable=True)
    over_time = db.Column(db.DateTime, nullable=True)

    # 文件 — 老系统 file_name varchar
    file_name = db.Column(db.String(500), nullable=False, default='')
    file_size = db.Column(db.Integer, nullable=True)  # 字节

    # 标签 — 老系统 tag varchar
    tag = db.Column(db.String(100), nullable=True, default='')

    # 状态 — 老系统 status tinyint default 1
    status = db.Column(db.Integer, nullable=False, default=1)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    CALL_TYPE_LABELS = {0: '全呼', 1: '私呼', 2: '组呼'}

    def to_dict(self, device_map=None, personnel_map=None):
        d = {
            'id': self.id,
            'device_id': self.device_id,
            'device_name': None,
            'personnel_id': self.personnel_id,
            'personnel_name': None,
            'call_type': self.call_type,
            'call_type_label': self.CALL_TYPE_LABELS.get(self.call_type, '未知'),
            'duration': self.duration,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'over_time': self.over_time.isoformat() if self.over_time else None,
            'file_name': self.file_name,
            'file_url': f'/uploads/recordings/{self.file_name}' if self.file_name else None,
            'file_size': self.file_size,
            'tag': self.tag,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if device_map and self.device_id:
            dev = device_map.get(self.device_id)
            if dev:
                d['device_name'] = dev.name
        if personnel_map and self.personnel_id:
            p = personnel_map.get(self.personnel_id)
            if p:
                d['personnel_name'] = p.name
        return d
