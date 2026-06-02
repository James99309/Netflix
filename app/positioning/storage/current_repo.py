import logging
from sqlalchemy.dialects.postgresql import insert
from app.extensions import db
from app.models import DevicePositionCurrent
from app.positioning.engine.result import DevicePosition

logger = logging.getLogger(__name__)


def upsert(pos: DevicePosition) -> None:
    row = pos.to_db_row()
    row['last_update_at'] = db.func.now()
    row['is_stale'] = False
    stmt = insert(DevicePositionCurrent).values(**row)
    stmt = stmt.on_conflict_do_update(
        index_elements=['device_id'],
        set_={k: v for k, v in row.items() if k != 'device_id'})
    try:
        db.session.execute(stmt)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.warning('current_repo.upsert failed (device_id=%s): %s', pos.device_id, e)
