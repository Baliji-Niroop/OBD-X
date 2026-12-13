"""Receive-only CAN adapter with explicitly configured DBC signal decoding."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
import logging
from pathlib import Path

from obd_predictive.acquisition.base_adapter import BaseAdapter
from obd_predictive.core.telemetry import Powertrain, TelemetryQuality, TelemetryRecord, TelemetrySource


LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class CANInterfaceConfig:
    channel: str
    bitrate: int
    interface: str = "socketcan"
    receive_only: bool = True
    receive_timeout_s: float = 1.0

    def __post_init__(self) -> None:
        if not self.channel.strip():
            raise ValueError("CAN channel must be provided")
        if self.bitrate <= 0:
            raise ValueError("CAN bitrate must be greater than zero")
        if not self.receive_only:
            raise ValueError("CAN adapter must remain read-only")
        if self.receive_timeout_s <= 0:
            raise ValueError("CAN receive timeout must be greater than zero")


@dataclass(frozen=True)
class CANSignalMapping:
    message_name: str
    signal_name: str
    parameter_id: str
    unit: str
    powertrain: Powertrain
    multiplier: float = 1.0
    offset: float = 0.0


class CANAdapterStatus:
    READY = "READY"
    DISCONNECTED = "DISCONNECTED"
    ERROR = "ERROR"


class CANAdapter(BaseAdapter):
    """Receive CAN frames and decode only signals explicitly mapped by a DBC."""

    def __init__(
        self,
        config: CANInterfaceConfig,
        dbc_path: str | Path | None = None,
        signal_mappings: list[CANSignalMapping] | None = None,
        bus_factory: Callable[..., object] | None = None,
        dbc_loader: Callable[[str], object] | None = None,
    ) -> None:
        if dbc_loader is not None and dbc_path is None:
            raise ValueError("dbc_path is required when a DBC loader is supplied")
        self.config = config
        self.dbc_path = Path(dbc_path) if dbc_path else None
        self.signal_mappings = signal_mappings or []
        self._bus_factory = bus_factory
        self._dbc_loader = dbc_loader
        self._bus: object | None = None
        self._database: object | None = None
        self.connected = False
        self.status = CANAdapterStatus.DISCONNECTED
        self.last_raw_frame: dict[str, int | str | bytes | float] | None = None
        self.last_error: str | None = None

    async def connect(self) -> None:
        if self.connected:
            return
        bus: object | None = None
        try:
            factory = self._bus_factory or self._load_bus_factory()
            bus = await asyncio.to_thread(
                factory,
                interface=self.config.interface,
                channel=self.config.channel,
                bitrate=self.config.bitrate,
                receive_own_messages=False,
            )
            database = None
            if self.dbc_path is not None:
                if not self.dbc_path.is_file():
                    raise FileNotFoundError(f"DBC file does not exist: {self.dbc_path}")
                loader = self._dbc_loader or self._load_dbc_loader()
                database = await asyncio.to_thread(loader, str(self.dbc_path))
            self._bus = bus
            self._database = database
            self.connected = True
            self.status = CANAdapterStatus.READY
            self.last_error = None
            LOGGER.info(
                "Connected receive-only CAN interface=%s channel=%s bitrate=%d",
                self.config.interface,
                self.config.channel,
                self.config.bitrate,
            )
        except Exception as error:
            if bus is not None:
                shutdown = getattr(bus, "shutdown", None)
                if callable(shutdown):
                    await asyncio.to_thread(shutdown)
            self._bus = None
            self._database = None
            self.status = CANAdapterStatus.ERROR
            self.last_error = str(error)
            LOGGER.error("CAN receiver connection failed: %s", error)
            raise

    async def disconnect(self) -> None:
        bus = self._bus
        self._bus = None
        self._database = None
        self.connected = False
        self.status = CANAdapterStatus.DISCONNECTED
        if bus is not None:
            shutdown = getattr(bus, "shutdown", None)
            if callable(shutdown):
                await asyncio.to_thread(shutdown)

    async def reconnect(self, attempts: int = 3, delay_s: float = 0.5) -> None:
        if attempts < 1:
            raise ValueError("attempts must be at least one")
        if delay_s < 0:
            raise ValueError("delay_s cannot be negative")
        await self.disconnect()
        for attempt in range(attempts):
            try:
                await self.connect()
                return
            except OSError:
                if attempt + 1 == attempts:
                    raise
                await asyncio.sleep(delay_s * 2**attempt)

    async def stream(self) -> AsyncIterator[list[TelemetryRecord]]:
        if not self.connected or self._bus is None:
            raise RuntimeError("CAN adapter is not connected")
        if self.dbc_path is None or self._database is None:
            raise RuntimeError("CAN frames require an explicitly configured DBC for telemetry decoding")

        while self.connected and self._bus is not None:
            message = await asyncio.to_thread(
                self._bus.recv,
                self.config.receive_timeout_s,
            )
            if message is None:
                continue
            timestamp = datetime.now(timezone.utc)
            self.last_raw_frame = {
                "arbitration_id": int(message.arbitration_id),
                "timestamp": float(message.timestamp),
                "data": bytes(message.data),
            }
            records = self._decode(message, timestamp)
            if records:
                yield records

    def _decode(self, message: object, timestamp: datetime) -> list[TelemetryRecord]:
        if self._database is None:
            return []
        try:
            message_definition = self._database.get_message_by_frame_id(
                message.arbitration_id
            )
            decoded = self._database.decode_message(
                message.arbitration_id,
                message.data,
            )
        except (KeyError, ValueError):
            # Frames absent from the DBC, or with a malformed payload, are skipped.
            return []
        message_name = message_definition.name
        mappings = [
            mapping
            for mapping in self.signal_mappings
            if mapping.message_name == message_name
        ]
        records: list[TelemetryRecord] = []
        for mapping in mappings:
            if mapping.signal_name not in decoded:
                continue
            raw_value = decoded[mapping.signal_name]
            try:
                value = float(raw_value) * mapping.multiplier + mapping.offset
                quality = TelemetryQuality.VALID
                data_quality = 1.0
            except (TypeError, ValueError, OverflowError):
                value = None
                quality = TelemetryQuality.INVALID
                data_quality = 0.0
            records.append(
                TelemetryRecord(
                    parameter_id=mapping.parameter_id,
                    value=value,
                    unit=mapping.unit,
                    timestamp=timestamp,
                    powertrain=mapping.powertrain,
                    source=TelemetrySource.CAN,
                    validity=quality,
                    data_quality=data_quality,
                    raw_value=str(raw_value),
                    diagnostic_metadata={
                        "can_arbitration_id": int(message.arbitration_id),
                        "dbc_message": message_name,
                        "dbc_signal": mapping.signal_name,
                    },
                )
            )
        return records

    @staticmethod
    def _load_bus_factory() -> Callable[..., object]:
        try:
            import can
        except ImportError as error:
            raise RuntimeError(
                "CAN support requires the optional 'can' dependencies. "
                "Install with `pip install -e \".[can]\"`."
            ) from error
        return can.Bus

    @staticmethod
    def _load_dbc_loader() -> Callable[[str], object]:
        try:
            import cantools
        except ImportError as error:
            raise RuntimeError(
                "DBC decoding requires cantools. Install the optional hardware dependencies."
            ) from error
        return cantools.database.load_file

    @staticmethod
    def discover_interfaces() -> list[dict[str, str]]:
        try:
            import can
        except ImportError as error:
            raise RuntimeError(
                "CAN interface discovery requires the optional 'hardware' dependencies."
            ) from error
        return [dict(config) for config in can.detect_available_configs()]
