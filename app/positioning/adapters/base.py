# app/positioning/adapters/base.py
"""Adapter 基类 — 各数据源 payload → PositionObservation (架构原则 Q1)."""
from abc import ABC, abstractmethod

from app.positioning.engine.observation import PositionObservation


class BaseAdapter(ABC):
    SOURCE_ADAPTER: str = 'base'
    SOURCE_ENDPOINT: str = ''

    @abstractmethod
    def to_observation(self, payload: dict) -> 'PositionObservation | None':
        ...
