"""Unified vehicle telemetry models shared by ICE and EV adapters."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Powertrain(str, Enum):
    ICE = "ICE"
    EV = "EV"
    UNKNOWN = "UNKNOWN"


class TelemetrySource(str, Enum):
    CSV = "CSV"
    REPLAY = "REPLAY"
    SIMULATED = "SIMULATED"
    OBD = "OBD"
    CAN = "CAN"
    UNSUPPORTED = "UNSUPPORTED"


class TelemetryQuality(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    STALE = "STALE"
    UNSUPPORTED = "UNSUPPORTED"
    ESTIMATED = "ESTIMATED"


class AcquisitionStatus(str, Enum):
    RECEIVED = "RECEIVED"
    MISSING = "MISSING"
    UNSUPPORTED = "UNSUPPORTED"
    ERROR = "ERROR"


class TelemetryRecord(BaseModel):
    """One timestamped measurement or explicit unsupported parameter."""

    model_config = ConfigDict(extra="forbid")

    vehicle_id: str = "demo-vehicle"
    parameter_id: str
    parameter_name: str | None = None
    value: float | None = None
    unit: str | None = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    powertrain: Powertrain = Powertrain.UNKNOWN
    source: TelemetrySource
    adapter_id: str | None = None
    validity: TelemetryQuality = TelemetryQuality.VALID
    data_quality: float = Field(default=1.0, ge=0.0, le=1.0)
    acquisition_status: AcquisitionStatus = AcquisitionStatus.RECEIVED
    raw_value: str | int | float | None = None
    diagnostic_metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_supported_value(self) -> "TelemetryRecord":
        if self.validity == TelemetryQuality.UNSUPPORTED:
            self.value = None
            self.unit = None
            self.acquisition_status = AcquisitionStatus.UNSUPPORTED
        elif self.validity == TelemetryQuality.INVALID:
            self.value = None
            self.acquisition_status = AcquisitionStatus.ERROR
        return self
