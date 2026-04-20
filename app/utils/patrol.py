from datetime import datetime, timezone, date as date_type, time as time_type
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models.patrol import PatrolPlan, PatrolTask


def ensure_daily_tasks(target_date):
    """Lazy-generate patrol tasks from running plans for the given date."""
    if isinstance(target_date, str):
        target_date = date_type.fromisoformat(target_date)

    plans = PatrolPlan.query.filter(
        PatrolPlan.status == 'running',
        PatrolPlan.start_date <= target_date,
        PatrolPlan.end_date >= target_date,
        PatrolPlan.deleted_at.is_(None),
    ).all()

    created = []
    for plan in plans:
        if plan.schedule == 'weekly' and plan.week_days:
            if target_date.isoweekday() not in plan.week_days:
                continue

        existing = PatrolTask.query.filter_by(
            plan_id=plan.id, task_date=target_date
        ).first()
        if existing:
            continue

        member_ids = plan.member_ids or []
        task = PatrolTask(
            plan_id=plan.id,
            name=f"【计划】{target_date.isoformat()} {plan.name}",
            route_id=plan.route_id,
            member_ids=member_ids,
            task_date=target_date,
            time_start=plan.time_start,
            time_end=plan.time_end,
            status='pending',
            project_id=plan.project_id,
        )
        db.session.add(task)
        try:
            db.session.commit()
            created.append(task)
        except IntegrityError:
            # Concurrent request already inserted (uq_patrol_tasks_plan_date)
            db.session.rollback()

    return created


def update_overdue_tasks(target_date):
    """Lazy-mark overdue tasks."""
    if isinstance(target_date, str):
        target_date = date_type.fromisoformat(target_date)

    now = datetime.now(timezone.utc)
    tasks = PatrolTask.query.filter(
        PatrolTask.task_date <= target_date,
        PatrolTask.status.in_(['pending', 'running']),
    ).all()

    changed = False
    for task in tasks:
        h, m = map(int, task.time_end.split(':'))
        task_end = datetime.combine(task.task_date, time_type(h, m), tzinfo=timezone.utc)
        if now > task_end:
            task.status = 'overdue'
            changed = True

    if changed:
        db.session.commit()
