# app/positioning/engine/strategies/gps_passthrough.py
from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition, OutdoorPosition
from app.positioning.engine.strategies.base import BaseStrategy


class GpsPassthrough(BaseStrategy):
    SOURCE = 'gps_passthrough'

    def locate(self, obs: PositionObservation) -> DevicePosition:
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='outdoor', source=self.SOURCE,
            accuracy_m=obs.gps.accuracy_m, is_stale=False,
            outdoor=OutdoorPosition(lng=obs.gps.lng, lat=obs.gps.lat))
