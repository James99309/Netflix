"""CSV 真实迹迹 → PositionObservation 列表. Spec C §8 预留验真通道.

CSV 列: ts(ISO8601), major, minor, rssi[, true_x, true_y]. 同 ts 的行归为一帧.
现场实采上来后, load_trace 直接喂端到端精度测试 (含 true_x/true_y 时可算误差).
"""
import csv as _csv
import io
from datetime import datetime

from app.positioning.engine.observation import PositionObservation, BeaconObservation


def _parse_ts(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def load_trace_from_string(text, device_id, device_code='REPLAY'):
    reader = _csv.DictReader(io.StringIO(text))
    frames = {}
    order = []
    for row in reader:
        ts = _parse_ts(row['ts'])
        if ts not in frames:
            frames[ts] = []
            order.append(ts)
        frames[ts].append(BeaconObservation(
            major=int(row['major']), minor=int(row['minor']), rssi=int(row['rssi'])))
    return [PositionObservation(device_id=device_id, device_code=device_code, ts=ts, beacons=frames[ts])
            for ts in order]


def load_trace(csv_path, device_id, device_code='REPLAY'):
    with open(csv_path, 'r', encoding='utf-8') as f:
        return load_trace_from_string(f.read(), device_id, device_code)
