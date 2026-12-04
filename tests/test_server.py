from __future__ import annotations

import asyncio
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
import time

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from obd_predictive.core.database import Telemetry
from obd_predictive.core.telemetry import Powertrain, TelemetryRecord, TelemetrySource
from obd_predictive.server import api
from obd_predictive.server.api import MAX_CSV_BYTES, app
from obd_predictive.server.static import mount_frontend

SESSION_5 = Path(__file__).resolve().parents[1] / "data" / "sample" / "session_5.csv"


class FakeObd:
    """Stands in for a physical ELM327 adapter."""

    adapter_name = "COM9"
    protocol = "ISO 15765-4"

    def __init__(self, port: str | None = None, fail: bool = False) -> None:
        self.port = port
        self.fail = fail
        self.connected = False
        self.opened = 0

    async def connect(self) -> None:
        if self.fail:
            raise ConnectionError("no adapter answered on this port")
        self.connected = True
        self.opened += 1

    async def disconnect(self) -> None:
        self.connected = False

    async def stream(self):
        value = 1000.0
        while self.connected:
            now = datetime.now(timezone.utc)
            yield [
                TelemetryRecord(
                    parameter_id=parameter,
                    value=value,
                    unit=unit,
                    timestamp=now,
                    powertrain=Powertrain.ICE,
                    source=TelemetrySource.OBD,
                )
                for parameter, unit in (("rpm", "rpm"), ("coolant_c", "°C"), ("speed_kph", "km/h"))
            ]
            value += 10
            await asyncio.sleep(0.05)


def _seed_live_rows(count: int = 60, coolant: float = 92.0) -> None:
    start = datetime.now(timezone.utc) - timedelta(seconds=count + 5)
    records = []
    for index in range(count):
        stamp = start + timedelta(seconds=index)
        for parameter, value, unit in (
            ("speed_kph", 50.0, "km/h"),
            ("rpm", 1500.0, "rpm"),
            ("coolant_c", coolant, "°C"),
            ("voltage_v", 14.2, "V"),
            ("stft_pct", 1.0, "%"),
            ("ltft_pct", 0.5, "%"),
            ("load_pct", 30.0, "%"),
        ):
            records.append(
                TelemetryRecord(
                    parameter_id=parameter,
                    value=value,
                    unit=unit,
                    timestamp=stamp,
                    powertrain=Powertrain.ICE,
                    source=TelemetrySource.SIMULATED,
                )
            )
    api._persist_telemetry(records)


def _wait_for(check, timeout: float = 3.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if check():
            return True
        time.sleep(0.02)
    return False


def test_two_sockets_share_one_acquisition_and_one_row_per_sample() -> None:
    with TestClient(app) as client:
        with client.websocket_connect("/ws/telemetry?powertrain=ICE") as first:
            with client.websocket_connect("/ws/telemetry?powertrain=ICE") as second:
                batch_one = first.receive_json()
                batch_two = second.receive_json()
        with app.state.database_sessions() as session:
            rows = session.scalars(select(Telemetry)).all()

    assert batch_one and batch_two
    assert batch_one[0]["timestamp"] == batch_two[0]["timestamp"] or len(batch_two) == len(batch_one)
    duplicates = [key for key, count in Counter((row.timestamp, row.parameter_id) for row in rows).items() if count > 1]
    assert rows
    assert duplicates == []


def test_failed_obd_switch_returns_409_and_keeps_simulator() -> None:
    with TestClient(app) as client:
        app.state.acquisition.obd_factory = lambda port: FakeObd(port, fail=True)
        response = client.post("/api/v1/source", json={"source": "obd", "port": "COM9"})
        status = client.get("/api/v1/source").json()

    assert response.status_code == 409
    assert "no adapter answered" in response.json()["detail"]
    assert status["active"] == "simulator"
    assert status["state"] == "connected"


def test_obd_without_support_installed_is_reported_not_crashed(monkeypatch) -> None:
    monkeypatch.setattr("obd_predictive.server.acquisition.obd_support", lambda: (False, "python-OBD is not installed."))
    with TestClient(app) as client:
        status = client.get("/api/v1/source").json()
        response = client.post("/api/v1/source", json={"source": "obd"})

    assert status["obd"] == {"available": False, "reason": "python-OBD is not installed.", "ports": [], "selected_port": None}
    assert response.status_code == 409
    assert response.json()["detail"] == "python-OBD is not installed."


def test_obd_adapter_streams_through_the_acquisition_loop() -> None:
    adapters: list[FakeObd] = []

    def factory(port: str | None) -> FakeObd:
        adapters.append(FakeObd(port))
        return adapters[-1]

    with TestClient(app) as client:
        app.state.acquisition.obd_factory = factory
        client.post("/api/v1/trips", json={"powertrain": "ICE"})
        switched = client.post("/api/v1/source", json={"source": "obd", "port": "COM9"})
        with client.websocket_connect("/ws/telemetry?powertrain=ICE") as socket:
            first = socket.receive_json()
            second = socket.receive_json()
        stored = client.get("/api/v1/telemetry/history?limit=50").json()
        back = client.post("/api/v1/source", json={"source": "simulator"})

    assert switched.status_code == 200
    assert switched.json()["active"] == "obd"
    assert switched.json()["obd"]["selected_port"] == "COM9"
    assert {record["parameter_id"] for record in first} == {"rpm", "coolant_c", "speed_kph"}
    assert all(record["source"] == "OBD" for record in first + second)
    assert second[0]["value"] > first[0]["value"]
    assert stored and all(row["source"] == "OBD" for row in stored)
    assert adapters[0].opened == 1
    assert adapters[0].connected is False
    assert back.json()["active"] == "simulator"


def test_obd_view_for_ev_receives_no_data_and_explains_why() -> None:
    with TestClient(app) as client:
        app.state.acquisition.obd_factory = lambda port: FakeObd(port)
        client.post("/api/v1/source", json={"source": "obd"})
        with client.websocket_connect("/ws/telemetry?powertrain=EV"):
            explained = _wait_for(lambda: "electric" in client.get("/api/v1/source").json()["detail"])
        with app.state.database_sessions() as session:
            rows = session.scalars(select(Telemetry).where(Telemetry.powertrain == "EV")).all()

    assert explained
    assert rows == []


def test_live_report_has_chart_series_and_pdf() -> None:
    with TestClient(app) as client:
        empty = client.get("/api/v1/report.pdf")
        _seed_live_rows()
        report = client.get("/api/v1/report", params={"powertrain": "ICE"}).json()
        pdf = client.get("/api/v1/report.pdf", params={"powertrain": "ICE"})

    assert empty.status_code == 409
    assert report["available"] is True
    assert report["scores"]["Cooling"] == 100
    assert report["synthetic"] is True
    assert len(report["series"]["coolant_c"]["points"]) == 60
    assert report["series"]["coolant_c"]["unit"] == "°C"
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert "attachment" in pdf.headers["content-disposition"]
    assert pdf.content.startswith(b"%PDF")


def test_csv_analysis_scores_overheating_session_and_downsamples_series() -> None:
    body = SESSION_5.read_bytes()
    with TestClient(app) as client:
        response = client.post("/api/v1/analyze/csv", params={"filename": "session_5.csv"}, content=body)
        pdf = client.post("/api/v1/analyze/csv.pdf", params={"filename": "session_5.csv"}, content=body)

    report = response.json()
    assert response.status_code == 200
    assert report["source_name"] == "session_5.csv"
    assert report["sources"] == ["CSV"]
    assert report["window"] == {"start": None, "end": None, "samples": 900}
    assert report["scores"]["Charging / Battery"] < 100
    assert report["scores"]["Fuel system"] < 100
    assert {"Charging / Battery", "Fuel system"} <= {finding["system"] for finding in report["findings"]}
    assert report["overall"]["score"] < 100
    assert report["synthetic"] is True
    assert all(len(item["points"]) <= 300 for item in report["series"].values())
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")
    assert "session_5-report.pdf" in pdf.headers["content-disposition"]


def test_csv_analysis_flags_overheating_in_cooling_system() -> None:
    rows = ["Seconds,Engine RPM(rpm),Engine Coolant Temperature(°C),Control module voltage(V)"]
    rows += [f"{second},1500,{118 + second % 3},14.2" for second in range(120)]
    body = "\n".join(rows).encode("utf-8")
    with TestClient(app) as client:
        response = client.post("/api/v1/analyze/csv", params={"filename": "hot.csv"}, content=body)

    report = response.json()
    assert response.status_code == 200
    assert report["scores"]["Cooling"] < 100
    assert any(finding["system"] == "Cooling" and finding["severity"] == "critical" for finding in report["findings"])
    assert report["synthetic"] is False


def test_csv_upload_rejects_oversized_garbage_and_empty_bodies() -> None:
    with TestClient(app) as client:
        oversized = client.post("/api/v1/analyze/csv", content=b"a" * (MAX_CSV_BYTES + 1))
        garbage = client.post("/api/v1/analyze/csv", params={"filename": "x.csv"}, content=b"\x00\x01\x02 not a log")
        unsupported = client.post("/api/v1/analyze/csv", params={"filename": "x.csv"}, content=b"name,color\nbob,red\n")
        empty = client.post("/api/v1/analyze/csv", content=b"")

    assert oversized.status_code == 413
    assert garbage.status_code == 422
    assert unsupported.status_code == 422
    assert "recognized" in unsupported.json()["detail"]
    assert empty.status_code == 422


def test_static_mount_serves_ui_without_shadowing_api(tmp_path) -> None:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<html>OBD-X UI</html>", encoding="utf-8")
    (dist / "assets" / "app.js").write_text("console.log(1)", encoding="utf-8")

    sample = FastAPI()

    @sample.get("/api/ping")
    def ping() -> dict[str, bool]:
        return {"ok": True}

    assert mount_frontend(sample, dist) is True
    client = TestClient(sample)

    assert client.get("/api/ping").json() == {"ok": True}
    assert client.get("/api/missing").status_code == 404
    assert client.get("/assets/missing.js").status_code == 404
    assert "OBD-X UI" in client.get("/").text
    assert "OBD-X UI" in client.get("/reports").text
    assert client.get("/assets/app.js").text == "console.log(1)"


def test_static_mount_is_skipped_without_a_build(tmp_path) -> None:
    assert mount_frontend(FastAPI(), tmp_path / "missing") is False


def test_source_port_must_be_a_serial_device_or_network_adapter() -> None:
    with TestClient(app) as client:
        app.state.acquisition.obd_factory = lambda port: FakeObd(port)
        bad = [
            client.post("/api/v1/source", json={"source": "obd", "port": value})
            for value in ("spy://COM3?file=out.txt", "socket://host", "socket://host:99999", "C:/x")
        ]
        good = [
            client.post("/api/v1/source", json={"source": "obd", "port": value})
            for value in ("COM3", "/dev/ttyUSB0", "socket://192.168.0.10:35000", "")
        ]

    assert [response.status_code for response in bad] == [422, 422, 422, 422]
    assert [response.status_code for response in good] == [200, 200, 200, 200]


def test_port_scan_is_cached_until_a_rescan_is_requested() -> None:
    scans: list[int] = []

    def lister() -> list[dict[str, str]]:
        scans.append(1)
        return [{"device": "COM4", "description": "USB Serial"}]

    with TestClient(app) as client:
        service = app.state.acquisition
        service.obd_factory = lambda port: FakeObd(port)
        service.port_lister = lister
        service._ports_cache = None
        client.get("/api/v1/source")
        client.get("/api/v1/source")
        cached = len(scans)
        rescanned = client.get("/api/v1/source", params={"rescan": "true"}).json()

    assert cached == 1
    assert len(scans) == 2
    assert rescanned["obd"]["ports"] == [{"device": "COM4", "description": "USB Serial"}]


def test_history_can_exclude_simulated_rows_and_alerts_are_limited() -> None:
    with TestClient(app) as client:
        _seed_live_rows(count=3)
        everything = client.get("/api/v1/telemetry/history?limit=1000").json()
        real_only = client.get("/api/v1/telemetry/history?limit=1000&include_simulated=false").json()
        limited = client.get("/api/v1/alerts?limit=1")
        too_many = client.get("/api/v1/alerts?limit=501")

    assert everything and all(row["source"] == "SIMULATED" for row in everything)
    assert real_only == []
    assert limited.status_code == 200
    assert too_many.status_code == 422


def test_a_fresh_service_has_no_source_until_one_is_chosen() -> None:
    from obd_predictive.acquisition.simulator_adapter import SimulatorFaults
    from obd_predictive.server.acquisition import AcquisitionService

    async def scenario() -> tuple[dict, dict, dict]:
        async def ignore(batch, powertrain) -> None:
            return None

        service = AcquisitionService(SimulatorFaults(), ignore)
        fresh = await service.status()
        await service.switch("simulator")
        simulator = await service.status()
        await service.switch("none")
        cleared = await service.status()
        await service.shutdown()
        return fresh, simulator, cleared

    fresh, simulator, cleared = asyncio.run(scenario())

    assert (fresh["active"], fresh["state"]) == ("none", "idle")
    assert (simulator["active"], simulator["state"]) == ("simulator", "connected")
    assert (cleared["active"], cleared["state"]) == ("none", "idle")
