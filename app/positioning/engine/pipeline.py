"""定位中台 Engine — Strategy 路由 + 持久化协调."""
import logging

from app.models.device import Device
from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition
from app.positioning.engine.strategies.nearest_beacon_v1 import NearestBeaconV1
from app.positioning.engine.strategies.gps_passthrough import GpsPassthrough
from app.positioning.engine.strategies.static_from_device_master import StaticFromDeviceMaster
from app.positioning.storage import current_repo, ts_repo

logger = logging.getLogger(__name__)


class PositioningEngine:
    def __init__(self):
        self.nearest_beacon = NearestBeaconV1()
        self.gps_passthrough = GpsPassthrough()
        self.static = StaticFromDeviceMaster()

    def locate(self, obs: PositionObservation, device: Device) -> DevicePosition:
        if obs.has_multi_beacon_with_rssi():
            logger.info('multi_beacon_with_rssi observed but trilateration_v2 not yet (device_id=%s)', obs.device_id)
            return self.nearest_beacon.locate(obs)
        if obs.has_any_beacon():
            return self.nearest_beacon.locate(obs)
        if obs.has_gps():
            return self.gps_passthrough.locate(obs)
        if device.positioning_capability == 'static':
            return self.static.locate(device)
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='unknown', source='unknown', is_stale=True,
            algo_metadata={'reason': 'no_observation_data', 'capability': device.positioning_capability})


_engine = PositioningEngine()


def process(obs: PositionObservation) -> None:
    """对外入口 — 协调器: locate → persist. 每帧包 FrameLog (S5 observability)."""
    from app.positioning.observability import FrameLog
    frame = FrameLog(obs)
    device = Device.query.get(obs.device_id)
    if device is None:
        logger.warning('positioning.process: device_id=%s not found', obs.device_id)
        return
    pos = _engine.locate(obs, device)
    pos.project_id = device.project_id
    current_repo.upsert(pos)
    ts_repo.insert(pos)
    frame.finish(pos)
