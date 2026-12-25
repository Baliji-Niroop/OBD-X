from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from obd_predictive.acquisition.simulator_adapter import _ice_values
from obd_predictive.server.api import app
from obd_predictive.server.report import MIN_SAMPLES, build_live_report


@dataclass
class Row:
    parameter_id: str
    value: float | None
    timestamp: datetime
    source: str = "SIMULATED"


def _rows(count: int, coolant: float) -> list[Row]:
    start = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
    rows: list[Row] = []
    for index in range(count):
        ts = start + timedelta(seconds=index)
        rows += [
            Row("speed_kph", 50.0, ts),
            Row("rpm", 1500.0, ts),
            Row("coolant_c", coolant, ts),
            Row("voltage_v", 14.2, ts),
            Row("stft_pct", 1.0, ts),
            Row("ltft_pct", 0.5, ts),
            Row("load_pct", 30.0, ts),
        ]
    return rows


def test_report_needs_minimum_samples() -> None:
    report = build_live_report(_rows(MIN_SAMPLES - 1, 92.0), "ICE")
    assert report["available"] is False
    assert str(MIN_SAMPLES) in report["reason"]


def test_report_not_configured_for_ev() -> None:
    report = build_live_report(_rows(60, 92.0), "EV")
    assert report["available"] is False


def test_healthy_log_scores_good() -> None:
    report = build_live_report(_rows(60, 92.0), "ICE")
    assert report["available"] is True
    assert report["window"]["samples"] == 60
    assert report["scores"]["Cooling"] == 100
    assert report["synthetic"] is True
    assert "HEALTH SCORES" in report["report_text"]


def test_overheating_log_lowers_cooling_score() -> None:
    report = build_live_report(_rows(60, 117.0), "ICE")
    assert report["scores"]["Cooling"] < 100
    assert any(finding["system"] == "Cooling" for finding in report["findings"])
    assert report["overall"] == {"score": 64, "label": "POOR"}


def test_report_endpoint_without_data() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/report", params={"powertrain": "ICE"})
    assert response.status_code == 200
    assert response.json()["available"] is False


def test_simulated_rough_idle_is_stationary_and_reported() -> None:
    start = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
    rows: list[Row] = []
    for index in range(90):
        values = _ice_values(index, "rough_idle", index)
        assert values["speed_kph"][0] == 0
        rows += [Row(key, value, start + timedelta(seconds=index)) for key, (value, _unit) in values.items()]

    report = build_live_report(rows, "ICE")

    assert report["scores"]["Engine / Idle"] < 100
    assert any(finding["system"] == "Engine / Idle" for finding in report["findings"])
