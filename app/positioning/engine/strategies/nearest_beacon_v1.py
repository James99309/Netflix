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
        # 取 RSSI 最强信标(无 rssi 视为最弱); 全无 rssi 时退化为第一个
        b = max(obs.beacons, key=lambda x: (x.rssi if x.rssi is not None else -9999))
        beacon = None
        if b.beacon_code:
            beacon = Device.query.filter(
                or_(Device.device_code == b.beacon_code, Device.ble_uuid == b.beacon_code)
            ).filter(Device.deleted_at.is_(None)).first()
        elif b.major is not None and b.minor is not None:
            beacon = Device.query.filter_by(major=b.major, minor=b.minor).filter(
                Device.deleted_at.is_(None)).first()
        ref = b.beacon_code or f"{b.major}:{b.minor}"

        if beacon is None:
            logger.warning('NearestBeaconV1: beacon %s not found', ref)
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='unknown', source=self.SOURCE,
                is_stale=False, algo_metadata={'reason': 'beacon_not_found', 'beacon_ref': ref})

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
                algo_metadata={'beacon_ref': ref, 'beacon_id': beacon.id})

        if has_outdoor:
            return DevicePosition(
                device_id=obs.device_id, ts=obs.ts, mode='outdoor', source=self.SOURCE,
                accuracy_m=self.DEFAULT_ACCURACY_M, is_stale=False,
                outdoor=OutdoorPosition(lng=beacon.position_lng, lat=beacon.position_lat),
                algo_metadata={'beacon_ref': ref, 'beacon_id': beacon.id})

        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='unknown', source=self.SOURCE,
            is_stale=False, algo_metadata={'reason': 'beacon_no_position', 'beacon_id': beacon.id})
