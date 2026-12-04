"""Telemetry timestamp, quality, duplicate, and stale-data helpers."""

from __future__ import annotations

from datetime import datetime, timezone
import math

from obd_predictive.core.telemetry import TelemetryQuality, TelemetryRecord


def validate_record(
    record: TelemetryRecord,
    now: datetime | None = None,
    stale_after_s: float = 5.0,
    min_quality: float = 0.0,
    future_tolerance_s: float = 60.0,
) -> TelemetryRecord:
    """Update validity for stale, invalid, or low-quality measurements."""
    current = now or datetime.now(timezone.utc)
    timestamp = record.timestamp
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    age = (current - timestamp).total_seconds()

    if stale_after_s < 0 or future_tolerance_s < 0:
        raise ValueError("Freshness thresholds cannot be negative")
    if record.validity == TelemetryQuality.UNSUPPORTED:
        record.value = None
        return record
    if record.value is None or not math.isfinite(record.value):
        record.validity = TelemetryQuality.INVALID
        record.value = None
    elif age < -future_tolerance_s:
        record.validity = TelemetryQuality.INVALID
        record.value = None
    elif age > stale_after_s:
        record.validity = TelemetryQuality.STALE
    elif record.data_quality < min_quality:
        record.validity = TelemetryQuality.INVALID
        record.value = None
    return record


def is_duplicate(previous: TelemetryRecord, current: TelemetryRecord) -> bool:
    return (
        previous.vehicle_id == current.vehicle_id
        and previous.parameter_id == current.parameter_id
        and previous.value == current.value
        and previous.timestamp == current.timestamp
    )
