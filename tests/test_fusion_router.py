"""路由阶梯: fingerprint→trilateration→nearest→gps→static, None 正确回退 — Spec C §3."""
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
from app.positioning.engine.pipeline import PositioningEngine
from app.positioning.engine.observation import PositionObservation, BeaconObservation


def _multi_obs():
    return PositionObservation(device_id=1, device_code='T', ts=datetime.now(timezone.utc),
        beacons=[BeaconObservation(major=200, minor=i, rssi=-60) for i in (1, 2, 3)])


def test_trilateration_used_when_returns_position():
    eng = PositioningEngine()
    sentinel = MagicMock(name='tri_pos')
    with patch.object(eng.trilateration, 'locate', return_value=sentinel) as tri, \
         patch.object(eng.nearest_beacon, 'locate') as nb:
        out = eng.locate(_multi_obs(), MagicMock(positioning_capability='multi_beacon_rssi'))
        assert out is sentinel
        tri.assert_called_once()
        nb.assert_not_called()


def test_falls_back_to_nearest_when_trilateration_none():
    eng = PositioningEngine()
    nb_pos = MagicMock(name='nb_pos')
    with patch.object(eng.trilateration, 'locate', return_value=None) as tri, \
         patch.object(eng.nearest_beacon, 'locate', return_value=nb_pos) as nb:
        out = eng.locate(_multi_obs(), MagicMock(positioning_capability='multi_beacon_rssi'))
        assert out is nb_pos
        tri.assert_called_once()
        nb.assert_called_once()


def test_fingerprint_skipped_when_unavailable():
    eng = PositioningEngine()
    with patch.object(eng.fingerprint, 'is_available', return_value=False) as fa, \
         patch.object(eng.trilateration, 'locate', return_value=MagicMock()):
        eng.locate(_multi_obs(), MagicMock(positioning_capability='multi_beacon_rssi'))
        fa.assert_called_once()
