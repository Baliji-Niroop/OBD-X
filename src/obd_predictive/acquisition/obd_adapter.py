"""Read-only OBD-II polling adapter using optional python-OBD support."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import datetime, timezone
import logging
from typing import Callable

from obd_predictive.acquisition.base_adapter import BaseAdapter
from obd_predictive.core.telemetry import (
    Powertrain,
    TelemetryQuality,
    TelemetryRecord,
    TelemetrySource,
)


LOGGER = logging.getLogger(__name__)

COMMANDS = {
    "rpm": ("RPM", "rpm"),
    "speed_kph": ("SPEED", "km/h"),
    "coolant_c": ("COOLANT_TEMP", "degC"),
    "intake_air_temp_c": ("INTAKE_TEMP", "degC"),
    "load_pct": ("ENGINE_LOAD", "percent"),
    "throttle_pct": ("THROTTLE_POS", "percent"),
    "stft_pct": ("SHORT_FUEL_TRIM_1", "percent"),
    "ltft_pct": ("LONG_FUEL_TRIM_1", "percent"),
    "intake_pressure_kpa": ("INTAKE_PRESSURE", "kPa"),
    "maf_gps": ("MAF", "g/s"),
    "voltage_v": ("CONTROL_MODULE_VOLTAGE", "volt"),
}

RECORD_UNITS = {"degC": "°C", "percent": "%", "volt": "V"}


class OBDAdapterStatus:
    READY = "READY"
    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    ERROR = "ERROR"


class OBDAdapter(BaseAdapter):
    """Poll only supported standard PIDs using a read-only OBD connection."""

    def __init__(
        self,
        port: str | None = None,
        polling_interval_s: float = 1.0,
        timeout_s: float = 5.0,
        driver_factory: Callable[..., object] | None = None,
        command_map: dict[str, object] | None = None,
    ) -> None:
        if polling_interval_s <= 0:
            raise ValueError("Polling interval must be greater than zero")
        if timeout_s <= 0:
            raise ValueError("OBD timeout must be greater than zero")
        if (driver_factory is None) != (command_map is None):
            raise ValueError("Inject both driver_factory and command_map for a test driver")

        self.port = port
        self.polling_interval_s = polling_interval_s
        self.timeout_s = timeout_s
        self._driver_factory = driver_factory
        self._command_map = command_map
        self._connection: object | None = None
        self._supported: list[tuple[str, object, str]] = []
        self.status = OBDAdapterStatus.DISCONNECTED
        self.protocol: str | None = None
        self.adapter_name: str | None = None
        self.last_error: str | None = None

    @property
    def connected(self) -> bool:
        return self._connection is not None and self.status == OBDAdapterStatus.READY

    @property
    def supported_parameters(self) -> tuple[str, ...]:
        return tuple(parameter for parameter, _, _ in self._supported)

    async def connect(self) -> None:
        if self.connected:
            return
        self.status = OBDAdapterStatus.CONNECTING
        self.last_error = None
        connection: object | None = None
        try:
            factory, commands = self._load_driver()
            connection = await asyncio.to_thread(
                factory,
                portstr=self.port,
                timeout=self.timeout_s,
                fast=False,
            )
            is_connected = getattr(connection, "is_connected", None)
            if not callable(is_connected) or not is_connected():
                close = getattr(connection, "close", None)
                if callable(close):
                    await asyncio.to_thread(close)
                raise ConnectionError("OBD adapter did not establish a vehicle connection")

            supported_commands = getattr(connection, "supported_commands", None)
            if supported_commands is None:
                raise RuntimeError("OBD adapter did not report supported commands")

            supported = []
            for parameter, (command_name, unit) in COMMANDS.items():
                command = commands.get(command_name)
                if command is not None and command in supported_commands:
                    supported.append((parameter, command, unit))

            self._connection = connection
            self._supported = supported
            self.protocol = self._read_optional(connection, "protocol_name")
            self.adapter_name = self.port or self._read_optional(connection, "port_name")
            self.status = OBDAdapterStatus.READY
            LOGGER.info(
                "Connected read-only OBD adapter %s; %d supported parameters; protocol=%s",
                self.adapter_name or "unknown",
                len(supported),
                self.protocol or "unknown",
            )
        except Exception as error:
            if connection is not None:
                close = getattr(connection, "close", None)
                if callable(close):
                    await asyncio.to_thread(close)
            self._connection = None
            self._supported = []
            self.status = OBDAdapterStatus.ERROR
            self.last_error = str(error)
            LOGGER.error("OBD adapter connection failed: %s", error)
            raise

    async def disconnect(self) -> None:
        await self._drop_connection(OBDAdapterStatus.DISCONNECTED, None)

    async def _drop_connection(self, status: str, reason: str | None) -> None:
        connection = self._connection
        self._connection = None
        self._supported = []
        self.status = status
        self.last_error = reason
        if connection is not None:
            close = getattr(connection, "close", None)
            if callable(close):
                await asyncio.to_thread(close)

    async def reconnect(
        self,
        max_attempts: int = 3,
        initial_delay_s: float = 0.5,
    ) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least one")
        if initial_delay_s < 0:
            raise ValueError("initial_delay_s cannot be negative")
        await self.disconnect()
        for attempt in range(max_attempts):
            try:
                await self.connect()
                return
            except (ConnectionError, OSError):
                if attempt + 1 == max_attempts:
                    raise
                await asyncio.sleep(initial_delay_s * (2**attempt))

    async def stream(self) -> AsyncIterator[list[TelemetryRecord]]:
        if not self.connected:
            raise RuntimeError("OBD adapter is not connected")
        if not self._supported:
            raise RuntimeError("Vehicle reported no supported parameters in the polling map")

        try:
            while self.connected:
                connection = self._connection
                if connection is None:
                    break
                is_connected = getattr(connection, "is_connected")
                if not await asyncio.to_thread(is_connected):
                    raise ConnectionError("OBD connection was lost while polling")

                timestamp = datetime.now(timezone.utc)
                batch: list[TelemetryRecord] = []
                for parameter, command, unit in self._supported:
                    record_unit = RECORD_UNITS.get(unit, unit)
                    response = await asyncio.to_thread(connection.query, command)
                    if response is None or self._response_is_null(response):
                        batch.append(
                            TelemetryRecord(
                                parameter_id=parameter,
                                value=None,
                                unit=record_unit,
                                timestamp=timestamp,
                                powertrain=Powertrain.ICE,
                                source=TelemetrySource.OBD,
                                validity=TelemetryQuality.INVALID,
                                data_quality=0.0,
                            )
                        )
                        continue
                    value = self._measurement_value(response, unit)
                    quality = TelemetryQuality.VALID if value is not None else TelemetryQuality.INVALID
                    batch.append(
                        TelemetryRecord(
                            parameter_id=parameter,
                            value=value,
                            unit=record_unit,
                            timestamp=timestamp,
                            powertrain=Powertrain.ICE,
                            source=TelemetrySource.OBD,
                            validity=quality,
                            data_quality=1.0 if value is not None else 0.0,
                        )
                    )
                yield batch
                await asyncio.sleep(self.polling_interval_s)
        except Exception as error:
            await self._drop_connection(OBDAdapterStatus.ERROR, str(error))
            LOGGER.error("OBD polling stopped: %s", error)
            raise

    def _load_driver(self) -> tuple[Callable[..., object], dict[str, object]]:
        if self._driver_factory is not None and self._command_map is not None:
            return self._driver_factory, self._command_map
        try:
            import obd
        except ImportError as error:
            raise RuntimeError(
                "Live OBD support requires the optional 'hardware' dependencies. "
                "Install with `pip install -e \".[hardware]\"`."
            ) from error
        commands = {
            command_name: getattr(obd.commands, command_name, None)
            for command_name, _ in COMMANDS.values()
        }
        return obd.OBD, commands

    @staticmethod
    def _response_is_null(response: object) -> bool:
        is_null = getattr(response, "is_null", None)
        return bool(is_null()) if callable(is_null) else getattr(response, "value", None) is None

    @staticmethod
    def _measurement_value(response: object, unit: str) -> float | None:
        value = getattr(response, "value", None)
        if value is None:
            return None
        to_unit = getattr(value, "to", None)
        if callable(to_unit):
            value = to_unit(unit)
        magnitude = getattr(value, "magnitude", value)
        try:
            result = float(magnitude)
        except (TypeError, ValueError, OverflowError):
            return None
        return result if result == result and abs(result) != float("inf") else None

    @staticmethod
    def _read_optional(connection: object, method_name: str) -> str | None:
        method = getattr(connection, method_name, None)
        if not callable(method):
            return None
        value = method()
        return str(value) if value else None

    @staticmethod
    def discover_ports() -> list[str]:
        """Return serial port names; a port is not proof of OBD compatibility."""
        try:
            import serial.tools.list_ports
        except ImportError as error:
            raise RuntimeError(
                "Serial port discovery requires the optional 'hardware' dependencies."
            ) from error
        return sorted(port.device for port in serial.tools.list_ports.comports())
