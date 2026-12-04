"""Trip metric calculations with explicit signal and estimation boundaries."""

from __future__ import annotations

from datetime import datetime
import math

from pydantic import BaseModel

from obd_predictive.core.telemetry import TelemetryQuality, TelemetryRecord


class TripSummary(BaseModel):
    duration_s: float | None = None
    distance_km: float | None = None
    average_speed_kph: float | None = None
    fuel_consumed_l: float | None = None
    fuel_economy_km_per_l: float | None = None
    energy_consumed_kwh: float | None = None
    energy_consumption_wh_per_km: float | None = None
    regenerative_energy_kwh: float | None = None
    data_gaps: int = 0
    limitations: list[str]


def calculate_trip_summary(
    records: list[TelemetryRecord],
    max_sample_gap_s: float = 10.0,
) -> TripSummary:
    """Calculate only metrics supported by valid, timestamped sensor records."""
    if max_sample_gap_s <= 0:
        raise ValueError("max_sample_gap_s must be greater than zero")

    valid_records = [
        record for record in records
        if record.value is not None
        and math.isfinite(record.value)
        and record.validity == TelemetryQuality.VALID
    ]
    limitations: list[str] = []
    if not valid_records:
        return TripSummary(
            limitations=["No valid telemetry samples were recorded."],
        )

    timestamps = [record.timestamp for record in valid_records]
    duration_s = max(0.0, (max(timestamps) - min(timestamps)).total_seconds())

    speed_samples = _samples_for(records, "speed_kph", "km/h")
    distance_km, covered_s, gaps = _integrate(speed_samples, max_sample_gap_s, "speed")
    if distance_km is None:
        limitations.append("Distance unavailable: valid vehicle-speed samples are required.")
    average_speed = distance_km / (covered_s / 3600) if distance_km is not None and covered_s > 0 else None
    if average_speed is None:
        limitations.append("Average speed unavailable: no continuous valid speed interval was available.")

    fuel_samples = _samples_for(records, "fuel_rate_lph", "L/h")
    fuel_consumed, _, fuel_gaps = _integrate(fuel_samples, max_sample_gap_s, "rate")
    fuel_economy = (
        distance_km / fuel_consumed
        if distance_km is not None and fuel_consumed is not None and fuel_consumed > 0
        else None
    )
    if fuel_consumed is None:
        limitations.append("Fuel consumption unavailable: a valid fuel-rate signal was not recorded.")
    elif fuel_economy is None:
        limitations.append("Fuel economy unavailable: valid distance and fuel consumption are both required.")

    power_samples = _samples_for(records, "battery_power_kw", "kW")
    energy_consumed, _, power_gaps = _integrate(power_samples, max_sample_gap_s, "positive_power")
    regenerative_energy, _, _ = _integrate(power_samples, max_sample_gap_s, "negative_power")
    energy_rate = (
        energy_consumed * 1000 / distance_km
        if energy_consumed is not None and distance_km is not None and distance_km > 0
        else None
    )
    if energy_consumed is None:
        limitations.append(
            "Energy metrics unavailable: a normalized battery_power_kw signal was not recorded."
        )
    elif energy_rate is None:
        limitations.append("Energy per distance unavailable: valid distance is required.")

    return TripSummary(
        duration_s=duration_s,
        distance_km=distance_km,
        average_speed_kph=average_speed,
        fuel_consumed_l=fuel_consumed,
        fuel_economy_km_per_l=fuel_economy,
        energy_consumed_kwh=energy_consumed,
        energy_consumption_wh_per_km=energy_rate,
        regenerative_energy_kwh=regenerative_energy,
        data_gaps=gaps + fuel_gaps + power_gaps,
        limitations=limitations,
    )


def _samples_for(
    records: list[TelemetryRecord],
    parameter_id: str,
    expected_unit: str,
) -> list[tuple[datetime, float]]:
    by_timestamp: dict[datetime, float] = {}
    for record in records:
        if (
            record.parameter_id == parameter_id
            and record.unit == expected_unit
            and record.value is not None
            and math.isfinite(record.value)
            and record.validity == TelemetryQuality.VALID
            and (parameter_id == "battery_power_kw" or record.value >= 0)
        ):
            by_timestamp[record.timestamp] = record.value
    return sorted(by_timestamp.items(), key=lambda sample: sample[0])


def _integrate(
    samples: list[tuple[datetime, float]],
    max_sample_gap_s: float,
    method: str,
) -> tuple[float | None, float, int]:
    if len(samples) < 2:
        return None, 0.0, 0

    total = 0.0
    covered_s = 0.0
    gaps = 0
    for (time_a, value_a), (time_b, value_b) in zip(samples, samples[1:]):
        interval_s = (time_b - time_a).total_seconds()
        if interval_s <= 0:
            continue
        if interval_s > max_sample_gap_s:
            gaps += 1
            continue
        if method == "speed":
            total += ((value_a + value_b) / 2) * interval_s / 3600
        elif method == "rate":
            total += ((value_a + value_b) / 2) * interval_s / 3600
        elif method == "positive_power":
            if value_a >= 0 and value_b >= 0:
                total += ((value_a + value_b) / 2) * interval_s / 3600
            elif value_a > 0 > value_b:
                positive_interval_s = interval_s * value_a / (value_a - value_b)
                total += 0.5 * value_a * positive_interval_s / 3600
            elif value_b > 0 > value_a:
                positive_interval_s = interval_s * value_b / (value_b - value_a)
                total += 0.5 * value_b * positive_interval_s / 3600
        elif method == "negative_power":
            if value_a <= 0 and value_b <= 0:
                total += ((-value_a - value_b) / 2) * interval_s / 3600
            elif value_a > 0 > value_b:
                negative_interval_s = interval_s * -value_b / (value_a - value_b)
                total += 0.5 * -value_b * negative_interval_s / 3600
            elif value_b > 0 > value_a:
                negative_interval_s = interval_s * -value_a / (value_b - value_a)
                total += 0.5 * -value_a * negative_interval_s / 3600
        else:
            raise ValueError(f"Unknown integration method: {method}")
        covered_s += interval_s
    if covered_s == 0:
        return None, 0.0, gaps
    return total, covered_s, gaps
