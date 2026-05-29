"""APScheduler job — 每 5 分钟采样一次 area presence."""
import logging
from datetime import datetime, timezone

from app.extensions import db
from app.models import Project, Area, AreaPresenceSnapshot
from app.services.presence_calculator import compute_area_online_counts

logger = logging.getLogger('app.jobs.presence_snapshot')


def _aligned_now() -> datetime:
    """返回当前 UTC 时间, 分钟对齐到最近 5min (向下取整).

    例: 14:23:47 → 14:20:00
    """
    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    return now.replace(minute=(now.minute // 5) * 5)


def _insert_one(project_id: int, area_id, ts: datetime, online_count: int):
    """Insert 一行 snapshot; 同 (project, area, ts) 已存在则跳过."""
    # area_id 可能是 None. PG 中 NULL != NULL, 必须 IS NULL.
    q = AreaPresenceSnapshot.query.filter(
        AreaPresenceSnapshot.project_id == project_id,
        AreaPresenceSnapshot.ts == ts,
    )
    if area_id is None:
        q = q.filter(AreaPresenceSnapshot.area_id.is_(None))
    else:
        q = q.filter(AreaPresenceSnapshot.area_id == area_id)
    if q.first():
        return False
    db.session.add(AreaPresenceSnapshot(
        project_id=project_id, area_id=area_id, ts=ts, online_count=online_count,
    ))
    return True


def job_snapshot_area_presence(app):
    """每 5 分钟跑: 遍历所有未删项目, 对每 area (含 None 室外) 插一条快照."""
    with app.app_context():
        try:
            ts = _aligned_now()
            projects = Project.query.filter(Project.deleted_at.is_(None)).all()
            inserted = 0
            for p in projects:
                counts = compute_area_online_counts(p.id)
                # 必须为每个项目下 area + 室外 都插 (即使 count=0), 保证 sparkline 连续
                area_ids = [None] + [a.id for a in Area.query.filter_by(project_id=p.id).all()]
                for aid in area_ids:
                    if _insert_one(p.id, aid, ts, counts.get(aid, 0)):
                        inserted += 1
            db.session.commit()
            logger.info(
                '[presence] snapshot inserted=%d for %d projects at %s',
                inserted, len(projects), ts.isoformat(),
            )
        except Exception as e:
            logger.exception('[presence] snapshot job failed: %s', e)
            try:
                db.session.rollback()
            except Exception:
                pass
