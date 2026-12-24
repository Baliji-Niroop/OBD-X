"""FastAPI application for local IntelliDrive services."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Request, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, field_validator
from typing import Literal
import re

SERIAL_PORT_PATTERN = re.compile(r"^(COM\d{1,3}|/dev/[A-Za-z0-9_.\-/]+)$", re.IGNORECASE)
NETWORK_PORT_PATTERN = re.compile(r"^socket://([A-Za-z0-9.\-]+|\[[0-9A-Fa-f:]+\]):(\d{1,5})$")

from obd_predictive.acquisition.simulator_adapter import FAULT_MODES, SimulatorFaults
from obd_predictive.core.telemetry import Powertrain, TelemetryRecord, TelemetrySource
from obd_predictive.core.database import AlertRecord as StoredAlert
from obd_predictive.core.database import create_database, Vehicle, Telemetry, TripRecord
from obd_predictive.core.alerts import AlertRule, AlertSeverity, SafetyAlert, SafetyAlertEngine
from obd_predictive.core.trips import calculate_trip_summary
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from obd_predictive.paths import DATA_DIR, FRONTEND_DIST
from obd_predictive.server.acquisition import AcquisitionService, SourceError
from obd_predictive.server.pdf import render_pdf
from obd_predictive.server.report import ReportError, build_csv_report, build_live_report
from obd_predictive.server.static import mount_frontend

MAX_CSV_BYTES = 10 * 1024 * 1024


def _database_path() -> Path:
    configured = os.environ.get("OBD_X_DATABASE_PATH")
    if configured:
        return Path(configured).expanduser().resolve()
    return DATA_DIR / "intellidrive.db"


class TripStartRequest(BaseModel):
    vehicle_id: str = "demo-vehicle"
    powertrain: Powertrain


class FaultRequest(BaseModel):
    mode: str


class SourceRequest(BaseModel):
    source: Literal["simulator", "obd", "none"]
    port: str | None = None

    @field_validator("port")
    @classmethod
    def _check_port(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        value = value.strip()
        if SERIAL_PORT_PATTERN.match(value) and ".." not in value:
            return value
        network = NETWORK_PORT_PATTERN.match(value)
        if network and 0 < int(network.group(2)) <= 65535:
            return value
        raise ValueError("Use a serial port such as COM3 or /dev/ttyUSB0, or a network adapter as socket://host:port.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.faults = SimulatorFaults()
    app.state.acquisition = AcquisitionService(app.state.faults, _process_batch)
    app.state.alert_engine = SafetyAlertEngine(
        rules=[
            AlertRule(
                parameter_id="coolant_c",
                threshold=105.0,
                direction="above",
                severity=AlertSeverity.WARNING,
                explanation="Coolant temperature has exceeded 105 °C. This generic screening threshold is not a vehicle-specific service limit.",
                recommended_action="Check the vehicle-specific temperature guidance and seek inspection if it persists.",
                hysteresis=2.0,
                debounce_samples=2,
            ),
            AlertRule(
                parameter_id="rpm",
                threshold=6500.0,
                direction="above",
                severity=AlertSeverity.WARNING,
                explanation="Engine speed has exceeded 6 500 rpm. This generic screening threshold may not reflect your engine's redline.",
                recommended_action="Reduce throttle. Consult your vehicle's redline specification — it may differ from this generic threshold.",
                hysteresis=200.0,
                debounce_samples=2,
            ),
            AlertRule(
                parameter_id="voltage_v",
                threshold=11.5,
                direction="below",
                severity=AlertSeverity.WARNING,
                explanation="Control-module voltage has dropped below 11.5 V. This may indicate a charging system or battery issue.",
                recommended_action="Check the battery, alternator, and connections. Have the charging system tested if the reading persists.",
                hysteresis=0.3,
                debounce_samples=3,
            ),
            AlertRule(
                parameter_id="load_pct",
                threshold=97.0,
                direction="above",
                severity=AlertSeverity.INFO,
                explanation="Engine load is at or near 100 %. Sustained maximum load can stress engine components.",
                recommended_action="Monitor for associated high coolant temperature or abnormal fuel trim readings.",
                hysteresis=3.0,
                debounce_samples=4,
            ),
            AlertRule(
                parameter_id="stft_pct",
                threshold=25.0,
                direction="above",
                severity=AlertSeverity.INFO,
                explanation="Short-term fuel trim is unusually positive (+25 %). The ECU is adding significant extra fuel, suggesting a lean condition.",
                recommended_action="Inspect for vacuum leaks, a faulty MAF sensor, or low fuel pressure. Cross-check long-term fuel trim.",
                hysteresis=3.0,
                debounce_samples=3,
            ),
            AlertRule(
                parameter_id="battery_soc_pct",
                threshold=10.0,
                direction="below",
                severity=AlertSeverity.WARNING,
                explanation="EV battery state of charge has dropped below 10 %. Range and performance may be limited.",
                recommended_action="Connect to a charging station as soon as practical.",
                hysteresis=2.0,
                debounce_samples=2,
            ),
            AlertRule(
                parameter_id="battery_temp_c",
                threshold=45.0,
                direction="above",
                severity=AlertSeverity.WARNING,
                explanation="EV battery temperature has exceeded 45 °C. This generic threshold does not reflect your pack's thermal management limit.",
                recommended_action="Reduce charging rate or load. Allow the pack to cool. Seek inspection if the reading persists.",
                hysteresis=2.0,
                debounce_samples=2,
            ),
        ]
    )
    app.state.database_engine, app.state.database_sessions = create_database(
        _database_path()
    )
    with app.state.database_sessions() as session:
        vehicle = session.scalar(select(Vehicle).where(Vehicle.id == "demo-vehicle"))
        if vehicle is None:
            session.add(Vehicle(id="demo-vehicle", name="OBD-X EX1", powertrain="ICE"))
            session.commit()
    yield
    await app.state.acquisition.shutdown()
    app.state.database_engine.dispose()


app = FastAPI(
    title="OBD-X API",
    version="1.1.0",
    description="Local dual-powertrain vehicle monitoring and screening API.",
    lifespan=lifespan,
)

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "product": "OBD-X"}


@app.get("/api/v1/simulator/fault")
async def get_fault() -> dict[str, str | list[str]]:
    return {"mode": app.state.faults.mode, "modes": list(FAULT_MODES)}


@app.post("/api/v1/simulator/fault")
async def set_fault(request: FaultRequest) -> dict[str, str | list[str]]:
    try:
        app.state.faults.set_mode(request.mode)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return {"mode": app.state.faults.mode, "modes": list(FAULT_MODES)}


@app.get("/api/v1/source")
async def get_source(rescan: bool = False) -> dict:
    return await app.state.acquisition.status(refresh_ports=rescan)


@app.post("/api/v1/source")
async def set_source(request: SourceRequest) -> dict:
    try:
        await app.state.acquisition.switch(request.source, request.port)
    except SourceError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    return await app.state.acquisition.status()


@app.get("/api/v1/vehicles")
def vehicles() -> list[dict]:
    with app.state.database_sessions() as session:
        rows = session.scalars(select(Vehicle)).all()
    return [
        {
            "id": row.id,
            "name": row.name,
            "powertrain": row.powertrain,
        }
        for row in rows
    ]


@app.get("/api/v1/telemetry/history")
def telemetry_history(
    limit: int = Query(default=100, ge=1, le=1000),
    include_simulated: bool = True,
) -> list[dict]:
    query = select(Telemetry).where(Telemetry.vehicle_id == "demo-vehicle")
    if not include_simulated:
        query = query.where(Telemetry.source != TelemetrySource.SIMULATED.value)
    with app.state.database_sessions() as session:
        rows = session.scalars(query.order_by(Telemetry.timestamp.desc()).limit(limit)).all()
    return [
        {
            "vehicle_id": row.vehicle_id,
            "parameter_id": row.parameter_id,
            "value": row.value,
            "unit": row.unit,
            "timestamp": row.timestamp.isoformat(),
            "powertrain": row.powertrain,
            "source": row.source,
            "validity": row.validity,
            "data_quality": row.data_quality,
        }
        for row in reversed(rows)
    ]


def _live_report(powertrain: Powertrain, window_minutes: int) -> dict:
    since = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)
    with app.state.database_sessions() as session:
        rows = session.scalars(
            select(Telemetry)
            .where(
                Telemetry.vehicle_id == "demo-vehicle",
                Telemetry.powertrain == powertrain.value,
                Telemetry.timestamp >= since,
            )
            .order_by(Telemetry.timestamp)
        ).all()
    return build_live_report(rows, powertrain.value)


def _pdf_response(report: dict, stem: str) -> Response:
    safe = re.sub(r"[^A-Za-z0-9._-]+", "-", stem).strip("-.") or "report"
    return Response(
        content=render_pdf(report),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe}-report.pdf"'},
    )


async def _read_csv_body(request: Request) -> bytes:
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail="CSV files are limited to 10 MB.")
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > MAX_CSV_BYTES:
            raise HTTPException(status_code=413, detail="CSV files are limited to 10 MB.")
    if not body:
        raise HTTPException(status_code=422, detail="The upload was empty.")
    return bytes(body)


async def _csv_report(request: Request, filename: str) -> dict:
    body = await _read_csv_body(request)
    try:
        return await asyncio.to_thread(build_csv_report, body, filename)
    except ReportError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/api/v1/report")
def live_report(
    powertrain: Powertrain = Powertrain.ICE,
    window_minutes: int = Query(default=10, ge=1, le=240),
) -> dict:
    return _live_report(powertrain, window_minutes)


@app.get("/api/v1/report.pdf")
def live_report_pdf(
    powertrain: Powertrain = Powertrain.ICE,
    window_minutes: int = Query(default=10, ge=1, le=240),
) -> Response:
    report = _live_report(powertrain, window_minutes)
    if not report["available"]:
        raise HTTPException(status_code=409, detail=report["reason"])
    return _pdf_response(report, f"obd-x-live-{datetime.now():%Y%m%d-%H%M%S}")


@app.post("/api/v1/analyze/csv")
async def analyze_csv(request: Request, filename: str = "upload.csv") -> dict:
    return await _csv_report(request, filename)


@app.post("/api/v1/analyze/csv.pdf")
async def analyze_csv_pdf(request: Request, filename: str = "upload.csv") -> Response:
    report = await _csv_report(request, filename)
    return await asyncio.to_thread(_pdf_response, report, Path(filename).stem)


@app.get("/api/v1/alerts")
def alerts(
    include_acknowledged: bool = True,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    with app.state.database_sessions() as session:
        query = select(StoredAlert).where(StoredAlert.vehicle_id == "demo-vehicle")
        if not include_acknowledged:
            query = query.where(StoredAlert.acknowledged.is_(False))
        rows = session.scalars(query.order_by(StoredAlert.timestamp.desc()).limit(limit)).all()
    return [
        {
            "id": row.id,
            "alert_id": row.alert_id,
            "parameter_id": row.parameter_id,
            "timestamp": row.timestamp.isoformat(),
            "severity": row.severity,
            "measured_value": row.measured_value,
            "unit": row.unit,
            "threshold": row.threshold,
            "explanation": row.explanation,
            "evidence": row.evidence,
            "recommended_action": row.recommended_action,
            "data_source": row.data_source,
            "confidence": row.confidence,
            "acknowledged": row.acknowledged,
        }
        for row in rows
    ]


@app.post("/api/v1/alerts/evaluate")
def evaluate_alerts(records: list[TelemetryRecord]) -> list[dict]:
    generated = app.state.alert_engine.evaluate(records)
    _persist_alerts(generated)
    return [
        {
            "alert_id": alert.alert_id,
            "parameter_id": alert.parameter_id,
            "timestamp": alert.timestamp.isoformat(),
            "severity": alert.severity.value,
            "measured_value": alert.measured_value,
            "unit": alert.unit,
            "threshold": alert.threshold,
            "explanation": alert.explanation,
            "evidence": alert.evidence,
            "recommended_action": alert.recommended_action,
            "data_source": alert.data_source,
            "confidence": alert.confidence,
        }
        for alert in generated
    ]


@app.patch("/api/v1/alerts/{alert_record_id}/acknowledge")
def acknowledge_alert(alert_record_id: int) -> dict[str, int | bool]:
    with app.state.database_sessions() as session:
        alert = session.get(StoredAlert, alert_record_id)
        if alert is None:
            raise HTTPException(status_code=404, detail="Alert not found")
        alert.acknowledged = True
        session.commit()
    return {"id": alert_record_id, "acknowledged": True}


@app.post("/api/v1/trips", status_code=201)
def start_trip(request: TripStartRequest) -> dict:
    if request.powertrain == Powertrain.UNKNOWN:
        raise HTTPException(status_code=422, detail="Powertrain must be ICE or EV")
    trip_id = str(uuid4())
    with app.state.database_sessions() as session:
        if session.get(Vehicle, request.vehicle_id) is None:
            raise HTTPException(status_code=404, detail="Vehicle not found")
        trip = TripRecord(
            id=trip_id,
            vehicle_id=request.vehicle_id,
            powertrain=request.powertrain.value,
            status="ACTIVE",
            started_at=datetime.now(timezone.utc),
            source=None,
        )
        session.add(trip)
        try:
            session.commit()
        except IntegrityError as error:
            session.rollback()
            raise HTTPException(status_code=409, detail="Vehicle already has an active trip") from error
        return _trip_response(trip)


@app.post("/api/v1/trips/{trip_id}/end")
def end_trip(trip_id: str) -> dict:
    with app.state.database_sessions() as session:
        trip = session.get(TripRecord, trip_id)
        if trip is None:
            raise HTTPException(status_code=404, detail="Trip not found")
        if trip.status != "ACTIVE":
            raise HTTPException(status_code=409, detail="Trip is already complete")
        rows = session.scalars(
            select(Telemetry)
            .where(Telemetry.trip_id == trip_id)
            .order_by(Telemetry.timestamp)
        ).all()
        records = [_telemetry_from_row(row) for row in rows]
        summary = calculate_trip_summary(records)
        sources = {row.source for row in rows}
        trip.source = "MIXED" if len(sources) > 1 else next(iter(sources), None)
        trip.ended_at = datetime.now(timezone.utc)
        trip.status = "COMPLETE"
        trip.summary = summary.model_dump(mode="json")
        session.commit()
        return _trip_response(trip)


@app.get("/api/v1/trips")
def list_trips(limit: int = Query(default=50, ge=1, le=200)) -> list[dict]:
    with app.state.database_sessions() as session:
        rows = session.scalars(
            select(TripRecord)
            .where(TripRecord.vehicle_id == "demo-vehicle")
            .order_by(TripRecord.started_at.desc())
            .limit(limit)
        ).all()
    return [_trip_response(row) for row in rows]


@app.get("/api/v1/trips/{trip_id}")
def get_trip(trip_id: str) -> dict:
    with app.state.database_sessions() as session:
        trip = session.get(TripRecord, trip_id)
        if trip is None:
            raise HTTPException(status_code=404, detail="Trip not found")
        return _trip_response(trip)


def _trip_response(trip: TripRecord) -> dict:
    return {
        "id": trip.id,
        "vehicle_id": trip.vehicle_id,
        "powertrain": trip.powertrain,
        "status": trip.status,
        "started_at": trip.started_at.isoformat(),
        "ended_at": trip.ended_at.isoformat() if trip.ended_at else None,
        "source": trip.source,
        "summary": trip.summary,
    }


def _telemetry_from_row(row: Telemetry) -> TelemetryRecord:
    return TelemetryRecord(
        vehicle_id=row.vehicle_id,
        parameter_id=row.parameter_id,
        parameter_name=row.parameter_name,
        value=row.value,
        unit=row.unit,
        timestamp=row.timestamp,
        powertrain=Powertrain(row.powertrain),
        source=TelemetrySource(row.source),
        adapter_id=row.adapter_id,
        validity=row.validity,
        data_quality=row.data_quality,
        acquisition_status=row.acquisition_status or "RECEIVED",
        raw_value=row.raw_value,
        diagnostic_metadata=row.diagnostic_metadata or {},
    )


def _persist_telemetry(
    records: list[TelemetryRecord],
    trip_id: str | None = None,
) -> None:
    with app.state.database_sessions() as session:
        for record in records:
            session.add(
                Telemetry(
                    vehicle_id=record.vehicle_id,
                    parameter_id=record.parameter_id,
                    parameter_name=record.parameter_name,
                    value=record.value,
                    unit=record.unit,
                    timestamp=record.timestamp,
                    powertrain=record.powertrain.value,
                    source=record.source.value,
                    adapter_id=record.adapter_id,
                    validity=record.validity.value,
                    data_quality=record.data_quality,
                    acquisition_status=record.acquisition_status.value,
                    raw_value=str(record.raw_value) if record.raw_value is not None else None,
                    diagnostic_metadata=record.diagnostic_metadata,
                    trip_id=trip_id,
                )
            )
        session.commit()


def _persist_alerts(alerts: list[SafetyAlert]) -> None:
    if not alerts:
        return
    with app.state.database_sessions() as session:
        for alert in alerts:
            session.add(
                StoredAlert(
                    vehicle_id="demo-vehicle",
                    alert_id=alert.alert_id,
                    parameter_id=alert.parameter_id,
                    timestamp=alert.timestamp,
                    severity=alert.severity.value,
                    measured_value=alert.measured_value,
                    unit=alert.unit,
                    threshold=alert.threshold,
                    explanation=alert.explanation,
                    evidence=alert.evidence,
                    recommended_action=alert.recommended_action,
                    data_source=alert.data_source,
                    confidence=alert.confidence,
                    acknowledged=False,
                )
            )
        session.commit()


def _active_trip_id(powertrain: Powertrain) -> str | None:
    with app.state.database_sessions() as session:
        return session.scalar(
            select(TripRecord.id).where(
                TripRecord.vehicle_id == "demo-vehicle",
                TripRecord.status == "ACTIVE",
                TripRecord.powertrain == powertrain.value,
            )
        )


async def _process_batch(batch: list[TelemetryRecord], powertrain: Powertrain) -> None:
    trip_id = await asyncio.to_thread(_active_trip_id, powertrain)
    await asyncio.to_thread(_persist_telemetry, batch, trip_id)
    generated = app.state.alert_engine.evaluate(batch)
    await asyncio.to_thread(_persist_alerts, generated)


@app.websocket("/ws/telemetry")
async def telemetry_socket(websocket: WebSocket) -> None:
    origin = websocket.headers.get("origin")
    if origin is not None and origin not in ALLOWED_ORIGINS:
        await websocket.close(code=1008, reason="Origin not allowed")
        return
    raw_powertrain = websocket.query_params.get("powertrain", Powertrain.ICE.value)
    try:
        powertrain = Powertrain(raw_powertrain.upper())
    except ValueError:
        await websocket.close(code=1008, reason="Unsupported powertrain")
        return
    if powertrain == Powertrain.UNKNOWN:
        await websocket.close(code=1008, reason="Powertrain must be ICE or EV")
        return

    await websocket.accept()
    service: AcquisitionService = app.state.acquisition
    queue = await service.subscribe(powertrain)
    async def wait_for_disconnect() -> None:
        while (await websocket.receive())["type"] != "websocket.disconnect":
            pass

    disconnect = asyncio.create_task(wait_for_disconnect())
    try:
        while True:
            batch = asyncio.create_task(queue.get())
            done, _ = await asyncio.wait({batch, disconnect}, return_when=asyncio.FIRST_COMPLETED)
            if disconnect in done:
                batch.cancel()
                break
            await websocket.send_json([record.model_dump(mode="json") for record in batch.result()])
    except Exception:
        pass
    finally:
        disconnect.cancel()
        cleanup = asyncio.ensure_future(service.unsubscribe(powertrain, queue))
        await asyncio.shield(cleanup)


def run() -> None:
    """Start the local FastAPI server for the Windows launcher."""
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)


mount_frontend(app, FRONTEND_DIST)
