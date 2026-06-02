# app/positioning/observability.py
"""定位中台可观测性 — FrameLog 跟踪每帧 adapter/strategy/latency."""
import logging
import time
import uuid

logger = logging.getLogger(__name__)


class FrameLog:
    def __init__(self, obs):
        self.frame_id = str(uuid.uuid4())
        self.start_ns = time.perf_counter_ns()
        self.adapter = obs.meta.source_adapter if obs.meta else 'unknown'
        self.device_id = obs.device_id
        self.beacon_count = len(obs.beacons)
        self.has_gps = obs.gps is not None

    def finish(self, position):
        latency_ms = (time.perf_counter_ns() - self.start_ns) / 1e6
        logger.info('positioning frame: id=%s adapter=%s device=%s strategy=%s mode=%s latency_ms=%.2f',
                    self.frame_id, self.adapter, self.device_id, position.source, position.mode, latency_ms)
