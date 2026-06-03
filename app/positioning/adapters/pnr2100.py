"""PNR2100 (P2) Adapter — 内部 observe payload → PositionObservation.
北向已归一类型(major/minor/rssi int, captured_at ms, valid bool)."""
import uuid
from datetime import datetime, timezone

from app.models.device import Device
from app.positioning.engine.observation import (
    PositionObservation, BeaconObservation, GpsObservation, ObservationMeta)
from app.positioning.adapters.base import BaseAdapter


def _ms_to_dt(ms):
    if not ms:
        return datetime.now(timezone.utc)
    return datetime.fromtimestamp(float(ms) / 1000.0, tz=timezone.utc)


class PNR2100Adapter(BaseAdapter):
    SOURCE_ADAPTER = 'terminal_p2'
    SOURCE_ENDPOINT = '/internal/positioning/observe'

    def to_observation(self, payload: dict) -> 'PositionObservation | None':
        sn = payload.get('sn')
        device = Device.query.filter_by(sn=sn).filter(Device.deleted_at.is_(None)).first() if sn else None
        if device is None:
            return None

        kind = payload.get('kind')
        beacons, gps = [], None

        if kind == 'bluetooth':
            for b in (payload.get('beacons') or []):
                beacons.append(BeaconObservation(
                    beacon_code=None, major=b.get('major'), minor=b.get('minor'), rssi=b.get('rssi')))
            ts = datetime.now(timezone.utc)
        elif kind == 'gps':
            pts = payload.get('points') or []
            valid = [p for p in pts if p.get('valid')]
            p = (valid or pts or [None])[-1]
            if p:
                gps = GpsObservation(lng=p.get('lng'), lat=p.get('lat'), accuracy_m=p.get('accuracy'))
            ts = _ms_to_dt((p or {}).get('captured_at'))
        else:
            ts = datetime.now(timezone.utc)

        return PositionObservation(
            device_id=device.id, device_code=device.device_code or sn, ts=ts,
            beacons=beacons, gps=gps, battery=None,
            meta=ObservationMeta(
                source_adapter=self.SOURCE_ADAPTER, source_endpoint=self.SOURCE_ENDPOINT,
                source_message_id=str(uuid.uuid4()), received_at=datetime.now(timezone.utc)),
            raw=payload)
