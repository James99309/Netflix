"""fingerprint_knn 本轮只留槽位: is_available 恒 False, locate 恒 None — Spec C §9."""
from datetime import datetime, timezone
from app.positioning.engine.strategies.fingerprint_knn import FingerprintKnnV1
from app.positioning.engine.observation import PositionObservation, BeaconObservation


def test_is_available_always_false():
    obs = PositionObservation(device_id=1, device_code='T', ts=datetime.now(timezone.utc),
                              beacons=[BeaconObservation(major=1, minor=1, rssi=-60)])
    assert FingerprintKnnV1().is_available(obs) is False


def test_locate_returns_none():
    obs = PositionObservation(device_id=1, device_code='T', ts=datetime.now(timezone.utc), beacons=[])
    assert FingerprintKnnV1().locate(obs) is None
