# app/positioning/engine/result.py
"""定位中台输出契约 — Engine/Storage/Broadcaster/API 共用. 跟 frontend services/positions/types.js 1:1."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class OutdoorPosition:
    lng: float
    lat: float


@dataclass
class IndoorPosition:
    area_id: int
    floor_id: int
    x: float
    y: float
    nearest_beacon_id: Optional[int] = None
    distance_to_beacon_m: Optional[float] = None


@dataclass
class DevicePosition:
    device_id: int
    ts: datetime
    mode: str                                 # outdoor/indoor/static/unknown
    source: str
    is_stale: bool = False
    accuracy_m: Optional[float] = None
    outdoor: Optional[OutdoorPosition] = None
    indoor: Optional[IndoorPosition] = None
    algo_metadata: Optional[dict] = None
    project_id: Optional[int] = None          # Storage 层 JOIN devices 填

    def to_db_row(self) -> dict:
        row = {
            'device_id': self.device_id,
            'project_id': self.project_id,
            'ts': self.ts,
            'mode': self.mode,
            'source': self.source,
            'accuracy_m': self.accuracy_m,
            'algo_metadata': self.algo_metadata,
            # Always include all spatial columns so upsert clears stale values on mode switch
            'lng': None,
            'lat': None,
            'area_id': None,
            'floor_id': None,
            'indoor_x': None,
            'indoor_y': None,
            'nearest_beacon_id': None,
        }
        if self.outdoor:
            row['lng'] = self.outdoor.lng
            row['lat'] = self.outdoor.lat
        if self.indoor:
            row['area_id'] = self.indoor.area_id
            row['floor_id'] = self.indoor.floor_id
            row['indoor_x'] = self.indoor.x
            row['indoor_y'] = self.indoor.y
            row['nearest_beacon_id'] = self.indoor.nearest_beacon_id
        return row
