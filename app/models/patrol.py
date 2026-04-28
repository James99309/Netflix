from datetime import datetime, timezone

from app.extensions import db


class PatrolCheckpoint(db.Model):
    __tablename__ = 'patrol_checkpoints'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(20), nullable=False, default='outdoor')  # outdoor / indoor
    position_lng = db.Column(db.Float)
    position_lat = db.Column(db.Float)
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'))
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'))
    indoor_pos_x = db.Column(db.Float)   # 巡检点室内 X 坐标 [契约 v1] 单位=米, 原点=楼层图纸左上
    indoor_pos_y = db.Column(db.Float)   # 巡检点室内 Y 坐标 [契约 v1] 单位=米
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    def to_dict(self):
        d = {
            'id': self.id,
            'project_id': self.project_id,
            'name': self.name,
            'type': self.type,
            'pos': [self.position_lng, self.position_lat] if self.position_lng else None,
            'area_id': self.area_id,
            'floor_id': self.floor_id,
        }
        if self.indoor_pos_x is not None:
            d['indoorPos'] = [self.indoor_pos_x, self.indoor_pos_y]
        return d


class PatrolRoute(db.Model):
    __tablename__ = 'patrol_routes'

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    name = db.Column(db.String(100), nullable=False)
    mode = db.Column(db.String(20), nullable=False, default='seq')  # seq / random
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    points = db.relationship('PatrolRoutePoint', backref='route',
                             cascade='all, delete-orphan',
                             order_by='PatrolRoutePoint.seq_order')

    def to_dict(self, include_points=False):
        d = {
            'id': self.id,
            'name': self.name,
            'mode': self.mode,
            'point_count': len(self.points),
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_points:
            d['checkpoints'] = []
            for rp in self.points:
                cp = PatrolCheckpoint.query.get(rp.checkpoint_id)
                if cp:
                    cpd = cp.to_dict()
                    cpd['seq_order'] = rp.seq_order
                    if rp.waypoints:
                        cpd['waypoints'] = rp.waypoints
                    d['checkpoints'].append(cpd)
        return d


class PatrolRoutePoint(db.Model):
    __tablename__ = 'patrol_route_points'

    id = db.Column(db.Integer, primary_key=True)
    route_id = db.Column(db.Integer, db.ForeignKey('patrol_routes.id', ondelete='CASCADE'), nullable=False)
    checkpoint_id = db.Column(db.Integer, db.ForeignKey('patrol_checkpoints.id', ondelete='CASCADE'), nullable=False)
    seq_order = db.Column(db.Integer, nullable=False, default=0)
    waypoints = db.Column(db.JSON, nullable=True)  # [[lng, lat], ...] intermediate path points


class PatrolPlan(db.Model):
    __tablename__ = 'patrol_plans'

    # Legacy alignment: see docs/migration/netflex30-patrol.md
    # Old table: patrol_plan (tinyint enums for cycle_type/status).
    # New schema uses string enums aligned with legacy semantics via
    # app/migration/legacy_maps.py (LEGACY_PATROL_PLAN_*).

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    name = db.Column(db.String(100), nullable=False)
    serial_number = db.Column(db.String(32), nullable=True)  # LEGACY: patrol_plan.serial_number
    route_id = db.Column(db.Integer, db.ForeignKey('patrol_routes.id', ondelete='CASCADE'), nullable=False)

    member_ids = db.Column(db.JSON, nullable=True)  # [personnel_id, ...]

    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    time_start = db.Column(db.String(5), nullable=False)  # "08:00" — legacy hours_start
    time_end = db.Column(db.String(5), nullable=False)    # "17:00" — legacy hours_end
    schedule = db.Column(db.String(20), nullable=False, default='daily')  # daily / weekly — legacy cycle_type
    week_days = db.Column(db.JSON, nullable=True)  # [1,3,5] for weekly mode — legacy cycle

    # Legacy: 0=未开始 1=进行中 2=已完成 3=已取消
    # New: pending / running / completed / cancelled
    status = db.Column(db.String(20), default='pending', nullable=False)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    route = db.relationship('PatrolRoute')

    @property
    def resolved_members(self):
        from app.models.personnel import Personnel
        ids = self.member_ids or []
        if not ids:
            return []
        return Personnel.query.filter(Personnel.id.in_(ids)).filter(Personnel.deleted_at.is_(None)).all()

    def to_dict(self):
        members = self.resolved_members
        return {
            'id': self.id,
            'name': self.name,
            'serial_number': self.serial_number,
            'route_id': self.route_id,
            'route_name': self.route.name if self.route else None,
            'member_ids': self.member_ids or [],
            'member_names': [p.name for p in members],
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'time_start': self.time_start,
            'time_end': self.time_end,
            'schedule': self.schedule,
            'week_days': self.week_days,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class PatrolTask(db.Model):
    __tablename__ = 'patrol_tasks'

    # Legacy alignment: see docs/migration/netflex30-patrol.md (patrol_task).
    # Status enum: pending/running/completed/cancelled/overdue
    # (legacy 0/1/2/3/4 via LEGACY_PATROL_TASK_STATUS_MAP).

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id', ondelete='SET NULL'))
    serial_number = db.Column(db.String(32), nullable=True)  # LEGACY
    plan_id = db.Column(db.Integer, db.ForeignKey('patrol_plans.id', ondelete='SET NULL'), nullable=True)
    name = db.Column(db.String(200), nullable=False)
    route_id = db.Column(db.Integer, db.ForeignKey('patrol_routes.id', ondelete='CASCADE'), nullable=False)

    member_ids = db.Column(db.JSON, nullable=True)  # [personnel_id, ...] — inherited from plan

    task_date = db.Column(db.Date, nullable=False)
    time_start = db.Column(db.String(5), nullable=False)
    time_end = db.Column(db.String(5), nullable=False)

    status = db.Column(db.String(20), default='pending', nullable=False)
    # pending / running / completed / cancelled / overdue

    completion_pct = db.Column(db.Numeric(5, 2), nullable=True)  # 0-100, LEGACY schedule
    execution_time = db.Column(db.Integer, nullable=True)        # seconds, LEGACY execution_time
    started_at = db.Column(db.DateTime, nullable=True)
    finished_at = db.Column(db.DateTime, nullable=True)
    is_notified = db.Column(db.Boolean, default=False, nullable=False)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    route = db.relationship('PatrolRoute')
    checkins = db.relationship('PatrolCheckin', backref='task', cascade='all, delete-orphan',
                               order_by='PatrolCheckin.checkin_at')

    @property
    def resolved_members(self):
        from app.models.personnel import Personnel
        ids = self.member_ids or []
        if not ids:
            return []
        return Personnel.query.filter(Personnel.id.in_(ids)).filter(Personnel.deleted_at.is_(None)).all()

    def to_dict(self, include_checkins=False):
        members = self.resolved_members
        d = {
            'id': self.id,
            'serial_number': self.serial_number,
            'plan_id': self.plan_id,
            'name': self.name,
            'route_id': self.route_id,
            'route_name': self.route.name if self.route else None,
            'member_ids': self.member_ids or [],
            'member_names': [p.name for p in members],
            'task_date': self.task_date.isoformat(),
            'time_start': self.time_start,
            'time_end': self.time_end,
            'status': self.status,
            'completion_pct': float(self.completion_pct) if self.completion_pct is not None else None,
            'execution_time': self.execution_time,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'finished_at': self.finished_at.isoformat() if self.finished_at else None,
            'is_notified': self.is_notified,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_checkins:
            d['checkins'] = [c.to_dict() for c in self.checkins]
        return d


class PatrolCheckin(db.Model):
    __tablename__ = 'patrol_checkins'

    # Legacy alignment: old `patrol_task_log`. One row per event on a task.
    # `event_type` distinguishes start / checkpoint / exception / finish
    # (legacy tinyint 1/2/3/4 via LEGACY_PATROL_EVENT_TYPE_MAP).

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('patrol_tasks.id', ondelete='SET NULL'), nullable=True)
    checkpoint_id = db.Column(db.Integer, db.ForeignKey('patrol_checkpoints.id', ondelete='SET NULL'))
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='SET NULL'))
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))
    checkin_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    position_lng = db.Column(db.Float)
    position_lat = db.Column(db.Float)
    source = db.Column(db.String(20), default='manual')  # bluetooth / manual

    # New columns (patrol_task_log alignment)
    event_type = db.Column(db.String(20), default='checkpoint', nullable=False)
    # start / checkpoint / exception / finish
    is_success = db.Column(db.Boolean, default=True, nullable=False)  # LEGACY is_checkin
    exception_id = db.Column(db.Integer, db.ForeignKey('patrol_exceptions.id', ondelete='SET NULL'), nullable=True)

    checkpoint = db.relationship('PatrolCheckpoint')
    personnel_ref = db.relationship('Personnel')
    exception = db.relationship('PatrolException', foreign_keys=[exception_id])

    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'event_type': self.event_type,
            'checkpoint_id': self.checkpoint_id,
            'checkpoint_name': self.checkpoint.name if self.checkpoint else None,
            'personnel_id': self.personnel_id,
            'device_id': self.device_id,
            'checkin_at': self.checkin_at.isoformat() if self.checkin_at else None,
            'pos': [self.position_lng, self.position_lat] if self.position_lng else None,
            'source': self.source,
            'is_success': self.is_success,
            'exception_id': self.exception_id,
        }


class PatrolException(db.Model):
    __tablename__ = 'patrol_exceptions'

    # Legacy alignment: old `patrol_exception_report`.
    # See docs/migration/netflex30-patrol.md for field-by-field mapping and
    # app/migration/legacy_maps.py for exception_type / status enums.

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('patrol_tasks.id', ondelete='SET NULL'), nullable=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='SET NULL'), nullable=True)

    exception_type = db.Column(db.String(40), nullable=False, default='other')
    # device_fault / access_control / safety_hazard / suspicious_*
    # / other (legacy 1-9 via LEGACY_PATROL_EXCEPTION_TYPE_MAP)

    location_desc = db.Column(db.String(200), nullable=True)
    photos = db.Column(db.JSON, nullable=True)  # list of uploaded file paths
    remark = db.Column(db.Text, nullable=True)

    # pending / resolved (legacy 0/1)
    status = db.Column(db.String(20), nullable=False, default='pending')

    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'), nullable=True)
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'), nullable=True)
    position_lng = db.Column(db.Float, nullable=True)
    position_lat = db.Column(db.Float, nullable=True)

    resolved_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    resolved_at = db.Column(db.DateTime, nullable=True)
    resolution_note = db.Column(db.Text, nullable=True)

    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)

    task = db.relationship('PatrolTask', foreign_keys=[task_id])
    reporter = db.relationship('Personnel', foreign_keys=[reporter_id])

    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'task_name': self.task.name if self.task else None,
            'reporter_id': self.reporter_id,
            'reporter_name': self.reporter.name if self.reporter else None,
            'exception_type': self.exception_type,
            'location_desc': self.location_desc,
            'photos': self.photos or [],
            'remark': self.remark,
            'status': self.status,
            'area_id': self.area_id,
            'floor_id': self.floor_id,
            'pos': [self.position_lng, self.position_lat] if self.position_lng else None,
            'resolved_by': self.resolved_by,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'resolution_note': self.resolution_note,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }
