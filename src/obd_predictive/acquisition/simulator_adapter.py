"""Clearly labeled synthetic ICE/EV telemetry source."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import datetime, timezone
import math
import time

from obd_predictive.acquisition.base_adapter import BaseAdapter
from obd_predictive.core.telemetry import (
    Powertrain,
    TelemetryRecord,
    TelemetrySource,
)

# Engine speed per km/h with the car held in one gear: 48 km/h is about 1,900 rpm.
RPM_PER_KPH = 40.0

FAULT_MODES = ("normal", "overheat", "low_voltage", "rough_idle", "ev_degradation")


class SimulatorFaults:
    """Shared fault selection read by every running simulator stream."""

    def __init__(self) -> None:
        self.mode = "normal"
        self.started_at = time.monotonic()
        self.activated_at = self.started_at

    def set_mode(self, mode: str) -> None:
        if mode not in FAULT_MODES:
            raise ValueError(f"Unknown fault mode: {mode}")
        self.mode = mode
        self.activated_at = time.monotonic()

    def elapsed_s(self) -> float:
        return time.monotonic() - self.activated_at

    def tick(self) -> float:
        return time.monotonic() - self.started_at


def _ice_values(index: float, mode: str, elapsed_s: float) -> dict[str, tuple[float, str]]:
    coolant = 92 + 3 * math.sin(index / 18)
    voltage = 14.2 + 0.1 * math.sin(index / 15)
    stft = 1.5 * math.sin(index / 6)
    ltft = 0.5 + 0.2 * math.sin(index / 40)
    speed = 48 + 12 * math.sin(index / 10)
    rpm = speed * RPM_PER_KPH
    load = 30 + 15 * math.sin(index / 9)

    if mode == "overheat":
        coolant = 92 + min(elapsed_s * 0.4, 22) + 1.5 * math.sin(index / 18)
    elif mode == "low_voltage":
        voltage = 14.2 - min(elapsed_s * 0.1, 3.0) + 0.05 * math.sin(index / 15)
    elif mode == "rough_idle":
        speed = 0.0
        rpm = 780 + 180 * math.sin(index * 0.9)
        stft = 6 * math.sin(index / 3)
        ltft = 5.5 + 0.5 * math.sin(index / 20)
        load = 35 + 10 * math.sin(index / 3)

    return {
        "speed_kph": (speed, "km/h"),
        "rpm": (rpm, "rpm"),
        "coolant_c": (coolant, "°C"),
        "voltage_v": (voltage, "V"),
        "stft_pct": (stft, "%"),
        "ltft_pct": (ltft, "%"),
        "load_pct": (load, "%"),
    }


def _ev_values(index: float, mode: str, elapsed_s: float) -> dict[str, tuple[float, str]]:
    battery_temp = 29 + 3 * math.sin(index / 20)
    power = 10 * math.sin(index / 7)

    if mode == "overheat":
        battery_temp = 29 + min(elapsed_s * 0.3, 16) + 1.5 * math.sin(index / 20)
    elif mode == "ev_degradation":
        battery_temp = 36 + 3 * math.sin(index / 20)
        power = 4 * math.sin(index / 7)

    return {
        "speed_kph": (42 + 8 * math.sin(index / 12), "km/h"),
        "battery_soc_pct": (max(18, 78 - index * 0.02), "%"),
        "battery_temp_c": (battery_temp, "°C"),
        "battery_power_kw": (power, "kW"),
    }


class SimulatorAdapter(BaseAdapter):
    """Generate deterministic demonstration values, never real vehicle measurements."""

    def __init__(
        self,
        powertrain: Powertrain = Powertrain.ICE,
        faults: SimulatorFaults | None = None,
    ) -> None:
        self.powertrain = powertrain
        self.faults = faults or SimulatorFaults()
        self.connected = False

    async def connect(self) -> None:
        self.connected = True

    async def disconnect(self) -> None:
        self.connected = False

    async def stream(self) -> AsyncIterator[list[TelemetryRecord]]:
        while self.connected:
            index = self.faults.tick()
            timestamp = datetime.now(timezone.utc)
            mode = self.faults.mode
            elapsed_s = self.faults.elapsed_s()
            values = (
                _ev_values(index, mode, elapsed_s)
                if self.powertrain == Powertrain.EV
                else _ice_values(index, mode, elapsed_s)
            )
            records = [
                TelemetryRecord(
                    parameter_id=parameter_id,
                    value=value,
                    unit=unit,
                    timestamp=timestamp,
                    powertrain=self.powertrain,
                    source=TelemetrySource.SIMULATED,
                )
                for parameter_id, (value, unit) in values.items()
            ]
            yield records
            await asyncio.sleep(1)
