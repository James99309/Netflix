from datetime import datetime, timezone

from app.extensions import db


class WorkOrder(db.Model):
    __tablename__ = 'work_orders'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    order_no = db.Column(db.String(20), nullable=False)
    type = db.Column(db.Integer, nullable=False)              # 0=repair, 1=maintenance
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    status = db.Column(db.Integer, nullable=False, default=0) # 0-5
    audit_remarks = db.Column(db.Text)
    personnel_ids = db.Column(db.JSON)
    created_by = db.Column(db.String(100))
    started_at = db.Column(db.DateTime)
    finished_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime,
                           default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime)

    alarm_items = db.relationship('WorkOrderAlarmItem', backref='order', lazy=True,
                                  cascade='all, delete-orphan')
    maintenance_items = db.relationship('WorkOrderMaintenanceItem', backref='order', lazy=True,
                                        cascade='all, delete-orphan')
    history = db.relationship('WorkOrderHistory', backref='order', lazy=True,
                              cascade='all, delete-orphan')

    STATUS_LABELS = {
        0: '待处理', 1: '执行中', 2: '待验收',
        3: '已驳回', 4: '已完成', 5: '已取消',
    }
    TYPE_LABELS = {0: '维修工单', 1: '维保工单'}

    def to_dict(self, personnel_map=None):
        pids = self.personnel_ids or []
        names = []
        if personnel_map and pids:
            names = [personnel_map[pid].name for pid in pids if pid in personnel_map]
        return {
            'id': self.id,
            'order_no': self.order_no,
            'type': self.type,
            'type_label': self.TYPE_LABELS.get(self.type, ''),
            'name': self.name,
            'description': self.description,
            'status': self.status,
            'status_label': self.STATUS_LABELS.get(self.status, ''),
            'audit_remarks': self.audit_remarks,
            'personnel_ids': pids,
            'personnel_names': names,
            'created_by': self.created_by,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'finished_at': self.finished_at.isoformat() if self.finished_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class WorkOrderAlarmItem(db.Model):
    __tablename__ = 'work_order_alarm_items'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('work_orders.id', ondelete='CASCADE'), nullable=False)
    alarm_id = db.Column(db.Integer, db.ForeignKey('alarms.id', ondelete='SET NULL'))
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))
    alarm_info = db.Column(db.String(200))
    status = db.Column(db.Integer, nullable=False, default=0)  # 0=pending, 1=resolved, 2=processing
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    STATUS_LABELS = {0: '待处理', 1: '已解决', 2: '处理中'}

    def to_dict(self, device_map=None):
        d = {
            'id': self.id,
            'order_id': self.order_id,
            'alarm_id': self.alarm_id,
            'device_id': self.device_id,
            'alarm_info': self.alarm_info,
            'status': self.status,
            'status_label': self.STATUS_LABELS.get(self.status, ''),
            'remark': self.remark,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if device_map and self.device_id and self.device_id in device_map:
            d['device_name'] = device_map[self.device_id].name
        return d


class WorkOrderMaintenanceItem(db.Model):
    __tablename__ = 'work_order_maintenance_items'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('work_orders.id', ondelete='CASCADE'), nullable=False)
    maintenance_type = db.Column(db.Integer, nullable=False)   # 1-4
    title = db.Column(db.String(100), nullable=False)
    status = db.Column(db.Integer, nullable=False, default=0)  # 0=pending, 1=completed
    remark = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    MAINTENANCE_TYPES = {
        1: '设备清灰', 2: '设备运行检查', 3: '设备指标测试', 4: '通话质量测试',
    }

    def to_dict(self):
        return {
            'id': self.id,
            'order_id': self.order_id,
            'maintenance_type': self.maintenance_type,
            'title': self.title,
            'status': self.status,
            'status_label': '已完成' if self.status == 1 else '待完成',
            'remark': self.remark,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class WorkOrderHistory(db.Model):
    __tablename__ = 'work_order_history'

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('work_orders.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(500), nullable=False)
    created_by = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'order_id': self.order_id,
            'title': self.title,
            'created_by': self.created_by,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
