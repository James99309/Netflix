# app/positioning/engine/strategies/base.py
from abc import ABC, abstractmethod

from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition


class BaseStrategy(ABC):
    SOURCE: str = 'base'

    @abstractmethod
    def locate(self, obs: PositionObservation) -> DevicePosition:
        ...
