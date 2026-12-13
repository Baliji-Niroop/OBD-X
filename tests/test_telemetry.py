from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import sqlite3
import time
import unittest
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from starlette.websockets import WebSocketDisconnect

from obd_predictive.acquisition.simulator_adapter import SimulatorAdapter
from obd_predictive.acquisition.csv_adapter import CSVAdapter
from obd_predictive.acquisition.obd_adapter import OBDAdapter
from obd_predictive.acquisition.can_adapter import (
    CANAdapter,
    CANInterfaceConfig,
    CANSignalMapping,
)
from obd_predictive.acquisition.ev_adapter import EVBMSAdapter
from obd_predictive.core.alerts import AlertRule, AlertSeverity, SafetyAlertEngine
from obd_predictive.core.database import Telemetry, TripRecord, Vehicle, create_database
from obd_predictive.core.diagnostics import build_dtc_event, validate_dtc_code
from obd_predictive.core.validation import validate_record
from obd_predictive.server.api import app
from obd_predictive.core.telemetry import (
    Powertrain,
    TelemetryQuality,
    TelemetryRecord,
    TelemetrySource,
)


class FakeOBDResponse:
    def __init__(self, value: float) -> None:
        self.value = value

    def is_null(self) -> bool:
        return False


class FakeOBDConnection:
    def __init__(self) -> None:
        self.supported_commands = {"rpm", "speed"}
        self.queried: list[str] = []
        self.closed = False

    def is_connected(self) -> bool:
        return not self.closed

    def protocol_name(self) -> str:
        return "TEST_PROTOCOL"

    def query(self, command: str) -> FakeOBDResponse:
        self.queried.append(command)
        return FakeOBDResponse({"rpm": 1250, "speed": 42}[command])

    def close(self) -> None:
        self.closed = True


class FailingOBDConnection(FakeOBDConnection):
    def query(self, command: str) -> FakeOBDResponse:
        if len(self.queried) >= 2:
            self.queried.append(command)
            raise RuntimeError("serial timeout")
        return super().query(command)


class CoolantOBDConnection(FakeOBDConnection):
    def __init__(self) -> None:
        super().__init__()
        self.supported_commands = {"coolant"}

    def query(self, command: str) -> FakeOBDResponse:
        self.queried.append(command)
        return FakeOBDResponse(92.0)


class FakeCANMessage:
    arbitration_id = 0x123
    timestamp = 123.5
    data = b"\x01\x02"


class FakeCANBus:
    def __init__(self) -> None:
        self.message = FakeCANMessage()
        self.closed = False

    def recv(self, timeout: float) -> FakeCANMessage:
        return self.message

    def shutdown(self) -> None:
        self.closed = True


class FakeDBC:
    def decode_message(self, frame_id: int, data: bytes) -> dict[str, int]:
        if frame_id != 0x123 or data != b"\x01\x02":
            raise ValueError("Unexpected test frame")
        return {"SOC": 74}

    def get_message_by_frame_id(self, frame_id: int) -> object:
        if frame_id != 0x123:
            raise KeyError(frame_id)
        return type("MessageDefinition", (), {"name": "PackStatus"})()


class TelemetryTests(unittest.TestCase):
    def test_supported_and_unsupported_records(self) -> None:
        supported = TelemetryRecord(
            parameter_id="speed_kph",
            value=55,
            unit="km/h",
            powertrain=Powertrain.ICE,
            source=TelemetrySource.SIMULATED,
        )
        unsupported = TelemetryRecord(
            parameter_id="battery_soc_pct",
            unit="%",
            powertrain=Powertrain.ICE,
            source=TelemetrySource.UNSUPPORTED,
            validity=TelemetryQuality.UNSUPPORTED,
        )
        self.assertEqual(supported.value, 55)
        self.assertIsNone(unsupported.value)
        self.assertIsNone(unsupported.unit)

    def test_simulator_is_explicitly_labeled(self) -> None:
        async def collect() -> list:
            adapter = SimulatorAdapter(Powertrain.EV)
            await adapter.connect()
            batch = await anext(adapter.stream().__aiter__())
            await adapter.disconnect()
            return batch

        records = asyncio.run(collect())
        self.assertTrue(records)
        self.assertTrue(all(record.source == TelemetrySource.SIMULATED for record in records))
        self.assertTrue(all(record.powertrain == Powertrain.EV for record in records))

    def test_api_health_and_source(self) -> None:
        with TestClient(app) as client:
            health = client.get("/api/health")
            source = client.get("/api/v1/source")
            invalid_limit = client.get("/api/v1/telemetry/history?limit=0")

        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["product"], "OBD-X")
        self.assertEqual(source.json()["active"], "simulator")
        self.assertEqual(source.json()["state"], "connected")
        self.assertIn("overheat", source.json()["fault_modes"])
        self.assertEqual(invalid_limit.status_code, 422)

    def test_websocket_streams_requested_powertrain(self) -> None:
        with TestClient(app) as client:
            with client.websocket_connect("/ws/telemetry?powertrain=EV") as websocket:
                batch = websocket.receive_json()
        self.assertTrue(batch)
        self.assertTrue(all(record["powertrain"] == "EV" for record in batch))

    def test_csv_adapter_replays_recognized_signals(self) -> None:
        async def collect() -> list:
            adapter = CSVAdapter("data/sample/session_1.csv")
            await adapter.connect()
            batch = await anext(adapter.stream().__aiter__())
            await adapter.disconnect()
            return batch

        records = asyncio.run(collect())
        self.assertTrue(records)
        self.assertTrue(all(record.source.value == "REPLAY" for record in records))
        self.assertIn("rpm", {record.parameter_id for record in records})

    def test_can_and_ev_adapters_remain_safe_placeholders(self) -> None:
        can = CANAdapter(CANInterfaceConfig(channel="can0", bitrate=500_000))
        ev = EVBMSAdapter()

        async def assert_disconnected() -> None:
            with self.assertRaisesRegex(RuntimeError, "optional"):
                await can.connect()
            with self.assertRaisesRegex(RuntimeError, "not implemented"):
                await ev.connect()

        asyncio.run(assert_disconnected())

    def test_can_adapter_decodes_only_explicit_mapped_dbc_signals(self) -> None:
        bus = FakeCANBus()
        with tempfile.TemporaryDirectory() as directory:
            dbc_path = Path(directory) / "vehicle.dbc"
            dbc_path.write_text("test DBC placeholder", encoding="utf-8")
            adapter = CANAdapter(
                CANInterfaceConfig(channel="test", bitrate=500_000),
                dbc_path=dbc_path,
                signal_mappings=[
                    CANSignalMapping(
                        message_name="PackStatus",
                        signal_name="SOC",
                        parameter_id="battery_soc_pct",
                        unit="%",
                        powertrain=Powertrain.EV,
                    )
                ],
                bus_factory=lambda **_: bus,
                dbc_loader=lambda _: FakeDBC(),
            )

            async def collect() -> list:
                await adapter.connect()
                records = await anext(adapter.stream().__aiter__())
                await adapter.disconnect()
                return records

            records = asyncio.run(collect())

        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].value, 74)
        self.assertEqual(records[0].powertrain, Powertrain.EV)
        self.assertEqual(records[0].source, TelemetrySource.CAN)
        self.assertEqual(records[0].raw_value, "74")
        self.assertTrue(bus.closed)

    def test_obd_adapter_polls_only_supported_pids_off_loop(self) -> None:
        connection = FakeOBDConnection()
        command_map = {
            "RPM": "rpm",
            "SPEED": "speed",
            "COOLANT_TEMP": "coolant",
        }
        adapter = OBDAdapter(
            port="TEST",
            driver_factory=lambda **_: connection,
            command_map=command_map,
        )

        async def collect() -> list:
            await adapter.connect()
            batch = await anext(adapter.stream().__aiter__())
            await adapter.disconnect()
            return batch

        records = asyncio.run(collect())
        self.assertEqual(adapter.status, "DISCONNECTED")
        self.assertEqual(set(adapter.supported_parameters), set())
        self.assertEqual(connection.queried, ["rpm", "speed"])
        self.assertEqual(
            {record.parameter_id: record.value for record in records},
            {"rpm": 1250.0, "speed_kph": 42.0},
        )
        self.assertTrue(all(record.source == TelemetrySource.OBD for record in records))

    def test_obd_stream_failure_releases_connection_and_reports_error(self) -> None:
        connection = FailingOBDConnection()
        adapter = OBDAdapter(
            port="TEST",
            polling_interval_s=0.01,
            driver_factory=lambda **_: connection,
            command_map={"RPM": "rpm", "SPEED": "speed"},
        )

        async def collect_until_failure() -> None:
            await adapter.connect()
            stream = adapter.stream()
            await anext(stream)
            with self.assertRaisesRegex(RuntimeError, "serial timeout"):
                await anext(stream)

        asyncio.run(collect_until_failure())

        self.assertEqual(adapter.status, "ERROR")
        self.assertEqual(adapter.last_error, "serial timeout")
        self.assertFalse(adapter.connected)
        self.assertTrue(connection.closed)

    def test_obd_records_use_canonical_units(self) -> None:
        adapter = OBDAdapter(
            port="TEST",
            driver_factory=lambda **_: CoolantOBDConnection(),
            command_map={"COOLANT_TEMP": "coolant"},
        )

        async def collect() -> list:
            await adapter.connect()
            batch = await anext(adapter.stream().__aiter__())
            await adapter.disconnect()
            return batch

        (record,) = asyncio.run(collect())

        self.assertEqual(record.parameter_id, "coolant_c")
        self.assertEqual(record.unit, "°C")
        self.assertEqual(record.value, 92.0)

    def test_safety_alert_hysteresis_and_cooldown(self) -> None:
        engine = SafetyAlertEngine(
            rules=[
                AlertRule(
                    parameter_id="coolant_c",
                    threshold=105,
                    direction="above",
                    severity=AlertSeverity.WARNING,
                    explanation="Generic coolant screening threshold crossed.",
                    recommended_action="Check vehicle-specific guidance.",
                    hysteresis=5,
                )
            ],
            cooldown_s=3600,
        )
        trigger = TelemetryRecord(
            parameter_id="coolant_c",
            value=108,
            unit="°C",
            powertrain=Powertrain.ICE,
            source=TelemetrySource.SIMULATED,
        )
        below_hysteresis = TelemetryRecord(
            parameter_id="coolant_c",
            value=99,
            unit="°C",
            powertrain=Powertrain.ICE,
            source=TelemetrySource.SIMULATED,
        )

        first = engine.evaluate([trigger])
        repeated = engine.evaluate([trigger])
        cleared = engine.evaluate([below_hysteresis])
        retrigger = engine.evaluate([trigger])

        self.assertEqual(len(first), 1)
        self.assertEqual(repeated, [])
        self.assertEqual(cleared, [])
        self.assertEqual(retrigger, [])

    def test_safety_alert_reannounces_onset_suppressed_by_cooldown(self) -> None:
        engine = SafetyAlertEngine(
            rules=[
                AlertRule(
                    parameter_id="coolant_c",
                    threshold=105,
                    direction="above",
                    severity=AlertSeverity.WARNING,
                    explanation="Generic coolant screening threshold crossed.",
                    recommended_action="Check vehicle-specific guidance.",
                )
            ],
            cooldown_s=0.5,
        )

        def reading(value: float) -> list[TelemetryRecord]:
            return [
                TelemetryRecord(
                    parameter_id="coolant_c",
                    value=value,
                    unit="°C",
                    powertrain=Powertrain.ICE,
                    source=TelemetrySource.SIMULATED,
                )
            ]

        first = engine.evaluate(reading(110))
        engine.evaluate(reading(90))
        suppressed = engine.evaluate(reading(110))
        time.sleep(0.6)
        reannounced = engine.evaluate(reading(110))

        self.assertEqual(len(first), 1)
        self.assertEqual(suppressed, [])
        self.assertEqual(len(reannounced), 1)

    def test_safety_alert_debounces_threshold_crossing(self) -> None:
        engine = SafetyAlertEngine(
            rules=[
                AlertRule(
                    parameter_id="speed_kph",
                    threshold=120,
                    direction="above",
                    severity=AlertSeverity.WARNING,
                    explanation="Screening threshold crossed.",
                    recommended_action="Review speed.",
                    debounce_samples=2,
                )
            ]
        )
        record = TelemetryRecord(
            parameter_id="speed_kph",
            value=125,
            unit="km/h",
            powertrain=Powertrain.ICE,
            source=TelemetrySource.SIMULATED,
        )
        self.assertEqual(engine.evaluate([record]), [])
        self.assertEqual(len(engine.evaluate([record])), 1)

    def test_safety_alert_ignores_stale_valid_record(self) -> None:
        engine = SafetyAlertEngine(
            rules=[
                AlertRule(
                    parameter_id="coolant_c",
                    threshold=105,
                    direction="above",
                    severity=AlertSeverity.WARNING,
                    explanation="Screening threshold crossed.",
                    recommended_action="Review vehicle guidance.",
                )
            ]
        )
        stale = TelemetryRecord(
            parameter_id="coolant_c",
            value=110,
            unit="°C",
            powertrain=Powertrain.ICE,
            source=TelemetrySource.OBD,
        )
        stale.timestamp = stale.timestamp.replace(year=2000)

        self.assertEqual(engine.evaluate([stale]), [])

    def test_sqlite_database_initializes_and_accepts_history(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            engine, session_factory = create_database(Path(directory) / "intellidrive.db")
            with session_factory():
                pass
            engine.dispose()
            self.assertTrue((Path(directory) / "intellidrive.db").is_file())

    def test_sqlite_migrates_existing_telemetry_table_additively(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "old.db"
            connection = sqlite3.connect(path)
            connection.executescript(
                """
                CREATE TABLE vehicles (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    powertrain TEXT NOT NULL,
                    created_at DATETIME
                );
                CREATE TABLE telemetry (
                    id INTEGER PRIMARY KEY,
                    vehicle_id TEXT NOT NULL,
                    parameter_id TEXT NOT NULL,
                    value FLOAT,
                    unit TEXT,
                    timestamp DATETIME NOT NULL,
                    powertrain TEXT NOT NULL,
                    source TEXT NOT NULL,
                    validity TEXT NOT NULL,
                    data_quality FLOAT NOT NULL
                );
                INSERT INTO vehicles VALUES ('car', 'Old car', 'ICE', CURRENT_TIMESTAMP);
                """
            )
            connection.commit()
            connection.close()

            engine, session_factory = create_database(path)
            with session_factory() as session:
                from sqlalchemy import inspect

                columns = {
                    item["name"] for item in inspect(engine).get_columns("telemetry")
                }
                self.assertIn("adapter_id", columns)
                self.assertIn("diagnostic_metadata", columns)
                self.assertIsNotNone(session.get(Vehicle, "car"))
            engine.dispose()

    def test_api_vehicle_and_history_endpoints(self) -> None:
        with TestClient(app) as client:
            before = client.get("/api/v1/telemetry/history").json()
            with client.websocket_connect("/ws/telemetry?powertrain=ICE") as websocket:
                websocket.receive_json()
            vehicles = client.get("/api/v1/vehicles")
            history = client.get("/api/v1/telemetry/history")

        self.assertEqual(before, [])
        self.assertEqual(vehicles.status_code, 200)
        self.assertEqual(vehicles.json()[0]["id"], "demo-vehicle")
        self.assertEqual(history.status_code, 200)
        self.assertTrue(history.json())

    def test_websocket_batch_is_stored_once_and_linked_to_active_trip(self) -> None:
        with TestClient(app) as client:
            trip = client.post("/api/v1/trips", json={"powertrain": "ICE"}).json()
            with client.websocket_connect("/ws/telemetry?powertrain=ICE") as websocket:
                batch = websocket.receive_json()
            with app.state.database_sessions() as session:
                total_rows = session.scalars(select(Telemetry)).all()
                linked_rows = session.scalars(
                    select(Telemetry).where(Telemetry.trip_id == trip["id"])
                ).all()
            completed = client.post(f"/api/v1/trips/{trip['id']}/end").json()

        self.assertEqual(len(total_rows), len(batch))
        self.assertEqual(len(linked_rows), len(batch))
        self.assertEqual(completed["source"], "SIMULATED")

    def test_websocket_rejects_foreign_origin(self) -> None:
        with TestClient(app) as client:
            with self.assertRaises(WebSocketDisconnect) as rejected:
                with client.websocket_connect(
                    "/ws/telemetry?powertrain=ICE",
                    headers={"origin": "https://evil.example"},
                ) as websocket:
                    websocket.receive_json()
            with client.websocket_connect(
                "/ws/telemetry?powertrain=ICE",
                headers={"origin": "http://localhost:5173"},
            ) as websocket:
                allowed = websocket.receive_json()

        self.assertEqual(rejected.exception.code, 1008)
        self.assertTrue(allowed)

    def test_database_allows_one_active_trip_per_vehicle(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "trips.sqlite3"
            engine, sessions = create_database(database_path)
            try:
                with sessions() as session:
                    session.add(Vehicle(id="demo-vehicle", name="OBD-X EX1", powertrain="ICE"))
                    session.commit()
                    session.add(self._trip("first"))
                    session.commit()
                    session.add(self._trip("second"))
                    with self.assertRaises(IntegrityError):
                        session.commit()
                    session.rollback()
            finally:
                engine.dispose()

            reopened, _ = create_database(database_path)
            try:
                index_names = {index["name"] for index in inspect(reopened).get_indexes("trips")}
            finally:
                reopened.dispose()

        self.assertIn("uq_trips_one_active_per_vehicle", index_names)

    @staticmethod
    def _trip(trip_id: str) -> TripRecord:
        return TripRecord(
            id=trip_id,
            vehicle_id="demo-vehicle",
            powertrain="ICE",
            status="ACTIVE",
            started_at=datetime.now(timezone.utc),
        )

    def test_api_alert_evidence_history_and_acknowledgement(self) -> None:
        reading = {
            "vehicle_id": "demo-vehicle",
            "parameter_id": "coolant_c",
            "value": 108,
            "unit": "°C",
            "powertrain": "ICE",
            "source": "SIMULATED",
        }
        with TestClient(app) as client:
            first = client.post("/api/v1/alerts/evaluate", json=[reading])
            second = client.post("/api/v1/alerts/evaluate", json=[reading])
            alert_history = client.get("/api/v1/alerts?include_acknowledged=false")
            alert_id = alert_history.json()[0]["id"]
            acknowledged = client.patch(f"/api/v1/alerts/{alert_id}/acknowledge")
            active = client.get("/api/v1/alerts?include_acknowledged=false")

        self.assertEqual(first.json(), [])
        self.assertEqual(len(second.json()), 1)
        self.assertIn("screening threshold", second.json()[0]["evidence"])
        self.assertEqual(acknowledged.json()["acknowledged"], True)
        self.assertEqual(active.json(), [])

    def test_dtc_format_is_validated_without_inventing_description(self) -> None:
        self.assertTrue(validate_dtc_code("p0301"))
        self.assertFalse(validate_dtc_code("engine misfire"))
        event = build_dtc_event("P0301", "TEST_SOURCE", 0.9)
        self.assertEqual(event.code, "P0301")
        self.assertEqual(event.category, "Powertrain")
        self.assertIn("manufacturer-specific", event.description)

    def test_stale_and_invalid_records_are_distinguishable(self) -> None:
        stale = TelemetryRecord(
            parameter_id="rpm",
            value=900,
            unit="rpm",
            powertrain=Powertrain.ICE,
            source=TelemetrySource.OBD,
        )
        stale.timestamp = stale.timestamp.replace(year=2000)
        stale = validate_record(stale, stale_after_s=5)
        invalid = TelemetryRecord(
            parameter_id="rpm",
            value=float("nan"),
            unit="rpm",
            powertrain=Powertrain.ICE,
            source=TelemetrySource.OBD,
        )
        invalid = validate_record(invalid)
        self.assertEqual(stale.validity, TelemetryQuality.STALE)
        self.assertEqual(invalid.validity, TelemetryQuality.INVALID)


def test_can_decode_skips_unknown_frames():
    from datetime import datetime, timezone
    from types import SimpleNamespace

    from obd_predictive.acquisition.can_adapter import CANAdapter, CANInterfaceConfig

    class Database:
        def get_message_by_frame_id(self, frame_id):
            raise KeyError(frame_id)

    adapter = CANAdapter(CANInterfaceConfig(channel="can0", bitrate=500000))
    adapter._database = Database()
    message = SimpleNamespace(arbitration_id=0x123, data=b"\x00")
    assert adapter._decode(message, datetime.now(timezone.utc)) == []
