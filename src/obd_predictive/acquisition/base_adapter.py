"""Base read-only telemetry adapter interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from obd_predictive.core.telemetry import TelemetryRecord


class BaseAdapter(ABC):
    """Lifecycle contract for local and future live telemetry sources."""

    @abstractmethod
    async def connect(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def disconnect(self) -> None:
        raise NotImplementedError

    @abstractmethod
    async def stream(self) -> AsyncIterator[list[TelemetryRecord]]:
        raise NotImplementedError
