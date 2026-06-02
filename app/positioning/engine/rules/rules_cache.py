"""7 类配置内存缓存. 启动 load, PUT 后 invalidate. 单 worker (跨 worker 留 Spec C Redis)."""
import logging
import threading
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


class RulesCache:
    def __init__(self):
        self._lock = threading.Lock()
        self._global = None
        self._scenes = {}
        self._walls = {}
        self._beacon_defaults = {}
        self._coverage_thresholds = []
        self._kpi = None
        self._floor_mappings = {}
        self._loaded_at = None

    def load(self):
        from app.models import LocationRule
        with self._lock:
            self._global = None
            self._scenes = {}
            self._walls = {}
            self._beacon_defaults = {}
            self._coverage_thresholds = []
            self._kpi = None
            self._floor_mappings = {}
            try:
                rules = LocationRule.query.filter_by(is_active=True).all()
            except Exception as e:
                logger.error('RulesCache load failed: %s', e)
                self._loaded_at = datetime.now(timezone.utc)
                return
            for r in rules:
                p = r.parameters or {}
                if r.scope == 'global' and r.key == 'singleton':
                    self._global = p
                elif r.scope == 'scene':
                    self._scenes[r.key] = p
                elif r.scope == 'wall':
                    self._walls[r.key] = p
                elif r.scope == 'beacon_default':
                    try:
                        self._beacon_defaults[int(r.key)] = p
                    except (ValueError, TypeError):
                        pass
                elif r.scope == 'coverage' and r.key == 'singleton':
                    self._coverage_thresholds = p if isinstance(p, list) else []
                elif r.scope == 'kpi' and r.key == 'singleton':
                    self._kpi = p
                elif r.scope == 'floor_mapping':
                    try:
                        self._floor_mappings[int(r.key)] = p
                    except (ValueError, TypeError):
                        pass
            self._loaded_at = datetime.now(timezone.utc)
            logger.info('RulesCache loaded: %d scenes, %d floor_mappings',
                        len(self._scenes), len(self._floor_mappings))

    def invalidate(self):
        with self._lock:
            self._loaded_at = None

    def _ensure_loaded(self):
        if self._loaded_at is None:
            self.load()

    def global_settings(self) -> dict:
        self._ensure_loaded()
        return self._global or {}

    def scenes(self) -> dict:
        self._ensure_loaded()
        return self._scenes

    def beacon_defaults(self) -> dict:
        self._ensure_loaded()
        return self._beacon_defaults

    def coverage_thresholds(self) -> list:
        self._ensure_loaded()
        return self._coverage_thresholds

    def kpi(self) -> dict:
        self._ensure_loaded()
        return self._kpi or {}

    def floor_mappings(self) -> dict:
        self._ensure_loaded()
        return self._floor_mappings


_rules_cache = RulesCache()


def get_rules_cache() -> RulesCache:
    return _rules_cache
