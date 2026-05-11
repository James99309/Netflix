"""Sprint 1: TelemetryStore 抽象 + MockTelemetryStore 实现 + service factory.

设计目标: 一期 Mock 接口契约定型, 后期 TimescaleStore 接入零代码改动, 仅切 factory.

接口:
- query(device_id, metric, from_ts, to_ts, agg='raw'|'1m'|'1h') → list[(ts, value)]
- latest(device_id, metric) → (ts, value) | None

Mock 实现: 用 (device_id, metric, minute_bucket) 哈希做 PRNG 种子,
按 metric 名称类别 (温度 / vswr / rssi / 默认) 生成确定性曲线 — 多次查同点同值,
方便算分单测稳定. 节奏: 白天波动大, 夜晚平稳, vswr 5% 概率跳告警阈值以上.
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta
from typing import Iterable, List, Optional, Tuple


class TelemetryStore:
    """抽象基类 — 二期 TimescaleStore 实现同接口."""

    def query(
        self,
        device_id: int,
        metric: str,
        from_ts: datetime,
        to_ts: datetime,
        agg: str = 'raw',
    ) -> List[Tuple[datetime, float]]:
        raise NotImplementedError

    def latest(self, device_id: int, metric: str) -> Optional[Tuple[datetime, float]]:
        raise NotImplementedError


class MockTelemetryStore(TelemetryStore):
    """确定性 Mock — 相同输入永远返回相同值. 不入库, 现算现给."""

    @staticmethod
    def _generate_point(device_id: int, metric: str, ts: datetime) -> float:
        # 分钟桶 + 设备 + 参量做种子, 同一桶内多次 query 同值
        bucket = int(ts.replace(second=0, microsecond=0).timestamp())
        seed = hash((device_id, metric, bucket)) & 0xFFFFFFFF
        rng = random.Random(seed)

        m = (metric or '').lower()
        hour = ts.hour
        # 白天 (8-18) 加偏置, 模拟真实业务节奏
        day_active = 8 <= hour <= 18

        if 'temp' in m or '温度' in metric:
            bias = 5 if day_active else 0
            return round(25 + bias + rng.gauss(0, 3), 2)

        if 'vswr' in m or '驻波' in metric:
            # 5% 概率跳到 yellow 区 (≥2.0) 模拟偶发告警
            if rng.random() < 0.05:
                return round(2.2 + abs(rng.gauss(0, 0.3)), 2)
            return round(1.2 + abs(rng.gauss(0, 0.2)), 2)

        if 'rssi' in m or 'signal' in m or '信号' in metric:
            # -60 ± 8 dBm
            return round(-60 + rng.gauss(0, 8), 2)

        if 'power' in m or 'voltage' in m or '功率' in metric or '电压' in metric:
            return round(220 + rng.gauss(0, 5), 2) if 'voltage' in m else round(10 + rng.gauss(0, 1), 2)

        # 默认: 50 ± 10 (通用百分比/泛指)
        return round(50 + rng.gauss(0, 10), 2)

    def query(
        self,
        device_id: int,
        metric: str,
        from_ts: datetime,
        to_ts: datetime,
        agg: str = 'raw',
    ) -> List[Tuple[datetime, float]]:
        if from_ts > to_ts:
            return []
        # agg 决定步长
        if agg == '1h':
            step = timedelta(hours=1)
            cursor = from_ts.replace(minute=0, second=0, microsecond=0)
        else:
            step = timedelta(minutes=1)
            cursor = from_ts.replace(second=0, microsecond=0)
        out: List[Tuple[datetime, float]] = []
        while cursor <= to_ts:
            v = self._generate_point(device_id, metric, cursor)
            out.append((cursor, v))
            cursor += step
        return out

    def latest(self, device_id: int, metric: str) -> Optional[Tuple[datetime, float]]:
        now = datetime.utcnow().replace(second=0, microsecond=0)
        return (now, self._generate_point(device_id, metric, now))


# ── service factory ──────────────────────────────────────────
# 后期切 TimescaleStore 只换这里的实现, 调用方无感.
_store_singleton: Optional[TelemetryStore] = None


def get_telemetry_store() -> TelemetryStore:
    global _store_singleton
    if _store_singleton is None:
        _store_singleton = MockTelemetryStore()
    return _store_singleton
