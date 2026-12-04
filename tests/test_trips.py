from __future__ import annotations

from datetime import datetime, timedelta, timezone
import unittest

from fastapi.testclient import TestClient

from obd_predictive.server.api import _persist_telemetry, app
from obd_predictive.core.telemetry import Powertrain, TelemetryRecord, TelemetrySource
from obd_predictive.core.trips import calculate_trip_summary


class TripMetricTests(unittest.TestCase):
    def test_metrics_use_valid_signals_and_leave_missing_values_unavailable(self) -> None:
        start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        records = [
            TelemetryRecord(
                parameter_id=parameter,
                value=value,
                unit=unit,
                timestamp=start + timedelta(seconds=offset),
                powertrain=Powertrain.ICE,
                source=TelemetrySource.SIMULATED,
            )
            for parameter, value, unit, offset in [
                ("speed_kph", 36, "km/h", 0),
                ("speed_kph", 36, "km/h", 1),
                ("fuel_rate_lph", 3.6, "L/h", 0),
                ("fuel_rate_lph", 3.6, "L/h", 1),
            ]
        ]

        summary = calculate_trip_summary(records)

        self.assertAlmostEqual(summary.distance_km or 0, 0.01)
        self.assertAlmostEqual(summary.fuel_consumed_l or 0, 0.001)
        self.assertAlmostEqual(summary.fuel_economy_km_per_l or 0, 10)
        self.assertIsNone(summary.energy_consumed_kwh)
        self.assertIn("Energy metrics unavailable", " ".join(summary.limitations))

    def test_invalid_and_discontinuous_samples_do_not_create_distance(self) -> None:
        start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        records = [
            TelemetryRecord(
                parameter_id="speed_kph",
                value=50,
                unit="km/h",
                timestamp=start,
                powertrain=Powertrain.ICE,
                source=TelemetrySource.SIMULATED,
            ),
            TelemetryRecord(
                parameter_id="speed_kph",
                value=50,
                unit="km/h",
                timestamp=start + timedelta(seconds=11),
                powertrain=Powertrain.ICE,
                source=TelemetrySource.SIMULATED,
            ),
        ]

        summary = calculate_trip_summary(records)

        self.assertIsNone(summary.distance_km)
        self.assertEqual(summary.data_gaps, 1)

    def test_energy_and_regeneration_require_normalized_signed_power(self) -> None:
        start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        records = [
            TelemetryRecord(
                parameter_id=parameter,
                value=value,
                unit=unit,
                timestamp=start + timedelta(seconds=offset),
                powertrain=Powertrain.EV,
                source=TelemetrySource.SIMULATED,
            )
            for parameter, value, unit, offset in [
                ("speed_kph", 36, "km/h", 0),
                ("speed_kph", 36, "km/h", 1),
                ("battery_power_kw", 10, "kW", 0),
                ("battery_power_kw", -2, "kW", 1),
            ]
        ]

        summary = calculate_trip_summary(records)

        expected_discharge = 25 / 21600
        expected_regeneration = 1 / 21600
        self.assertAlmostEqual(summary.energy_consumed_kwh or 0, expected_discharge)
        self.assertAlmostEqual(summary.regenerative_energy_kwh or 0, expected_regeneration)
        self.assertAlmostEqual(summary.energy_consumption_wh_per_km or 0, expected_discharge * 1000 / 0.01)


class TripApiTests(unittest.TestCase):
    def test_trip_lifecycle_persists_samples_and_calculated_summary(self) -> None:
        start = datetime.now(timezone.utc)
        readings = []
        for parameter, value, unit in [
            ("speed_kph", 36, "km/h"),
            ("fuel_rate_lph", 3.6, "L/h"),
        ]:
            for offset in range(2):
                readings.append(
                    {
                        "vehicle_id": "demo-vehicle",
                        "parameter_id": parameter,
                        "value": value,
                        "unit": unit,
                        "timestamp": (start + timedelta(seconds=offset)).isoformat(),
                        "powertrain": "ICE",
                        "source": "SIMULATED",
                    }
                )

        with TestClient(app) as client:
            created = client.post("/api/v1/trips", json={"powertrain": "ICE"})
            trip_id = created.json()["id"]
            _persist_telemetry([TelemetryRecord(**reading) for reading in readings], trip_id)
            completed = client.post(f"/api/v1/trips/{trip_id}/end")
            restored = client.get(f"/api/v1/trips/{trip_id}")

        self.assertEqual(created.status_code, 201)
        self.assertEqual(completed.json()["status"], "COMPLETE")
        self.assertEqual(completed.json()["source"], "SIMULATED")
        self.assertAlmostEqual(completed.json()["summary"]["distance_km"], 0.01)
        self.assertAlmostEqual(completed.json()["summary"]["fuel_economy_km_per_l"], 10)
        self.assertEqual(restored.json()["id"], trip_id)
        self.assertEqual(restored.json()["summary"], completed.json()["summary"])


if __name__ == "__main__":
    unittest.main()
