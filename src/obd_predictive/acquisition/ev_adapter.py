"""OEM/BMS-specific EV telemetry extension point."""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass

from obd_predictive.acquisition.base_adapter import BaseAdapter
from obd_predictive.core.telemetry import TelemetryRecord


@dataclass(frozen=True)
class EVSignalDefinition:
    parameter_id: str
    name: str
    unit: str
    source_description: str


class EVBMSAdapter(BaseAdapter):
    """Safe interface for a future verified EV/BMS data source."""

    def __init__(self, signal_definitions: list[EVSignalDefinition] | None = None) -> None:
        self.signal_definitions = signal_definitions or []
        self.connected = False

    async def connect(self) -> None:
        raise RuntimeError(
            "EV/BMS hardware is not implemented or physically validated. "
            "No OEM protocol or high-voltage access is assumed."
        )

    async def disconnect(self) -> None:
        self.connected = False

    async def stream(self) -> AsyncIterator[list[TelemetryRecord]]:
        raise RuntimeError("No EV/BMS source is connected")

        yield []  # pragma: no cover
