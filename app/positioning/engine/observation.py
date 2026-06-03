# app/positioning/engine/observation.py
"""定位中台输入契约 — Adapter 输出 / Engine 输入 (架构原则 Q1 数据源解耦)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class BeaconObservation:
    beacon_code: str | None = None
    rssi: Optional[int] = None              # dBm, None=单点信标不知强度
    major: Optional[int] = None             # iBeacon major (PNR2100 多信标)
    minor: Optional[int] = None             # iBeacon minor


@dataclass
class GpsObservation:
    lng: float
    lat: float
    accuracy_m: Optional[float] = None


@dataclass
class ObservationMeta:
    source_adapter: str                      # 'talkie_p1' / 'terminal_p2' / ...
    source_endpoint: str
    source_message_id: str
    received_at: datetime


@dataclass
class PositionObservation:
    device_id: int
    device_code: str
    ts: datetime
    beacons: list                            # list[BeaconObservation]
    gps: Optional[GpsObservation] = None
    battery: Optional[int] = None
    meta: Optional[ObservationMeta] = None
    raw: Optional[dict] = None

    def has_any_beacon(self) -> bool:
        return len(self.beacons) > 0

    def has_multi_beacon_with_rssi(self) -> bool:
        return len(self.beacons) >= 3 and all(b.rssi is not None for b in self.beacons)

    def has_gps(self) -> bool:
        return self.gps is not None
