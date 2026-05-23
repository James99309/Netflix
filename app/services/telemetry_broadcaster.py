"""1Hz Telemetry SSE Broadcaster — 设备中心实时看板 backbone.

模式: 模块单例 _Broadcaster, 内部一个后台 daemon 线程每秒 tick:
  - 收集所有 alive 连接的订阅集 union
  - 调 store.latest_batch(union) 一次拉所有
  - 按订阅集匹配, 每个连接打成自己的帧推到 queue
  - 客户端慢/断开 → queue Full / put 异常 → 标记 conn.alive=False

接口:
  get_broadcaster() -> _Broadcaster
  bcast.stream(subs, metas_by_key) -> Iterator[str]   # 生成 SSE chunks 给 Flask Response
    - subs: list[(device_id, param_code)]
    - metas_by_key: dict[(device_id, param_code) -> meta dict]  (含 unit/param_name/thresholds 等, 用于着色/单位)

帧格式 (text/event-stream):
  event: hello\ndata: {}\n\n           (连接打开时)
  event: tick\ndata: {"ts": <ms>, "values": [{"d":12,"m":"X","v":1.5,"color":"green","stale":false}, ...]}\n\n
  : keepalive\n\n                       (15s 无数据时)

颜色: 调 _color_for(value, thresholds) 算 green/yellow/red/unknown
       从 metas_by_key 取 thresholds = meta.get('health_default_thresholds')

订阅集变化策略: 客户端要换订阅集 → 关旧 SSE, 重开新 SSE (URL 重组), broadcaster 不维持 mutation
"""
from __future__ import annotations
import json
import queue
import threading
import time
from typing import Iterator, Optional

from app.services.telemetry_store import get_telemetry_store


def _color_for(v, thresholds):
    """与 telemetry.py 同源逻辑: 按阈值算 green/yellow/red/unknown."""
    if v is None or thresholds is None:
        return 'unknown'
    try:
        g_min = thresholds.get('greenMin')
        g_max = thresholds.get('greenMax')
        y_min = thresholds.get('yellowMin')
        y_max = thresholds.get('yellowMax')
        if g_min is not None and g_max is not None and g_min <= v <= g_max:
            return 'green'
        if y_min is not None and y_max is not None and y_min <= v <= y_max:
            return 'yellow'
        return 'red'
    except Exception:
        return 'unknown'


class _Connection:
    def __init__(self, subs, metas_by_key):
        self.subs = subs                    # [(d, m)]
        self.metas_by_key = metas_by_key    # {(d, m): meta dict}
        self.q: queue.Queue = queue.Queue(maxsize=10)
        self.alive = True


class _Broadcaster:
    def __init__(self):
        self._conns: list = []
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._app = None  # Flask app 引用, stream() 入口注入, _loop 用于 push app_context

    def _ensure_thread(self):
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(
            target=self._loop,
            daemon=True,
            name='telemetry-broadcaster',
        )
        self._thread.start()

    def _loop(self):
        store = get_telemetry_store()
        while True:
            time.sleep(1.0)
            with self._lock:
                conns = [c for c in self._conns if c.alive]
                self._conns = conns
            if not conns:
                continue
            # FIX (2026-05-23 P.M.): daemon 线程必须 push app_context, 否则 db.session 操作
            # 拿不到 engine, latest_batch 内的 SELECT 抛 RuntimeError 被吞掉 → 返回空 lookup → v=None
            if self._app is None:
                continue   # 还没第一个 stream() 注入 app, 跳过
            with self._app.app_context():
                for c in conns:
                    if not c.alive:
                        continue
                    try:
                        subs_with_meta = [
                            (d, m, c.metas_by_key.get((d, m)))
                            for (d, m) in c.subs
                        ]
                        items = store.latest_batch(subs_with_meta)
                        # 着色
                        enriched = []
                        for it in items:
                            meta = c.metas_by_key.get((it['d'], it['m'])) or {}
                            thresholds = meta.get('health_default_thresholds')
                            enriched.append({
                                'd': it['d'],
                                'm': it['m'],
                                'v': it['v'],
                                'color': _color_for(it['v'], thresholds),
                                'stale': it.get('stale', False),
                            })
                        frame = json.dumps({
                            'ts': int(time.time() * 1000),
                            'values': enriched,
                        })
                        try:
                            c.q.put_nowait('event: tick\ndata: ' + frame + '\n\n')
                        except queue.Full:
                            pass    # 客户端跟不上 — 丢这一帧
                    except Exception as e:
                        import logging
                        logging.getLogger(__name__).warning('broadcaster tick error for conn: %s', e)
                        c.alive = False

    def stream(self, subs, metas_by_key) -> Iterator[str]:
        # 第一次连接时拿当前 app 实例存起来, daemon 线程用它 push context
        if self._app is None:
            try:
                from flask import current_app
                self._app = current_app._get_current_object()
            except Exception:
                pass
        conn = _Connection(subs, metas_by_key)
        with self._lock:
            self._conns.append(conn)
        self._ensure_thread()
        try:
            yield 'event: hello\ndata: {}\n\n'
            while conn.alive:
                try:
                    msg = conn.q.get(timeout=15.0)
                    yield msg
                except queue.Empty:
                    yield ': keepalive\n\n'  # SSE comment 注释心跳
        finally:
            conn.alive = False


_singleton = _Broadcaster()


def get_broadcaster() -> _Broadcaster:
    return _singleton
