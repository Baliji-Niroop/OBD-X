"""Read-only replay adapter for OBD and CSV telemetry exports."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from obd_predictive.acquisition.base_adapter import BaseAdapter
from obd_predictive.analysis.obd_analysis import load_log
from obd_predictive.core.telemetry import Powertrain, TelemetryRecord, TelemetrySource


class CSVAdapter(BaseAdapter):
    """Replay recognized CSV columns as timestamped unified telemetry."""

    UNITS = {
        "rpm": "rpm",
        "coolant_c": "°C",
        "voltage_v": "V",
        "stft_pct": "%",
        "ltft_pct": "%",
        "load_pct": "%",
        "speed_kph": "km/h",
    }

    def __init__(self, path: str | Path, powertrain: Powertrain = Powertrain.ICE) -> None:
        self.path = Path(path)
        self.powertrain = powertrain
        self.connected = False

    async def connect(self) -> None:
        if not self.path.is_file():
            raise FileNotFoundError(f"CSV replay file does not exist: {self.path}")
        self.connected = True

    async def disconnect(self) -> None:
        self.connected = False

    async def stream(self) -> AsyncIterator[list[TelemetryRecord]]:
        if not self.connected:
            raise RuntimeError("CSV replay adapter is not connected")
        log = load_log(self.path)
        elapsed = log.frame["elapsed_s"] if "elapsed_s" in log.frame else pd.Series(
            log.frame.index,
            index=log.frame.index,
        )
        origin = datetime.now(timezone.utc)
        for index, row in log.frame.iterrows():
            if not self.connected:
                break
            offset = float(elapsed.loc[index]) if pd.notna(elapsed.loc[index]) else 0.0
            timestamp = origin + timedelta(seconds=offset)
            records = []
            for parameter_id, unit in self.UNITS.items():
                if parameter_id not in row or pd.isna(row[parameter_id]):
                    continue
                records.append(
                    TelemetryRecord(
                        parameter_id=parameter_id,
                        value=float(row[parameter_id]),
                        unit=unit,
                        timestamp=timestamp,
                        powertrain=self.powertrain,
                        source=TelemetrySource.REPLAY,
                    )
                )
            yield records
            await asyncio.sleep(0)
