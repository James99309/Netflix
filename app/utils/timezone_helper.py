"""Project-timezone helper (Sprint -1: overview module timezone refactor 2026-05-10).

Principle:
  - DB stores UTC datetime (industry convention, safer for cross-region migration)
  - User-facing layer (API output + UI display + 'today'/'this week' boundaries)
    use project timezone (default: 'Asia/Shanghai')

Why a helper module:
  - Centralize timezone lookup (cached, avoids per-request DB query)
  - Provide today_range_utc so route handlers do not compute boundaries inline
  - Provide format helpers symmetrical to frontend formatProjectTime
  - Provide bucket helpers for stats endpoints (alarms 24h/7d trends)

Usage:
    from app.utils.timezone_helper import project_now, today_range_utc, to_project_tz

    today_start_utc, today_end_utc = today_range_utc()
    rows = Alarm.query.filter(Alarm.created_at >= today_start_utc,
                              Alarm.created_at < today_end_utc).all()

Cache invalidation:
  call clear_project_tz_cache() when admin changes projects.timezone.
"""
from datetime import datetime, date, timezone as _utc_tz, timedelta
from zoneinfo import ZoneInfo
from typing import Tuple, Optional

_TZ_CACHE: Optional[str] = None


def get_project_timezone_name() -> str:
    """Return project timezone name (cached). Fallback: 'Asia/Shanghai'."""
    global _TZ_CACHE
    if _TZ_CACHE is not None:
        return _TZ_CACHE
    try:
        from app.models.org import Project
        p = Project.query.filter(Project.deleted_at.is_(None)).first()
        _TZ_CACHE = (p.timezone if p and p.timezone else 'Asia/Shanghai')
    except Exception:
        _TZ_CACHE = 'Asia/Shanghai'
    return _TZ_CACHE


def clear_project_tz_cache() -> None:
    """Call after admin changes projects.timezone (e.g. PUT /api/project-info)."""
    global _TZ_CACHE
    _TZ_CACHE = None


def project_tz() -> ZoneInfo:
    return ZoneInfo(get_project_timezone_name())


def project_now() -> datetime:
    """Current datetime in project timezone (aware)."""
    return datetime.now(project_tz())


def project_today() -> date:
    """date object for 'today' in project timezone."""
    return project_now().date()


def today_range_utc() -> Tuple[datetime, datetime]:
    """Return (start_utc, end_utc) aware datetimes for 'today' in project timezone."""
    now = project_now()
    start_local = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(_utc_tz.utc), end_local.astimezone(_utc_tz.utc)


def date_range_utc(target_date: date) -> Tuple[datetime, datetime]:
    """Return (start_utc, end_utc) for a specific date in project timezone."""
    tz = project_tz()
    start_local = datetime(target_date.year, target_date.month, target_date.day,
                           0, 0, 0, tzinfo=tz)
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(_utc_tz.utc), end_local.astimezone(_utc_tz.utc)


def days_ago_range_utc(days: int) -> Tuple[datetime, datetime]:
    """Return (start_utc, end_utc) for N days ago from today (project tz)."""
    target = project_today() - timedelta(days=days)
    return date_range_utc(target)


def to_project_tz(dt: datetime) -> datetime:
    """Convert any datetime to project timezone. Naive datetimes assumed UTC."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=_utc_tz.utc)
    return dt.astimezone(project_tz())


def format_project_time(dt: datetime, fmt: str = '%Y-%m-%d %H:%M:%S') -> str:
    """Format datetime in project timezone (mirrors frontend formatProjectTime)."""
    if dt is None:
        return ''
    return to_project_tz(dt).strftime(fmt)


# -- Helpers for naive-UTC datetime in DB <-> project tz buckets --
# Background: many existing tables (alarms, comm_logs, etc.) store created_at
# as naive datetime that represents UTC. After Sprint -1 we still keep DB
# storage UTC, but bucket/grouping logic moves to project timezone.


def utc_naive_to_local_hour_bucket(dt_utc_naive: datetime) -> datetime:
    """DB naive-UTC datetime -> project-tz hour-floor (naive, for bucket math)."""
    if dt_utc_naive is None:
        return None
    aware = dt_utc_naive.replace(tzinfo=_utc_tz.utc).astimezone(project_tz())
    return aware.replace(minute=0, second=0, microsecond=0, tzinfo=None)


def utc_naive_to_local_day_bucket(dt_utc_naive: datetime) -> datetime:
    """DB naive-UTC datetime -> project-tz day-floor (naive, for bucket math)."""
    if dt_utc_naive is None:
        return None
    aware = dt_utc_naive.replace(tzinfo=_utc_tz.utc).astimezone(project_tz())
    return aware.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)


def local_hour_start_now_naive() -> datetime:
    """Current project-tz hour floor (naive, for compare with above bucket result)."""
    return project_now().replace(minute=0, second=0, microsecond=0, tzinfo=None)


def local_day_start_now_naive() -> datetime:
    """Current project-tz day floor (naive)."""
    return project_now().replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=None)


def local_now_to_utc_naive() -> datetime:
    """Current UTC naive datetime (for inserts on naive-UTC columns)."""
    return datetime.now(_utc_tz.utc).replace(tzinfo=None)
