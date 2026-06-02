# app/positioning/adapters/talkie_p1.py
"""对讲机 P1 上报 Adapter — talkie_reports payload → PositionObservation."""
import logging
import uuid
from datetime import datetime, timezone

from app.models.device import Device
from app.positioning.engine.observation import (
    PositionObservation, BeaconObservation, GpsObservation, ObservationMeta)
from app.positioning.adapters.base import BaseAdapter

logger = logging.getLogger(__name__)


def _parse_reported_at(value):
    if value is None or value == '':
        return None
    if isinstance(value, (int, float)):
        ts = float(value)
        if ts > 1e12:
            ts /= 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError:
            try:
                ts = float(value)
                if ts > 1e12:
                    ts /= 1000.0
                return datetime.fromtimestamp(ts, tz=timezone.utc)
            except ValueError:
                return None
    return None


class TalkieP1Adapter(BaseAdapter):
    SOURCE_ADAPTER = 'talkie_p1'
    SOURCE_ENDPOINT = '/api/talkie-reports'

    def to_observation(self, payload: dict) -> 'PositionObservation | None':
        device_code = payload.get('device_code')
        if not device_code:
            return None
        device = Device.query.filter_by(device_code=device_code).first()
        if device is None:
            return None

        raw = payload.get('raw') or payload
        beacon_code = raw.get('blueTooth') if isinstance(raw, dict) else None
        beacons = []
        if beacon_code:
            beacons.append(BeaconObservation(beacon_code=beacon_code, rssi=None))

        gps = None
        if payload.get('lng') is not None and payload.get('lat') is not None:
            gps = GpsObservation(lng=payload['lng'], lat=payload['lat'], accuracy_m=None)

        ts = _parse_reported_at(payload.get('reported_at')) or datetime.now(timezone.utc)

        return PositionObservation(
            device_id=device.id, device_code=device_code, ts=ts,
            beacons=beacons, gps=gps, battery=payload.get('battery'),
            meta=ObservationMeta(
                source_adapter=self.SOURCE_ADAPTER, source_endpoint=self.SOURCE_ENDPOINT,
                source_message_id=str(uuid.uuid4()), received_at=datetime.now(timezone.utc)),
            raw=payload)
