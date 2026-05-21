from datetime import datetime, timezone

from app.extensions import db


class Recording(db.Model):
    """通话录音记录表。

    Sprint 0 (2026-05-20) 重构: 配合通话录音业务模块, 新增 device_code/file_path/
    original_name/mime_type/gateway_id/deleted_at 字段。
    - 文件主存云端 uploads/recordings/{project_id}/YYYY/MM/DD/{uuid4}.mp3
    - 老 file_name 列 DB 保留向后兼容, 模型层不再读写, 180d 后单独迁移 DROP
    - 时间字段对齐 Sprint -1 (2026-05-10) 统一架构: DB naive UTC, 显示侧转项目时区
    """
    __tablename__ = 'recordings'

    id = db.Column(db.Integer, primary_key=True)

    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'), nullable=True)
    device_code = db.Column(db.String(64), nullable=True, index=True)  # 设备未注册时 fallback 用

    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='SET NULL'), nullable=True)

    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    system_id = db.Column(db.Integer, db.ForeignKey('systems.id', ondelete='SET NULL'),
                          nullable=True, index=True)
    gateway_id = db.Column(db.Integer, nullable=True)  # 多网关识别预留

    # 录音类型: 0=全呼 1=私呼 2=组呼
    call_type = db.Column(db.Integer, nullable=False, default=0)

    # 时长(秒), 驱动可能上报 NULL — 统一作为 0s 桶处理
    duration = db.Column(db.Integer, nullable=True)

    # 通话起止 (naive UTC, 与 alarms 一致)
    start_time = db.Column(db.DateTime, nullable=True)
    over_time = db.Column(db.DateTime, nullable=True)

    # 新文件路径: 相对 uploads/ 的路径, 形如 recordings/{project_id}/2026/05/20/abc.mp3
    file_path = db.Column(db.String(500), nullable=True)
    # 原驱动文件名 (例如 000007D1_00000001_054025.mp3), 排错时回溯用
    original_name = db.Column(db.String(255), nullable=True)
    mime_type = db.Column(db.String(32), nullable=True, default='audio/mpeg')
    file_size = db.Column(db.Integer, nullable=True)  # 字节

    # 老 file_name 列保留 DB 兼容, 模型层不读写 (180d 后单独迁移 DROP)
    # file_name = db.Column(db.String(500))  # legacy

    tag = db.Column(db.String(100), nullable=True, default='')
    status = db.Column(db.Integer, nullable=False, default=1)

    # Sprint C (2026-05-21): 驱动 V1.0.3 协议字段 (主呼/被叫 talkie_id, 时隙, 信道机关联)
    speaker_talkie_id = db.Column(db.Integer, nullable=True, index=True)            # int(speakerId, 16), 主呼方对讲机 Radio ID
    receiver_talkie_id = db.Column(db.Integer, nullable=True)                       # int(receiverId, 16), 被叫方 Radio ID
    communication_timeslot = db.Column(db.Integer, nullable=True)                   # 时隙 0/1
    channel_machine_code = db.Column(db.String(64), nullable=True, index=True)      # 信道机 UUID (Device.device_code)
    channel_machine_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'), nullable=True)

    # 软删除 (按 CLAUDE.md 规范)
    deleted_at = db.Column(db.DateTime, nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))
    updated_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
                           onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

    # Sprint C (2026-05-21): 信道机 FK relationship (单向, 不反查避免 backref 冲突)
    channel_machine = db.relationship('Device', foreign_keys=[channel_machine_id])

    # Sprint E (2026-05-21): driver byte[18] 单字段不能决定呼叫类型.
    # 3 通 PTT 实测: 全呼 (call_type=0, receiver=0xFFFFFF), 个呼 (call_type=3, receiver=对讲机 ID),
    # 组呼 (call_type=0, receiver=组 ID). CALL_TYPE_LABELS 老字典作废, 改派生.
    BROADCAST_RECEIVER_ID = 16777215  # 0xFFFFFF, DMR 协议广播地址
    CALL_TYPE_LABELS = {0: '全呼', 1: '私呼', 2: '组呼'}  # 兼容旧 raw 字典, 不再用

    @classmethod
    def derive_call_kind(cls, call_type, receiver_talkie_id):
        """派生业务语义 (全呼/私呼/组呼).

        优先级: receiver=0xFFFFFF → 全呼; raw call_type=3 → 私呼; 其他 → 组呼.
        """
        if receiver_talkie_id == cls.BROADCAST_RECEIVER_ID:
            return '全呼'
        if call_type == 3:
            return '私呼'
        if call_type == 0:
            return '组呼'
        return f'未知 (raw={call_type})'

    def to_dict(self, device_map=None, personnel_map=None,
                dept_map=None, channel_machine_map=None,
                receiver_resolved_map=None, freq_map=None):
        d = {
            'id': self.id,
            'device_id': self.device_id,
            'device_code': self.device_code,
            'device_name': None,
            'personnel_id': self.personnel_id,
            'personnel_name': None,
            'call_type': self.call_type,
            # Sprint E (2026-05-21): 派生需要 receiver, 单 raw 字段不够
            'call_type_label': self.derive_call_kind(self.call_type, self.receiver_talkie_id),
            'duration': self.duration,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'over_time': self.over_time.isoformat() if self.over_time else None,
            'file_path': self.file_path,
            'original_name': self.original_name,
            'mime_type': self.mime_type,
            'file_size': self.file_size,
            'stream_url': f'/api/recordings/{self.id}/file' if self.file_path else None,
            'download_url': f'/api/recordings/{self.id}/download' if self.file_path else None,
            'tag': self.tag,
            'status': self.status,
            'gateway_id': self.gateway_id,
            'system_id': self.system_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            # Sprint C 新字段
            'speaker_talkie_id': self.speaker_talkie_id,
            'receiver_talkie_id': self.receiver_talkie_id,
            # Sprint E (2026-05-21): 全呼 receiver 是广播 ID 0xFFFFFF, 前端不应裸显示
            'receiver_display': (
                '全体' if self.receiver_talkie_id == self.BROADCAST_RECEIVER_ID
                else (str(self.receiver_talkie_id) if self.receiver_talkie_id is not None else None)
            ),
            'communication_timeslot': self.communication_timeslot,
            'channel_machine_id': self.channel_machine_id,
            'channel_machine_code': self.channel_machine_code,
            'channel_machine_name': None,
            'frequency_mhz': None,
            'speaker_department': None,
            'receiver_device_id': None,
            'receiver_device_name': None,
            'receiver_personnel_id': None,
            'receiver_personnel_name': None,
            'receiver_department': None,
        }
        if device_map and self.device_id:
            dev = device_map.get(self.device_id)
            if dev:
                d['device_name'] = dev.name
        if personnel_map and self.personnel_id:
            p = personnel_map.get(self.personnel_id)
            if p:
                d['personnel_name'] = p.name
                if dept_map and p.department_id:
                    dep = dept_map.get(p.department_id)
                    if dep:
                        d['speaker_department'] = dep.name
        if channel_machine_map and self.channel_machine_id:
            chm = channel_machine_map.get(self.channel_machine_id)
            if chm:
                d['channel_machine_name'] = chm.name
        if receiver_resolved_map and self.receiver_talkie_id is not None:
            r = receiver_resolved_map.get(self.receiver_talkie_id)
            if r:
                d['receiver_device_id'] = r.get('device_id')
                d['receiver_device_name'] = r.get('device_name')
                d['receiver_personnel_id'] = r.get('personnel_id')
                d['receiver_personnel_name'] = r.get('personnel_name')
                d['receiver_department'] = r.get('department')
        # Sprint D-fix (2026-05-21): 频率配在信道机上, 不在主呼方对讲机上
        if freq_map and self.channel_machine_id:
            d['frequency_mhz'] = freq_map.get(self.channel_machine_id)
        return d
