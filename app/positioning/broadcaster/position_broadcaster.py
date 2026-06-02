"""1Hz Position SSE Broadcaster (位置服务中台 Spec A, S3-2).

模式仿 app/services/telemetry_broadcaster.py: 模块单例 + 后台 daemon 线程每秒 tick,
tick 内 push app_context (否则 db.session 拿不到 engine)。

每 tick:
  - 拉 device_position_current 里 project_id 非空的行
  - 与上一帧逐设备 diff: 变化的行 → 收进 per-project position_update
  - last_update_at 超 STALE_THRESHOLD_S(30s) 且未推过 → per-device position_lost (一次)
    设备恢复 (last_update_at 回到阈值内) → 清除 lost 标记, 允许下次再推
  - 按 project 聚合后调 hub.publish

ensure_started(app) 幂等: 线程已 alive 直接返回, Flask reloader 多次 create_app 不会双起。
"""
from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone, timedelta
from typing import Optional

logger = logging.getLogger(__name__)

STALE_THRESHOLD_S = 30
# area/floor 名称缓存刷新周期 (小表, 全量重载, 30s 足够新鲜)
NAME_CACHE_TTL_S = 30


class _PositionBroadcaster:
    def __init__(self):
        self._app = None
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        # 上一帧每设备序列化结果, 用于 diff
        self._last_frame_by_device: dict[int, dict] = {}
        # 已推过 position_lost 的 device_id, 防重复推
        self._lost_pushed: set[int] = set()
        # 名称缓存 (避免每行每 tick 查库; indoor 块字段与 positions.py serializer 对齐)
        self._area_names: dict[int, str] = {}
        self._floor_names: dict[int, str] = {}
        self._device_names: dict[int, str] = {}
        self._names_loaded_at: float = 0.0

    def ensure_started(self, app):
        """幂等启动. 线程已 alive → no-op (Flask reloader 防双起)."""
        with self._lock:
            if self._app is None:
                self._app = app
            if self._thread and self._thread.is_alive():
                return
            self._thread = threading.Thread(
                target=self._loop,
                daemon=True,
                name='position-broadcaster',
            )
            self._thread.start()

    def _loop(self):
        while True:
            time.sleep(1.0)
            if self._app is None:
                continue
            try:
                with self._app.app_context():
                    self._tick()
            except Exception as e:
                logger.error('position_broadcaster tick error: %s', e)

    def _refresh_name_caches_if_stale(self):
        """area/floor 小表名称全量重载 (缓存空 或 超 TTL 时). 一次 tick 内最多两条小查询."""
        from app.models import Area, Floor

        now = time.monotonic()
        if self._area_names and self._floor_names and (now - self._names_loaded_at) < NAME_CACHE_TTL_S:
            return
        # areas / floors 是小表: SELECT id, name 各一次
        self._area_names = {r[0]: r[1] for r in
                            Area.query.with_entities(Area.id, Area.name).all()}
        self._floor_names = {r[0]: r[1] for r in
                             Floor.query.with_entities(Floor.id, Floor.name).all()}
        self._names_loaded_at = now

    def _ensure_device_names(self, beacon_ids):
        """beacon device 名称按需补齐 (仅缺失的批量 SELECT id, name FROM devices WHERE id IN (...))."""
        missing = {bid for bid in beacon_ids
                   if bid is not None and bid not in self._device_names}
        if not missing:
            return
        from app.models import Device
        for r in (Device.query
                  .with_entities(Device.id, Device.name)
                  .filter(Device.id.in_(missing)).all()):
            self._device_names[r[0]] = r[1]

    def _tick(self):
        from app.models import DevicePositionCurrent
        from app.services.sse_hub import hub

        now = datetime.now(timezone.utc)
        stale_cutoff = now - timedelta(seconds=STALE_THRESHOLD_S)

        # area/floor 名称缓存 (空或过期则重载, 每 tick 至多两条小查询)
        self._refresh_name_caches_if_stale()

        rows = (DevicePositionCurrent.query
                .filter(DevicePositionCurrent.project_id.isnot(None))
                .all())

        # 本 tick 需要的 beacon device id 收集后批量补齐名称缓存 (不每行查库)
        needed_beacons = {row.nearest_beacon_id for row in rows
                          if row.area_id and row.floor_id and row.nearest_beacon_id}
        self._ensure_device_names(needed_beacons)

        per_project_updates: dict[int, list] = {}
        per_project_losts: dict[int, list] = {}
        seen_devices: set[int] = set()

        for row in rows:
            pid = row.project_id
            did = row.device_id
            seen_devices.add(did)
            frame = self._row_to_dict(row)

            # diff: 变化才推
            if self._last_frame_by_device.get(did) != frame:
                per_project_updates.setdefault(pid, []).append(frame)
                self._last_frame_by_device[did] = frame

            # stale 判定 (last_update_at 可能 naive, 统一成 aware)
            lua = row.last_update_at
            if lua is not None and lua.tzinfo is None:
                lua = lua.replace(tzinfo=timezone.utc)

            if lua is not None and lua < stale_cutoff:
                if did not in self._lost_pushed:
                    per_project_losts.setdefault(pid, []).append(
                        {'device_id': did, 'last_known': frame})
                    self._lost_pushed.add(did)
            else:
                # 恢复新鲜 → 清标记, 允许再次 lost
                self._lost_pushed.discard(did)

        # 清理已不在当前快照里的设备的缓存 (设备删除/移出 scope)
        gone = set(self._last_frame_by_device) - seen_devices
        for did in gone:
            self._last_frame_by_device.pop(did, None)
            self._lost_pushed.discard(did)

        for pid, items in per_project_updates.items():
            hub.publish(pid, 'position_update', {'ts': now.isoformat(), 'items': items})
        for pid, losts in per_project_losts.items():
            for lost in losts:
                hub.publish(pid, 'position_lost',
                            {'ts': now.isoformat(),
                             'device_id': lost['device_id'],
                             'last_known': lost['last_known']})

    def _row_to_dict(self, row):
        """device_position_current 行 → diff/推送用 dict.

        indoor 块字段与 app/routes/positions.py:_serialize_position 完全对齐
        (area_name / floor_label / nearest_beacon_name / distance_to_beacon_m),
        否则前端 floor capsule 缺 floor_label 会回退成 `${floor_id}F` (渲染 "24F")。
        名称取自实例缓存 (_area_names/_floor_names/_device_names), 不每行查库。
        """
        d = {
            'device_id': row.device_id,
            'mode': row.mode,
            'ts': row.ts.isoformat() if row.ts else None,
            'source': row.source,
            'accuracy_m': row.accuracy_m,
            'is_stale': row.is_stale,
        }
        if row.lng is not None and row.lat is not None:
            d['outdoor'] = {'lng': row.lng, 'lat': row.lat}
        if row.area_id and row.floor_id:
            d['indoor'] = {
                'area_id': row.area_id,
                'area_name': self._area_names.get(row.area_id),
                'floor_id': row.floor_id,
                'floor_label': self._floor_names.get(row.floor_id),
                'x': row.indoor_x,
                'y': row.indoor_y,
                'nearest_beacon_id': row.nearest_beacon_id,
                'nearest_beacon_name': (self._device_names.get(row.nearest_beacon_id)
                                        if row.nearest_beacon_id else None),
                'distance_to_beacon_m': 0.0,
            }
        return d


_singleton = _PositionBroadcaster()


def get_position_broadcaster() -> _PositionBroadcaster:
    return _singleton
