# Patrol System (人员巡更) Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add patrol management (route planning, patrol plans, task execution, check-in tracking) to the Netflex single-file Flask backend.

**Architecture:** 6 new SQLAlchemy models + 1 binding model added to `app.py`. All routes under `/api/patrol/*` and `/api/device-bindings`. Patrol tasks are lazily generated from plans on query. Check-in API accepts data from bluetooth/manual sources, auto-matches tasks via device binding lookup.

**Tech Stack:** Flask, SQLAlchemy, PostgreSQL (existing stack, no new dependencies)

---

## Context for Implementer

- **Single-file app**: All models and routes live in `app.py` (~763 lines currently)
- **Existing models**: Area, Floor, Personnel, Device, ProductType — do NOT modify these
- **Pattern**: Each model has `to_dict()`, routes use `get_or_404`, JSON request/response
- **Auto-migrate**: `create_app()` has inline migration logic for new tables/columns
- **No test framework exists** — this project uses manual API testing, skip TDD steps
- **No auth** — no login system, all endpoints are open

---

### Task 1: DeviceBinding Model + API

**Files:**
- Modify: `app.py` — add model after ProductType class (~line 154), add routes, add auto-migrate

**Step 1: Add DeviceBinding model**

Add after the `Device` model (after line 197):

```python
class DeviceBinding(db.Model):
    __tablename__ = 'device_bindings'

    id = db.Column(db.Integer, primary_key=True)
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='CASCADE'), nullable=False)
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='CASCADE'), nullable=False)
    bound_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    unbound_at = db.Column(db.DateTime, nullable=True)

    personnel = db.relationship('Personnel', backref='device_bindings')
    device = db.relationship('Device', backref='device_bindings')

    def to_dict(self):
        d = {
            'id': self.id,
            'personnel_id': self.personnel_id,
            'device_id': self.device_id,
            'bound_at': self.bound_at.isoformat() if self.bound_at else None,
            'unbound_at': self.unbound_at.isoformat() if self.unbound_at else None,
        }
        if self.personnel:
            d['personnel_name'] = self.personnel.name
            d['personnel_department'] = self.personnel.department
        if self.device:
            d['device_name'] = self.device.name
            d['device_sn'] = self.device.name  # device.name is used as SN identifier
        return d
```

**Step 2: Add auto-migrate in create_app()**

Add after the existing devices migration block (after line 229):

```python
if not insp.has_table('device_bindings'):
    DeviceBinding.__table__.create(db.engine)
```

**Step 3: Add DeviceBinding routes**

Add inside `register_routes(app)`, after the Product Types section:

```python
# ── Device Bindings ───────────────────────────────────────────

@app.route('/api/device-bindings', methods=['GET'])
def list_device_bindings():
    q = DeviceBinding.query.filter(DeviceBinding.unbound_at.is_(None))
    if request.args.get('personnel_id'):
        q = q.filter_by(personnel_id=int(request.args['personnel_id']))
    if request.args.get('device_id'):
        q = q.filter_by(device_id=int(request.args['device_id']))
    return jsonify([b.to_dict() for b in q.order_by(DeviceBinding.bound_at.desc()).all()])

@app.route('/api/device-bindings', methods=['POST'])
def create_device_binding():
    data = request.get_json()
    personnel_id = data['personnel_id']
    device_id = data['device_id']

    # Check if device is already bound
    existing = DeviceBinding.query.filter_by(
        device_id=device_id, unbound_at=None
    ).first()
    if existing:
        return jsonify({'error': 'Device already bound', 'binding_id': existing.id}), 409

    binding = DeviceBinding(
        personnel_id=personnel_id,
        device_id=device_id,
    )
    db.session.add(binding)
    db.session.commit()
    return jsonify(binding.to_dict()), 201

@app.route('/api/device-bindings/<int:bid>', methods=['PUT'])
def update_device_binding(bid):
    binding = DeviceBinding.query.get_or_404(bid)
    data = request.get_json()
    if 'personnel_id' in data:
        binding.personnel_id = data['personnel_id']
    if 'device_id' in data:
        binding.device_id = data['device_id']
    db.session.commit()
    return jsonify(binding.to_dict())

@app.route('/api/device-bindings/<int:bid>/unbind', methods=['POST'])
def unbind_device(bid):
    binding = DeviceBinding.query.get_or_404(bid)
    binding.unbound_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(binding.to_dict())
```

**Step 4: Verify**

```bash
cd /Users/nijie/Documents/Netflex && source venv/bin/activate && flask init-db
```

Then test:
```bash
curl -s http://localhost:5001/api/device-bindings | python3 -m json.tool
```

**Step 5: Commit**

```bash
git add app.py
git commit -m "feat: add DeviceBinding model and API"
```

---

### Task 2: PatrolCheckpoint Model + API

**Files:**
- Modify: `app.py` — add model after DeviceBinding, add routes, add auto-migrate

**Step 1: Add PatrolCheckpoint model**

Add after DeviceBinding model:

```python
class PatrolCheckpoint(db.Model):
    __tablename__ = 'patrol_checkpoints'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(20), nullable=False, default='outdoor')  # outdoor / indoor
    position_lng = db.Column(db.Float)
    position_lat = db.Column(db.Float)
    area_id = db.Column(db.Integer, db.ForeignKey('areas.id', ondelete='SET NULL'))
    floor_id = db.Column(db.Integer, db.ForeignKey('floors.id', ondelete='SET NULL'))
    indoor_pos_x = db.Column(db.Float)
    indoor_pos_y = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        d = {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'pos': [self.position_lng, self.position_lat] if self.position_lng else None,
            'area_id': self.area_id,
            'floor_id': self.floor_id,
        }
        if self.indoor_pos_x is not None:
            d['indoorPos'] = [self.indoor_pos_x, self.indoor_pos_y]
        return d
```

**Step 2: Add auto-migrate**

```python
if not insp.has_table('patrol_checkpoints'):
    PatrolCheckpoint.__table__.create(db.engine)
```

**Step 3: Add routes**

```python
# ── Patrol Checkpoints ────────────────────────────────────────

@app.route('/api/patrol/checkpoints', methods=['GET'])
def list_patrol_checkpoints():
    q = PatrolCheckpoint.query
    if request.args.get('area_id'):
        q = q.filter_by(area_id=int(request.args['area_id']))
    if request.args.get('floor_id'):
        q = q.filter_by(floor_id=int(request.args['floor_id']))
    if request.args.get('type'):
        q = q.filter_by(type=request.args['type'])
    return jsonify([c.to_dict() for c in q.order_by(PatrolCheckpoint.id).all()])

@app.route('/api/patrol/checkpoints', methods=['POST'])
def create_patrol_checkpoint():
    data = request.get_json()
    pos = data.get('pos', [None, None])
    indoor = data.get('indoorPos')
    cp = PatrolCheckpoint(
        name=data['name'],
        type=data.get('type', 'outdoor'),
        position_lng=pos[0], position_lat=pos[1],
        area_id=data.get('area_id'),
        floor_id=data.get('floor_id'),
        indoor_pos_x=indoor[0] if indoor else None,
        indoor_pos_y=indoor[1] if indoor else None,
    )
    db.session.add(cp)
    db.session.commit()
    return jsonify(cp.to_dict()), 201

@app.route('/api/patrol/checkpoints/<int:cid>', methods=['PUT'])
def update_patrol_checkpoint(cid):
    cp = PatrolCheckpoint.query.get_or_404(cid)
    data = request.get_json()
    for key in ('name', 'type'):
        if key in data:
            setattr(cp, key, data[key])
    if 'pos' in data:
        cp.position_lng, cp.position_lat = data['pos']
    if 'area_id' in data:
        cp.area_id = data['area_id']
    if 'floor_id' in data:
        cp.floor_id = data['floor_id']
    if 'indoorPos' in data:
        ip = data['indoorPos']
        cp.indoor_pos_x = ip[0] if ip else None
        cp.indoor_pos_y = ip[1] if ip else None
    db.session.commit()
    return jsonify(cp.to_dict())

@app.route('/api/patrol/checkpoints/<int:cid>', methods=['DELETE'])
def delete_patrol_checkpoint(cid):
    cp = PatrolCheckpoint.query.get_or_404(cid)
    db.session.delete(cp)
    db.session.commit()
    return jsonify({'ok': True})
```

**Step 4: Commit**

```bash
git add app.py
git commit -m "feat: add PatrolCheckpoint model and API"
```

---

### Task 3: PatrolRoute + PatrolRoutePoint Models + API

**Files:**
- Modify: `app.py`

**Step 1: Add models**

```python
class PatrolRoute(db.Model):
    __tablename__ = 'patrol_routes'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    mode = db.Column(db.String(20), nullable=False, default='seq')  # seq / random
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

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
                    d['checkpoints'].append(cpd)
        return d


class PatrolRoutePoint(db.Model):
    __tablename__ = 'patrol_route_points'

    id = db.Column(db.Integer, primary_key=True)
    route_id = db.Column(db.Integer, db.ForeignKey('patrol_routes.id', ondelete='CASCADE'), nullable=False)
    checkpoint_id = db.Column(db.Integer, db.ForeignKey('patrol_checkpoints.id', ondelete='CASCADE'), nullable=False)
    seq_order = db.Column(db.Integer, nullable=False, default=0)
```

**Step 2: Add auto-migrate**

```python
if not insp.has_table('patrol_routes'):
    PatrolRoute.__table__.create(db.engine)
if not insp.has_table('patrol_route_points'):
    PatrolRoutePoint.__table__.create(db.engine)
```

**Step 3: Add routes**

```python
# ── Patrol Routes ─────────────────────────────────────────────

@app.route('/api/patrol/routes', methods=['GET'])
def list_patrol_routes():
    routes = PatrolRoute.query.order_by(PatrolRoute.id.desc()).all()
    return jsonify([r.to_dict() for r in routes])

@app.route('/api/patrol/routes', methods=['POST'])
def create_patrol_route():
    data = request.get_json()
    route = PatrolRoute(
        name=data['name'],
        mode=data.get('mode', 'seq'),
    )
    db.session.add(route)
    db.session.flush()

    for i, cp in enumerate(data.get('checkpoints', [])):
        checkpoint_id = cp if isinstance(cp, int) else cp['id']
        rp = PatrolRoutePoint(
            route_id=route.id,
            checkpoint_id=checkpoint_id,
            seq_order=cp.get('seq_order', i) if isinstance(cp, dict) else i,
        )
        db.session.add(rp)

    db.session.commit()
    return jsonify(route.to_dict(include_points=True)), 201

@app.route('/api/patrol/routes/<int:rid>', methods=['GET'])
def get_patrol_route(rid):
    route = PatrolRoute.query.get_or_404(rid)
    return jsonify(route.to_dict(include_points=True))

@app.route('/api/patrol/routes/<int:rid>', methods=['PUT'])
def update_patrol_route(rid):
    route = PatrolRoute.query.get_or_404(rid)
    data = request.get_json()

    if 'name' in data:
        route.name = data['name']
    if 'mode' in data:
        route.mode = data['mode']

    if 'checkpoints' in data:
        # Replace all route points
        PatrolRoutePoint.query.filter_by(route_id=route.id).delete()
        for i, cp in enumerate(data['checkpoints']):
            checkpoint_id = cp if isinstance(cp, int) else cp['id']
            rp = PatrolRoutePoint(
                route_id=route.id,
                checkpoint_id=checkpoint_id,
                seq_order=cp.get('seq_order', i) if isinstance(cp, dict) else i,
            )
            db.session.add(rp)

    db.session.commit()
    return jsonify(route.to_dict(include_points=True))

@app.route('/api/patrol/routes/<int:rid>', methods=['DELETE'])
def delete_patrol_route(rid):
    route = PatrolRoute.query.get_or_404(rid)
    db.session.delete(route)
    db.session.commit()
    return jsonify({'ok': True})
```

**Step 4: Commit**

```bash
git add app.py
git commit -m "feat: add PatrolRoute and PatrolRoutePoint models and API"
```

---

### Task 4: PatrolPlan Model + API

**Files:**
- Modify: `app.py`

**Step 1: Add model**

```python
class PatrolPlan(db.Model):
    __tablename__ = 'patrol_plans'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    route_id = db.Column(db.Integer, db.ForeignKey('patrol_routes.id', ondelete='CASCADE'), nullable=False)
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='CASCADE'), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    time_start = db.Column(db.String(5), nullable=False)  # "08:00"
    time_end = db.Column(db.String(5), nullable=False)    # "17:00"
    schedule = db.Column(db.String(20), nullable=False, default='daily')  # daily / weekly
    week_days = db.Column(db.JSON, nullable=True)  # [1,3,5] for weekly mode (1=Mon)
    status = db.Column(db.String(20), default='active')  # active / done
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    route = db.relationship('PatrolRoute')
    personnel = db.relationship('Personnel')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'route_id': self.route_id,
            'route_name': self.route.name if self.route else None,
            'personnel_id': self.personnel_id,
            'personnel_name': self.personnel.name if self.personnel else None,
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'time_start': self.time_start,
            'time_end': self.time_end,
            'schedule': self.schedule,
            'week_days': self.week_days,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
```

**Step 2: Add auto-migrate**

```python
if not insp.has_table('patrol_plans'):
    PatrolPlan.__table__.create(db.engine)
```

**Step 3: Add routes**

```python
# ── Patrol Plans ──────────────────────────────────────────────

@app.route('/api/patrol/plans', methods=['GET'])
def list_patrol_plans():
    q = PatrolPlan.query
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])
    return jsonify([p.to_dict() for p in q.order_by(PatrolPlan.id.desc()).all()])

@app.route('/api/patrol/plans', methods=['POST'])
def create_patrol_plan():
    from datetime import date as date_type
    data = request.get_json()
    plan = PatrolPlan(
        name=data['name'],
        route_id=data['route_id'],
        personnel_id=data['personnel_id'],
        start_date=date_type.fromisoformat(data['start_date']),
        end_date=date_type.fromisoformat(data['end_date']),
        time_start=data['time_start'],
        time_end=data['time_end'],
        schedule=data.get('schedule', 'daily'),
        week_days=data.get('week_days'),
    )
    db.session.add(plan)
    db.session.commit()
    return jsonify(plan.to_dict()), 201

@app.route('/api/patrol/plans/<int:pid>', methods=['PUT'])
def update_patrol_plan(pid):
    from datetime import date as date_type
    plan = PatrolPlan.query.get_or_404(pid)
    data = request.get_json()
    for key in ('name', 'route_id', 'personnel_id', 'time_start', 'time_end', 'schedule', 'week_days', 'status'):
        if key in data:
            setattr(plan, key, data[key])
    if 'start_date' in data:
        plan.start_date = date_type.fromisoformat(data['start_date'])
    if 'end_date' in data:
        plan.end_date = date_type.fromisoformat(data['end_date'])
    db.session.commit()
    return jsonify(plan.to_dict())

@app.route('/api/patrol/plans/<int:pid>', methods=['DELETE'])
def delete_patrol_plan(pid):
    plan = PatrolPlan.query.get_or_404(pid)
    db.session.delete(plan)
    db.session.commit()
    return jsonify({'ok': True})
```

**Step 4: Commit**

```bash
git add app.py
git commit -m "feat: add PatrolPlan model and API"
```

---

### Task 5: PatrolTask + PatrolCheckin Models + Lazy Generation + Task API

**Files:**
- Modify: `app.py`

**Step 1: Add models**

```python
class PatrolTask(db.Model):
    __tablename__ = 'patrol_tasks'

    id = db.Column(db.Integer, primary_key=True)
    plan_id = db.Column(db.Integer, db.ForeignKey('patrol_plans.id', ondelete='SET NULL'), nullable=True)
    name = db.Column(db.String(200), nullable=False)
    route_id = db.Column(db.Integer, db.ForeignKey('patrol_routes.id', ondelete='CASCADE'), nullable=False)
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='CASCADE'), nullable=False)
    task_date = db.Column(db.Date, nullable=False)
    time_start = db.Column(db.String(5), nullable=False)
    time_end = db.Column(db.String(5), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending / in_progress / done / overdue
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    route = db.relationship('PatrolRoute')
    personnel = db.relationship('Personnel')
    checkins = db.relationship('PatrolCheckin', backref='task', cascade='all, delete-orphan',
                               order_by='PatrolCheckin.checkin_at')

    def to_dict(self, include_checkins=False):
        d = {
            'id': self.id,
            'plan_id': self.plan_id,
            'name': self.name,
            'route_id': self.route_id,
            'route_name': self.route.name if self.route else None,
            'personnel_id': self.personnel_id,
            'personnel_name': self.personnel.name if self.personnel else None,
            'personnel_department': self.personnel.department if self.personnel else None,
            'task_date': self.task_date.isoformat(),
            'time_start': self.time_start,
            'time_end': self.time_end,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_checkins:
            d['checkins'] = [c.to_dict() for c in self.checkins]
        return d


class PatrolCheckin(db.Model):
    __tablename__ = 'patrol_checkins'

    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('patrol_tasks.id', ondelete='SET NULL'), nullable=True)
    checkpoint_id = db.Column(db.Integer, db.ForeignKey('patrol_checkpoints.id', ondelete='SET NULL'))
    personnel_id = db.Column(db.Integer, db.ForeignKey('personnel.id', ondelete='SET NULL'))
    device_id = db.Column(db.Integer, db.ForeignKey('devices.id', ondelete='SET NULL'))
    checkin_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    position_lng = db.Column(db.Float)
    position_lat = db.Column(db.Float)
    source = db.Column(db.String(20), default='manual')  # bluetooth / manual

    checkpoint = db.relationship('PatrolCheckpoint')
    personnel_ref = db.relationship('Personnel')

    def to_dict(self):
        return {
            'id': self.id,
            'task_id': self.task_id,
            'checkpoint_id': self.checkpoint_id,
            'checkpoint_name': self.checkpoint.name if self.checkpoint else None,
            'personnel_id': self.personnel_id,
            'device_id': self.device_id,
            'checkin_at': self.checkin_at.isoformat() if self.checkin_at else None,
            'pos': [self.position_lng, self.position_lat] if self.position_lng else None,
            'source': self.source,
        }
```

**Step 2: Add auto-migrate**

```python
if not insp.has_table('patrol_tasks'):
    PatrolTask.__table__.create(db.engine)
if not insp.has_table('patrol_checkins'):
    PatrolCheckin.__table__.create(db.engine)
```

**Step 3: Add lazy generation helper**

Add as a standalone function (not inside register_routes):

```python
def _ensure_daily_tasks(target_date):
    """Lazy-generate patrol tasks from active plans for the given date."""
    from datetime import date as date_type
    if isinstance(target_date, str):
        target_date = date_type.fromisoformat(target_date)

    plans = PatrolPlan.query.filter(
        PatrolPlan.status == 'active',
        PatrolPlan.start_date <= target_date,
        PatrolPlan.end_date >= target_date,
    ).all()

    created = []
    for plan in plans:
        # Check schedule: daily always matches; weekly checks day of week
        if plan.schedule == 'weekly' and plan.week_days:
            # isoweekday(): Monday=1 ... Sunday=7
            if target_date.isoweekday() not in plan.week_days:
                continue

        # Check if task already exists for this plan + date
        existing = PatrolTask.query.filter_by(
            plan_id=plan.id, task_date=target_date
        ).first()
        if existing:
            continue

        task = PatrolTask(
            plan_id=plan.id,
            name=f"【计划】{target_date.isoformat()} {plan.name}",
            route_id=plan.route_id,
            personnel_id=plan.personnel_id,
            task_date=target_date,
            time_start=plan.time_start,
            time_end=plan.time_end,
            status='pending',
        )
        db.session.add(task)
        created.append(task)

    if created:
        db.session.commit()
    return created


def _update_overdue_tasks(target_date):
    """Lazy-mark overdue tasks."""
    now = datetime.now(timezone.utc)
    tasks = PatrolTask.query.filter(
        PatrolTask.task_date <= target_date,
        PatrolTask.status.in_(['pending', 'in_progress']),
    ).all()

    for task in tasks:
        # Parse time_end to compare
        h, m = map(int, task.time_end.split(':'))
        from datetime import time as time_type
        task_end = datetime.combine(task.task_date, time_type(h, m), tzinfo=timezone.utc)
        if now > task_end:
            task.status = 'overdue'

    db.session.commit()
```

**Step 4: Add task routes**

```python
# ── Patrol Tasks ──────────────────────────────────────────────

@app.route('/api/patrol/tasks', methods=['GET'])
def list_patrol_tasks():
    from datetime import date as date_type
    target_date = request.args.get('date')
    if target_date:
        target_date = date_type.fromisoformat(target_date)
    else:
        target_date = date_type.today()

    # Lazy generate and update overdue
    _ensure_daily_tasks(target_date)
    _update_overdue_tasks(target_date)

    q = PatrolTask.query.filter_by(task_date=target_date)
    if request.args.get('personnel_id'):
        q = q.filter_by(personnel_id=int(request.args['personnel_id']))
    if request.args.get('status'):
        q = q.filter_by(status=request.args['status'])

    return jsonify([t.to_dict() for t in q.order_by(PatrolTask.id.desc()).all()])

@app.route('/api/patrol/tasks', methods=['POST'])
def create_patrol_task():
    """Create ad-hoc (temporary) patrol task."""
    from datetime import date as date_type
    data = request.get_json()
    task = PatrolTask(
        plan_id=None,
        name=data['name'],
        route_id=data['route_id'],
        personnel_id=data['personnel_id'],
        task_date=date_type.fromisoformat(data['task_date']) if 'task_date' in data else date_type.today(),
        time_start=data['time_start'],
        time_end=data['time_end'],
        status='pending',
    )
    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), 201

@app.route('/api/patrol/tasks/<int:tid>', methods=['GET'])
def get_patrol_task(tid):
    task = PatrolTask.query.get_or_404(tid)
    route = PatrolRoute.query.get(task.route_id)

    # Build response with compliance summary
    d = task.to_dict(include_checkins=True)
    if route:
        d['route'] = route.to_dict(include_points=True)

    # Compliance summary
    route_points = PatrolRoutePoint.query.filter_by(
        route_id=task.route_id
    ).order_by(PatrolRoutePoint.seq_order).all()

    total_points = len(route_points)
    checked_ids = set(c.checkpoint_id for c in task.checkins)
    checked_points = len(checked_ids & set(rp.checkpoint_id for rp in route_points))

    summary = {
        'total_points': total_points,
        'checked_points': checked_points,
        'completion_rate': round(checked_points / total_points, 2) if total_points > 0 else 0,
        'status': task.status,
    }

    # Order compliance (only for seq mode)
    if route and route.mode == 'seq':
        actual_order = [c.checkpoint_id for c in task.checkins]
        expected_order = [rp.checkpoint_id for rp in route_points]
        # Check if actual is a prefix-match of expected
        trimmed_expected = expected_order[:len(actual_order)]
        summary['in_order'] = actual_order == trimmed_expected
    else:
        summary['in_order'] = None

    d['summary'] = summary
    return jsonify(d)
```

**Step 5: Commit**

```bash
git add app.py
git commit -m "feat: add PatrolTask, PatrolCheckin models with lazy generation and task API"
```

---

### Task 6: Checkin API + Stats API

**Files:**
- Modify: `app.py`

**Step 1: Add checkin route**

```python
# ── Patrol Checkins ───────────────────────────────────────────

@app.route('/api/patrol/checkins', methods=['POST'])
def create_patrol_checkin():
    data = request.get_json()
    checkpoint_id = data.get('checkpoint_id')
    device_id = data.get('device_id')
    personnel_id = data.get('personnel_id')
    source = data.get('source', 'manual')
    pos = data.get('pos', [None, None])

    # Resolve personnel from device binding if not provided
    if not personnel_id and device_id:
        binding = DeviceBinding.query.filter_by(
            device_id=device_id, unbound_at=None
        ).first()
        if not binding:
            return jsonify({'error': 'Device not bound to any personnel'}), 400
        personnel_id = binding.personnel_id

    if not personnel_id:
        return jsonify({'error': 'personnel_id or device_id required'}), 400

    # Find matching task for today
    from datetime import date as date_type
    today = date_type.today()
    task = None

    candidate_tasks = PatrolTask.query.filter(
        PatrolTask.personnel_id == personnel_id,
        PatrolTask.task_date == today,
        PatrolTask.status.in_(['pending', 'in_progress']),
    ).all()

    for t in candidate_tasks:
        route_cp_ids = [rp.checkpoint_id for rp in
                        PatrolRoutePoint.query.filter_by(route_id=t.route_id).all()]
        if checkpoint_id in route_cp_ids:
            task = t
            break

    checkin = PatrolCheckin(
        task_id=task.id if task else None,
        checkpoint_id=checkpoint_id,
        personnel_id=personnel_id,
        device_id=device_id,
        position_lng=pos[0], position_lat=pos[1],
        source=source,
    )
    db.session.add(checkin)

    # Update task status
    if task:
        route_points = PatrolRoutePoint.query.filter_by(route_id=task.route_id).all()
        expected_cp_ids = set(rp.checkpoint_id for rp in route_points)

        # Include this new checkin
        all_checkins = list(task.checkins) + [checkin]
        checked_cp_ids = set(c.checkpoint_id for c in all_checkins)

        if expected_cp_ids <= checked_cp_ids:
            task.status = 'done'
        else:
            task.status = 'in_progress'

    db.session.commit()
    return jsonify(checkin.to_dict()), 201
```

**Step 2: Add stats route**

```python
# ── Patrol Stats ──────────────────────────────────────────────

@app.route('/api/patrol/stats', methods=['GET'])
def patrol_stats():
    from datetime import date as date_type
    target_date = request.args.get('date')
    if target_date:
        target_date = date_type.fromisoformat(target_date)
    else:
        target_date = date_type.today()

    # Ensure tasks exist for today
    _ensure_daily_tasks(target_date)
    _update_overdue_tasks(target_date)

    # Today's tasks
    today_tasks = PatrolTask.query.filter_by(task_date=target_date).all()

    total = len(today_tasks)
    completed = sum(1 for t in today_tasks if t.status == 'done')
    in_progress = sum(1 for t in today_tasks if t.status == 'in_progress')
    overdue = sum(1 for t in today_tasks if t.status == 'overdue')
    pending = sum(1 for t in today_tasks if t.status == 'pending')

    # Today's checkpoint stats
    today_task_ids = [t.id for t in today_tasks]
    today_checkins = PatrolCheckin.query.filter(
        PatrolCheckin.task_id.in_(today_task_ids)
    ).all() if today_task_ids else []

    total_checkpoints = 0
    for t in today_tasks:
        total_checkpoints += PatrolRoutePoint.query.filter_by(route_id=t.route_id).count()

    checked_checkpoints = len(today_checkins)

    # Cumulative
    cumulative_tasks = PatrolTask.query.count()
    cumulative_checkins = PatrolCheckin.query.count()

    return jsonify({
        'today': {
            'total_tasks': total,
            'completed': completed,
            'in_progress': in_progress,
            'overdue': overdue,
            'pending': pending,
            'total_checkpoints': total_checkpoints,
            'checked_checkpoints': checked_checkpoints,
        },
        'cumulative': {
            'total_tasks': cumulative_tasks,
            'total_checkins': cumulative_checkins,
        },
    })
```

**Step 3: Commit**

```bash
git add app.py
git commit -m "feat: add patrol checkin API and stats endpoint"
```

---

### Task 7: Seed Demo Data

**Files:**
- Modify: `app.py` — extend `_seed_demo_data()` function

**Step 1: Add patrol seed data at end of `_seed_demo_data()`**

Append before the final `db.session.commit()`:

```python
# ── Patrol Demo Data ──
# Checkpoints (outdoor around company area)
cp1 = PatrolCheckpoint(name='东门岗', type='outdoor',
                       position_lng=121.3780, position_lat=31.2790)
cp2 = PatrolCheckpoint(name='北侧通道', type='outdoor',
                       position_lng=121.3775, position_lat=31.2795)
cp3 = PatrolCheckpoint(name='西门岗', type='outdoor',
                       position_lng=121.3770, position_lat=31.2785)
cp4 = PatrolCheckpoint(name='南侧停车场', type='outdoor',
                       position_lng=121.3775, position_lat=31.2778)
cp5 = PatrolCheckpoint(name='2层机房', type='indoor',
                       area_id=a1.id, floor_id=f1.id,
                       indoor_pos_x=60, indoor_pos_y=40)
db.session.add_all([cp1, cp2, cp3, cp4, cp5])
db.session.flush()

# Routes
r1 = PatrolRoute(name='园区外围巡更', mode='seq')
db.session.add(r1)
db.session.flush()
for i, cp in enumerate([cp1, cp2, cp3, cp4]):
    db.session.add(PatrolRoutePoint(route_id=r1.id, checkpoint_id=cp.id, seq_order=i))

r2 = PatrolRoute(name='楼内自由巡更', mode='random')
db.session.add(r2)
db.session.flush()
for i, cp in enumerate([cp5, cp1]):
    db.session.add(PatrolRoutePoint(route_id=r2.id, checkpoint_id=cp.id, seq_order=i))
db.session.flush()

# Device bindings (bind walkie-talkie DJJ12 to 李健)
# DJJ12 is the 5th device added (index 4), grab by name
djj12 = Device.query.filter_by(name='DJJ12').first()
lj = Personnel.query.filter_by(name='李健').first()
if djj12 and lj:
    db.session.add(DeviceBinding(personnel_id=lj.id, device_id=djj12.id))

# Patrol plan
from datetime import date as date_type
plan1 = PatrolPlan(
    name='日常外围巡更',
    route_id=r1.id,
    personnel_id=lj.id if lj else 1,
    start_date=date_type(2026, 3, 1),
    end_date=date_type(2026, 12, 31),
    time_start='08:00',
    time_end='17:00',
    schedule='daily',
)
db.session.add(plan1)
```

**Step 2: Commit**

```bash
git add app.py
git commit -m "feat: add patrol demo seed data"
```

---

### Task 8: Final Verification

**Step 1: Reset and re-seed database**

```bash
cd /Users/nijie/Documents/Netflex && source venv/bin/activate
flask drop-db  # confirm yes
flask init-db
```

**Step 2: Start server and test all endpoints**

```bash
flask run --port 5001
```

Test commands (in another terminal):
```bash
# Checkpoints
curl -s http://localhost:5001/api/patrol/checkpoints | python3 -m json.tool

# Routes
curl -s http://localhost:5001/api/patrol/routes | python3 -m json.tool

# Route detail
curl -s http://localhost:5001/api/patrol/routes/1 | python3 -m json.tool

# Plans
curl -s http://localhost:5001/api/patrol/plans | python3 -m json.tool

# Tasks (triggers lazy generation for today)
curl -s "http://localhost:5001/api/patrol/tasks?date=$(date +%Y-%m-%d)" | python3 -m json.tool

# Stats
curl -s "http://localhost:5001/api/patrol/stats?date=$(date +%Y-%m-%d)" | python3 -m json.tool

# Device bindings
curl -s http://localhost:5001/api/device-bindings | python3 -m json.tool

# Test checkin
curl -s -X POST http://localhost:5001/api/patrol/checkins \
  -H "Content-Type: application/json" \
  -d '{"checkpoint_id": 1, "personnel_id": 1, "source": "manual"}' | python3 -m json.tool

# Check task detail with compliance
curl -s http://localhost:5001/api/patrol/tasks/1 | python3 -m json.tool
```

**Step 3: Final commit**

```bash
git add -A
git commit -m "feat: complete patrol system v1 — routes, plans, tasks, checkins, stats"
```
