# app/positioning/engine/strategies/nearest_beacon_v1.py
"""单点信标 → 设备位置 = 信标静态位置. 适用 PNR2000 raw.blueTooth 单信标. 精度信标级 (5m)."""
import logging
from sqlalchemy import or_

from app.models.device import Device
from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition, IndoorPosition, OutdoorPosition
from app.positioning.engine.strategies.base import BaseStrategy

logger = logging.getLogger(__name__)


class NearestBeaconV1(BaseStrategy):
    SOURCE = 'engine_v1_nearest_beacon'
    DEFAULT_ACCURACY_M = 5.0

    def locate(self, obs: PositionObservation) -> DevicePosition:
        beacon_code = obs.beacons[0].beacon_code
        beacon = Device.query.filter(
            or_(Device.device_code == beacon_code, Device.ble_uuid == beacon_code)
        ).filter(Device.deleted_at.is_(None)).first()

        if beacon is None:
            logger.warning('NearestBeaconV1: beacon code %s not found', beacon_code)
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='unknown', source=self.SOURCE,
                is_stale=False, algo_metadata={'reason': 'beacon_not_found', 'beacon_code': beacon_code})

        has_indoor = (beacon.area_id and beacon.floor_id
                      and beacon.indoor_pos_x is not None and beacon.indoor_pos_y is not None)
        has_outdoor = beacon.position_lng is not None and beacon.position_lat is not None

        if has_indoor:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='indoor', source=self.SOURCE,
                accuracy_m=self.DEFAULT_ACCURACY_M, is_stale=False,
                indoor=IndoorPosition(
                    area_id=beacon.area_id, floor_id=beacon.floor_id,
                    x=beacon.indoor_pos_x, y=beacon.indoor_pos_y,
                    nearest_beacon_id=beacon.id, distance_to_beacon_m=0.0),
                algo_metadata={'beacon_code': beacon_code})

        if has_outdoor:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='outdoor', source=self.SOURCE,
                accuracy_m=self.DEFAULT_ACCURACY_M, is_stale=False,
                outdoor=OutdoorPosition(lng=beacon.position_lng, lat=beacon.position_lat),
                algo_metadata={'beacon_code': beacon_code})

        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='unknown', source=self.SOURCE,
            is_stale=False, algo_metadata={'reason': 'beacon_no_position', 'beacon_id': beacon.id})
