"""Sprint 1: TelemetryStore 抽象 + MockTelemetryStore 实现 + service factory.

设计目标: 一期 Mock 接口契约定型, 后期 TimescaleStore 接入零代码改动, 仅切 factory.

接口:
- query(device_id, metric, from_ts, to_ts, agg='raw'|'1m'|'1h') → list[(ts, value)]
- latest(device_id, metric) → (ts, value) | None
- latest_batch(subs) → list[dict]

Mock 实现: 用 (device_id, metric, minute_bucket) 哈希做 PRNG 种子,
按 metric 名称类别 (温度 / vswr / rssi / 默认) 生成确定性曲线 — 多次查同点同值,
方便算分单测稳定. 节奏: 白天波动大, 夜晚平稳, vswr 5% 概率跳告警阈值以上.
"""
from __future__ import annotations

import random
import time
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
        meta: Optional[dict] = None,
    ) -> List[Tuple[datetime, float]]:
        raise NotImplementedError

    def latest(self, device_id: int, metric: str, meta: Optional[dict] = None) -> Optional[Tuple[datetime, float]]:
        raise NotImplementedError

    def latest_batch(self, subs: list) -> list:
        """批量取多对 (device_id, param_code, meta) 的最新点.

        Args:
            subs: list of (device_id, param_code, meta_dict | None)

        Returns:
            list of dicts: [{d, m, v, ts, age_ms, stale}]
              d: device_id
              m: param_code
              v: float | None  (无数据时 None)
              ts: int millis since epoch (None 时为 None)
              age_ms: int (now - ts)
              stale: bool (age > 5000 视为 True)
        """
        raise NotImplementedError


class MockTelemetryStore(TelemetryStore):
    """确定性 Mock — 相同输入永远返回相同值. 不入库, 现算现给."""

    @staticmethod
    def _generate_point(device_id: int, metric: str, ts: datetime, meta: Optional[dict] = None) -> float:
        """生成 mock 点. meta 提供 param_name + unit 等元数据用于分类.

        S3 user feedback 2026-05-23: 真实驱动 param_code 全是拼音 (如 MNB_JDXXSRDP),
        关键字匹配匹配不到 temp/power/vswr → 全部走默认 50±10 → 数值不像物理量.
        修复: 优先按 unit 判分类, 次按 param_name 中文关键字, 最后才按 param_code.
        """
        bucket = int(ts.replace(second=0, microsecond=0).timestamp())
        seed = hash((device_id, metric, bucket)) & 0xFFFFFFFF
        rng = random.Random(seed)

        code = (metric or '').lower()
        name = (meta or {}).get('param_name') or ''
        unit = ((meta or {}).get('unit') or '').strip()
        unit_l = unit.lower()
        hour = ts.hour
        day_active = 8 <= hour <= 18

        # ── 1) 温度 (°C / 摄氏度) ──
        if unit in ('°C', '℃', 'C') or unit_l in ('c', '°c', 'celsius') \
                or '温度' in name or 'temp' in code or 'wd' in code.split('_')[-1:] + ['']:
            bias = 5 if day_active else 0
            return round(35 + bias + rng.gauss(0, 4), 2)

        # ── 2) 驻波比 (无单位, 1.0~3.0) ──
        if '驻波' in name or 'vswr' in code or 'zbb' in code:
            if rng.random() < 0.05:
                return round(2.2 + abs(rng.gauss(0, 0.3)), 2)
            return round(1.2 + abs(rng.gauss(0, 0.2)), 2)

        # ── 3) 频率 (MHz / kHz / Hz) ──
        if unit_l in ('mhz', 'khz', 'hz') or '频率' in name or 'freq' in code or 'pl' in code:
            base = 350 if 'mhz' in unit_l or unit == '' else 35000
            return round(base + rng.uniform(-5, 5), 3)

        # ── 4) 光功率 / 接收功率 / 发射功率 (dBm) ──
        # param_name 含 "光收功率"/"光发功率"/"输入功率"/"输出功率" 等
        if unit_l == 'dbm' or 'rssi' in code or 'signal' in code or '信号' in name \
                or '输入功率' in name or '输出功率' in name or '光收' in name or '光发' in name \
                or 'dp' in code:  # MNB_JDXXSRDP/MNB_YDXXSCDP 拼音 DP = 电平/功率
            # 接收 (输入/光收/RSSI): -65±8 dBm 偏低
            # 发射 (输出/光发):       +15±5 dBm 偏高
            if '输入' in name or '光收' in name or 'rx' in code or 'sr' in code or 'gs' in code:
                return round(-65 + rng.gauss(0, 6), 2)
            if '输出' in name or '光发' in name or 'tx' in code or 'sc' in code or 'gf' in code:
                return round(15 + rng.gauss(0, 4), 2)
            return round(-30 + rng.gauss(0, 10), 2)  # 通用 dBm

        # ── 5) 衰减 (dB) ──
        if unit_l == 'db' or '衰减' in name or 'att' in code or 'sj' in code:
            return round(rng.uniform(0, 30), 1)

        # ── 6) 功率 (W / mW / kW) — 区分于 dBm 单位的 power ──
        if unit_l in ('w', 'mw', 'kw') or '功率' in name and unit_l not in ('dbm',):
            if unit_l == 'mw':
                return round(10 + rng.gauss(0, 1), 2)
            if unit_l == 'kw':
                return round(0.5 + rng.gauss(0, 0.05), 3)
            return round(10 + rng.gauss(0, 1), 2)

        # ── 7) 电压 (V) ──
        if unit_l in ('v', 'mv') or '电压' in name or 'voltage' in code or 'dy' in code:
            return round(220 + rng.gauss(0, 5), 2) if unit_l != 'mv' else round(rng.uniform(3300, 3500), 1)

        # ── 8) 电流 (A) ──
        if unit_l in ('a', 'ma') or '电流' in name or 'current' in code or 'dl' in code:
            return round(rng.uniform(0.5, 3.0), 2) if unit_l != 'ma' else round(rng.uniform(500, 3000), 1)

        # ── 9) 百分比 (%) ──
        if unit == '%' or '百分比' in name or '率' in name:
            return round(min(100, max(0, 75 + rng.gauss(0, 15))), 1)

        # ── default ──
        # 整数类参数 (val_type=1): 给较小范围避免显示成怪异浮点
        val_type = (meta or {}).get('val_type')
        if val_type == '1':
            return float(rng.randint(0, 100))
        return round(50 + rng.gauss(0, 10), 2)

    def query(
        self,
        device_id: int,
        metric: str,
        from_ts: datetime,
        to_ts: datetime,
        agg: str = 'raw',
        meta: Optional[dict] = None,
    ) -> List[Tuple[datetime, float]]:
        if from_ts > to_ts:
            return []
        if agg == '1h':
            step = timedelta(hours=1)
            cursor = from_ts.replace(minute=0, second=0, microsecond=0)
        else:
            step = timedelta(minutes=1)
            cursor = from_ts.replace(second=0, microsecond=0)
        out: List[Tuple[datetime, float]] = []
        while cursor <= to_ts:
            v = self._generate_point(device_id, metric, cursor, meta)
            out.append((cursor, v))
            cursor += step
        return out

    def latest(self, device_id: int, metric: str, meta: Optional[dict] = None) -> Optional[Tuple[datetime, float]]:
        now = datetime.utcnow().replace(second=0, microsecond=0)
        return (now, self._generate_point(device_id, metric, now, meta))

    def latest_batch(self, subs: list) -> list:
        """批量取多对 (device_id, param_code, meta) 的最新点.

        Args:
            subs: list of (device_id, param_code, meta_dict | None)

        Returns:
            list of dicts: [{d, m, v, ts, age_ms, stale}]
              d: device_id
              m: param_code
              v: float | None  (无数据时 None)
              ts: int millis since epoch (None 时为 None)
              age_ms: int (now_ms - ts, mock 总是 0 因 ts = now)
              stale: bool (mock 永远 False — mock 生成的就是实时值)
        """
        now_ms = int(time.time() * 1000)
        results = []
        for item in subs:
            device_id, param_code, meta = item[0], item[1], item[2] if len(item) > 2 else None
            result = self.latest(device_id, param_code, meta)
            if result is None:
                results.append({
                    'd': device_id,
                    'm': param_code,
                    'v': None,
                    'ts': None,
                    'age_ms': None,
                    'stale': False,
                })
            else:
                ts_dt, v = result
                ts_ms = int(ts_dt.timestamp() * 1000)
                age_ms = now_ms - ts_ms
                results.append({
                    'd': device_id,
                    'm': param_code,
                    'v': v,
                    'ts': ts_ms,
                    'age_ms': age_ms,
                    'stale': False,  # mock 永远不 stale
                })
        return results


class TimescaleStore(TelemetryStore):
    """真实数据 store — PostgreSQL/TimescaleDB.

    数据源:
      - latest / latest_batch: device_param_values (当前值表, UNIQUE on device_id+param_code,
        驱动 upsert 写入). value 是 VARCHAR(255), 尝试 float() 转换, 失败返回 None.
      - query (history): device_telemetry_ts (TimescaleDB hypertable,
        ts/device_id/metric/value(NUMERIC)). 由 upsert endpoint 同时写入.
        agg=raw 直查; agg=1m/1h 用 time_bucket AVG 聚合.

    stale 判定: age > 60s 视为 stale (驱动上报频率通常 5~30s, 60s 内是新鲜)
    """

    STALE_THRESHOLD_MS = 60_000   # >60s 视为 stale

    def latest(self, device_id: int, metric: str, meta: Optional[dict] = None) -> Optional[Tuple[datetime, float]]:
        from app.extensions import db
        from sqlalchemy import text
        try:
            row = db.session.execute(text(
                "SELECT value, updated_at FROM device_param_values "
                "WHERE device_id = :did AND param_code = :code LIMIT 1"
            ), {'did': device_id, 'code': metric}).first()
            if not row:
                return None
            raw_v, ts = row
            if raw_v is None:
                return None
            try:
                v = float(raw_v)
            except (TypeError, ValueError):
                return None
            return (ts or datetime.utcnow(), v)
        except Exception:
            return None

    def latest_batch(self, subs: list) -> list:
        """一次 SELECT 取多对 (device_id, param_code) latest 值."""
        from app.extensions import db
        from sqlalchemy import text
        now_ms = int(time.time() * 1000)
        if not subs:
            return []
        # 用 VALUES table 做批量过滤 (PG-only); 退化为 OR 链
        # 简化: 收集 unique device_ids + filter param_codes 后内存匹配
        device_ids = list({s[0] for s in subs})
        param_codes = list({s[1] for s in subs})
        if not device_ids or not param_codes:
            return []
        try:
            rows = db.session.execute(text(
                "SELECT device_id, param_code, value, updated_at "
                "FROM device_param_values "
                "WHERE device_id = ANY(:devs) AND param_code = ANY(:codes)"
            ), {'devs': device_ids, 'codes': param_codes}).fetchall()
        except Exception:
            rows = []
        # build lookup: (d, m) -> (value, ts)
        lookup = {}
        for r in rows:
            d, m, raw_v, ts = r
            lookup[(d, m)] = (raw_v, ts)
        out = []
        for item in subs:
            d, m = item[0], item[1]
            entry = lookup.get((d, m))
            if entry is None:
                out.append({'d': d, 'm': m, 'v': None, 'ts': None, 'age_ms': None, 'stale': True})
                continue
            raw_v, ts = entry
            try:
                v = float(raw_v) if raw_v is not None else None
            except (TypeError, ValueError):
                v = None
            if v is None or ts is None:
                out.append({'d': d, 'm': m, 'v': v, 'ts': None, 'age_ms': None, 'stale': v is None})
                continue
            ts_ms = int(ts.timestamp() * 1000)
            age_ms = max(0, now_ms - ts_ms)
            out.append({
                'd': d, 'm': m, 'v': v,
                'ts': ts_ms, 'age_ms': age_ms,
                'stale': age_ms > self.STALE_THRESHOLD_MS,
            })
        return out

    def query(
        self,
        device_id: int,
        metric: str,
        from_ts: datetime,
        to_ts: datetime,
        agg: str = 'raw',
        meta: Optional[dict] = None,
    ) -> List[Tuple[datetime, float]]:
        from app.extensions import db
        from sqlalchemy import text
        if from_ts > to_ts:
            return []
        try:
            if agg in ('1m', '1h'):
                # 用 date_trunc (标准 PG, 不依赖 timescaledb extension);
                # 1m → minute 桶, 1h → hour 桶. 生产/smoke 都跑得通.
                unit = 'minute' if agg == '1m' else 'hour'
                sql = (
                    f"SELECT date_trunc('{unit}', ts) AS b, AVG(value)::float AS v "
                    "FROM device_telemetry_ts "
                    "WHERE device_id = :did AND metric = :code "
                    "  AND ts >= :f AND ts <= :t "
                    "GROUP BY b ORDER BY b"
                )
                rows = db.session.execute(text(sql), {
                    'did': device_id, 'code': metric,
                    'f': from_ts, 't': to_ts,
                }).fetchall()
            else:
                sql = (
                    "SELECT ts, value::float "
                    "FROM device_telemetry_ts "
                    "WHERE device_id = :did AND metric = :code "
                    "  AND ts >= :f AND ts <= :t "
                    "ORDER BY ts"
                )
                rows = db.session.execute(text(sql), {
                    'did': device_id, 'code': metric, 'f': from_ts, 't': to_ts,
                }).fetchall()
            return [(r[0], r[1]) for r in rows if r[1] is not None]
        except Exception:
            return []


# ── service factory ──────────────────────────────────────────
# 默认走 TimescaleStore (真实数据); env TELEMETRY_STORE=mock 时切回 MockTelemetryStore.
_store_singleton: Optional[TelemetryStore] = None


def get_telemetry_store() -> TelemetryStore:
    global _store_singleton
    if _store_singleton is None:
        import os
        mode = (os.getenv('TELEMETRY_STORE') or 'timescale').strip().lower()
        if mode == 'mock':
            _store_singleton = MockTelemetryStore()
        else:
            _store_singleton = TimescaleStore()
    return _store_singleton


def reset_store_singleton():
    """测试用 — 重置单例 (允许 smoke 切换 store 实现)."""
    global _store_singleton
    _store_singleton = None
