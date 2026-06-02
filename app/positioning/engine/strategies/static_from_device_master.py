# app/positioning/engine/strategies/static_from_device_master.py
from datetime import datetime, timezone

from app.positioning.engine.result import DevicePosition, IndoorPosition, OutdoorPosition
from app.positioning.engine.strategies.base import BaseStrategy


class StaticFromDeviceMaster(BaseStrategy):
    """静态设备 — 位置取自 devices 主数据 (信标本身/天线/固定设施)."""
    SOURCE = 'static'

    def locate(self, device) -> DevicePosition:
        ts = datetime.now(timezone.utc)
        has_indoor = (device.area_id and device.floor_id
                      and device.indoor_pos_x is not None and device.indoor_pos_y is not None)
        if has_indoor:
            return DevicePosition(
                device_id=device.id, ts=ts, mode='static', source=self.SOURCE,
                accuracy_m=0.0, is_stale=False,
                indoor=IndoorPosition(
                    area_id=device.area_id, floor_id=device.floor_id,
                    x=device.indoor_pos_x, y=device.indoor_pos_y,
                    nearest_beacon_id=device.id, distance_to_beacon_m=0.0))
        if device.position_lng is not None and device.position_lat is not None:
            return DevicePosition(
                device_id=device.id, ts=ts, mode='static', source=self.SOURCE,
                accuracy_m=0.0, is_stale=False,
                outdoor=OutdoorPosition(lng=device.position_lng, lat=device.position_lat))
        return DevicePosition(
            device_id=device.id, ts=ts, mode='unknown', source=self.SOURCE,
            is_stale=True, algo_metadata={'reason': 'static_device_no_master_position'})
