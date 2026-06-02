import logging
from app.extensions import db
from app.models import DevicePositionTs
from app.positioning.engine.result import DevicePosition

logger = logging.getLogger(__name__)


def insert(pos: DevicePosition) -> None:
    row = pos.to_db_row()
    try:
        db.session.add(DevicePositionTs(**row))
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        logger.warning('ts_repo.insert failed (device_id=%s, ts=%s): %s', pos.device_id, pos.ts, e)
