"""Sprint 3 F (2026-05-12): 简单内存 pub-sub Hub, 给大屏 SSE 用.

设计:
  - 按 project_id 分 channel, 每个 SSE 客户端注册一个 Queue
  - publish(project_id, event_type, data) → 推送给该 project 所有 subscriber
  - 客户端断开时 unsubscribe 释放 Queue

约束:
  - 单进程内存方案, 不跨进程/多 worker. Flask dev server / 单 gunicorn worker 够用.
  - 后续上多 worker 要换 Redis pub-sub.
"""
from __future__ import annotations

import json
import logging
import time
from collections import defaultdict
from queue import Queue
from threading import Lock

logger = logging.getLogger(__name__)


class SSEHub:
    def __init__(self):
        self._lock = Lock()
        self._subs: dict[int, list[Queue]] = defaultdict(list)

    def subscribe(self, project_id: int) -> Queue:
        q: Queue = Queue(maxsize=200)
        with self._lock:
            self._subs[int(project_id)].append(q)
        return q

    def unsubscribe(self, project_id: int, q: Queue) -> None:
        with self._lock:
            lst = self._subs.get(int(project_id))
            if not lst:
                return
            try:
                lst.remove(q)
            except ValueError:
                pass
            if not lst:
                self._subs.pop(int(project_id), None)

    def publish(self, project_id: int, event_type: str, data) -> int:
        """推送到指定 project 所有订阅者. 返回送达数.

        DDP-S3 (2026-05-27): registry 校验. 不在 EVENT_REGISTRY 的事件名或缺 required
        字段 → log warn + 返 0 (不发出去). 业务调用方不报错.
        """
        from app.services.event_registry import validate_event
        err = validate_event(event_type, data if isinstance(data, dict) else {})
        if err:
            logger.warning(f'SSE publish blocked: {err} (project_id={project_id})')
            return 0

        payload = json.dumps({
            'type': event_type,
            'data': data,
            'ts': int(time.time()),
        }, ensure_ascii=False, default=str)
        with self._lock:
            queues = list(self._subs.get(int(project_id), []))
        delivered = 0
        for q in queues:
            try:
                q.put_nowait(payload)
                delivered += 1
            except Exception:
                pass
        return delivered

    def stats(self) -> dict:
        with self._lock:
            return {pid: len(lst) for pid, lst in self._subs.items()}


hub = SSEHub()
