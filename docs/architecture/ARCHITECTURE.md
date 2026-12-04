# OBD-X architecture

OBD-X is one local, offline application. A single FastAPI process serves the
built React dashboard, the REST API and the telemetry WebSocket on
`http://127.0.0.1:8000`. Readings come from one active source at a time: the
built-in simulator or a read-only OBD-II adapter. The original Python
CSV-screening path (CLI and Streamlit) shares the same analysis code.

## Runtime paths

### Live telemetry

```text
active source (simulator or OBD-II adapter)
  -> AcquisitionService: one loop per powertrain
       -> persist once: SQLite telemetry (linked to the active trip, if any)
       -> evaluate alerts once: SQLite alerts
       -> fan out to every subscribed WebSocket
  -> /ws/telemetry -> React overview, cockpit, safety centre
```

`server/acquisition.py` owns the active source. The first WebSocket subscriber
for a powertrain starts that powertrain's loop; the last one to leave stops it.
Each loop reads the source once per sample, hands the batch to a single
handler that writes it to SQLite and evaluates the alert rules, and then puts
the batch on each subscriber's queue. A slow client's queue drops its oldest
batch, so a stalled browser tab cannot block acquisition or storage. Opening a
second tab therefore adds a subscriber but not a second writer.

### Source switching

`POST /api/v1/source` calls `AcquisitionService.switch`, which holds a lock for
the whole change:

- `simulator`: stop the loops, close any OBD-II adapter, start the simulator
  loops.
- `obd`: check that python-OBD and pyserial import, connect the adapter in a
  worker thread, and only then replace the running loops. If the connection
  fails, the adapter is closed and the request returns 409 with the reason.
  The previous source is left running. If a previous OBD-II connection was
  replaced and cannot be restored, the simulator becomes active.

While an OBD-II source is active, a lost connection puts the status in `error`
and the loop retries with a delay that grows to 10 seconds. The OBD-II source
produces `ICE` records only; an `EV` subscriber receives no data and the source
status explains why.

The simulator's waveform follows a process-wide clock (`SimulatorFaults`), so a
new stream or a page reload continues the same curves. Fault scenarios use the
time since the scenario was selected for their ramp.

### Reports

```text
GET /api/v1/report        -> stored telemetry of the last N minutes
POST /api/v1/analyze/csv  -> uploaded CSV bytes
        -> server/report.py -> analysis/obd_analysis.py (analyze_frame / analyze_log)
        -> one JSON payload: scores, findings, anomaly note, chart series, text
        -> server/pdf.py (Matplotlib) -> the .pdf variants of both endpoints
```

The live and CSV reports share one payload builder. CSV upload is read from the
raw request body (no multipart parser), limited to 10 MB, and analyzed from a
temporary directory.

### Static serving

`server/static.py` mounts `frontend/dist` at `/` after every API and WebSocket
route is registered, with an `index.html` fallback for client-side routes.
Requests under `api/` and `ws/` and requests for missing files are never
answered with the page. If `frontend/dist/index.html` does not exist, nothing is
mounted and only the API is served. The launcher rebuilds the dashboard on each
start.

In development, `npm run dev` serves the dashboard on port 5173 and calls the
API on port 8000. The API accepts the origins of both ports.

### CSV screening

```text
CSV files
  -> obd_analysis.load_log / match_columns
  -> rule findings, supported-system scores, anomaly flags, trend estimates
  -> Streamlit charts and downloads OR CLI report and dashboard image
```

Streamlit reads uploads from temporary directories and writes generated
`report.txt` and `dashboard.png` to `output/`. The CLI reads caller-supplied
paths and writes to `output/` unless `--output-dir` is supplied.

## Adapter boundary

`acquisition/` contains the simulator, CSV replay, read-only OBD-II polling,
receive-only CAN/DBC decoding, and an EV/BMS extension point. The simulator and
the OBD-II adapter are selected by the acquisition service. CAN, CSV replay and
the EV/BMS adapter are not selectable in the app; the EV/BMS adapter
deliberately raises because no OEM protocol is implemented.

An adapter class existing in source does not mean a vehicle integration is
validated. No physical OBD-II adapter has been tested; the tests inject fake
drivers. Detailed status is in [hardware integration](../hardware/HARDWARE_INTEGRATION.md)
and the [capability matrix](PARAMETER_CAPABILITY_MATRIX.md).

## Module map

| Package | Responsibility | Key files |
|---|---|---|
| `analysis/` | CSV normalization, screening rules, scores, anomalies, trends, Streamlit and CLI | [obd_analysis.py](../../src/obd_predictive/analysis/obd_analysis.py), [streamlit_dashboard.py](../../src/obd_predictive/analysis/streamlit_dashboard.py), [obd_diagnosis.py](../../src/obd_predictive/analysis/obd_diagnosis.py) |
| `acquisition/` | Simulator, CSV replay, OBD-II, CAN, EV interface | [acquisition/](../../src/obd_predictive/acquisition) |
| `core/` | Telemetry contract, alert engine, trip metrics, diagnostics, SQLite models | [telemetry.py](../../src/obd_predictive/core/telemetry.py), [alerts.py](../../src/obd_predictive/core/alerts.py), [trips.py](../../src/obd_predictive/core/trips.py), [database.py](../../src/obd_predictive/core/database.py) |
| `server/` | REST, WebSocket, acquisition service, reports, PDF, static serving | [api.py](../../src/obd_predictive/server/api.py), [acquisition.py](../../src/obd_predictive/server/acquisition.py), [report.py](../../src/obd_predictive/server/report.py), [pdf.py](../../src/obd_predictive/server/pdf.py), [static.py](../../src/obd_predictive/server/static.py) |
| `paths.py` | Project, data, output and dashboard build directories | [paths.py](../../src/obd_predictive/paths.py) |
| `frontend/` | React dashboard | [App.tsx](../../frontend/src/App.tsx) |

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Liveness check |
| `GET`, `POST /api/v1/source` | Active source, OBD-II availability and ports; switch source (`simulator` or `obd` with optional `port`); 409 on failure |
| `GET`, `POST /api/v1/simulator/fault` | Read or set the simulator fault scenario |
| `GET /api/v1/report` | Health report from the last `window_minutes` (default 10) of one powertrain |
| `GET /api/v1/report.pdf` | The same report as a PDF; 409 when unavailable |
| `POST /api/v1/analyze/csv` | Report for an uploaded CSV (raw body, `filename` query); 413 above 10 MB, 422 when unreadable |
| `POST /api/v1/analyze/csv.pdf` | The CSV report as a PDF |
| `GET /api/v1/telemetry/history` | Stored telemetry rows |
| `GET /api/v1/alerts`, `PATCH /api/v1/alerts/{id}/acknowledge`, `POST /api/v1/alerts/evaluate` | Stored alerts, acknowledgement, ad-hoc evaluation |
| `POST /api/v1/trips`, `POST /api/v1/trips/{id}/end`, `GET /api/v1/trips`, `GET /api/v1/trips/{id}` | Trip lifecycle and history |
| `GET /api/v1/vehicles` | Stored vehicles |
| `WebSocket /ws/telemetry?powertrain=ICE\|EV` | Batches of telemetry records |

`GET /api/v1/connection`, `GET /api/v1/telemetry/live` and
`POST /api/v1/trips/{id}/telemetry` were removed. Clients no longer post
telemetry, and nothing but the acquisition loop writes it.

## Storage and configuration

The API defaults to `data/intellidrive.db` anchored to the project location;
`OBD_X_DATABASE_PATH` can override it. The database is local and may contain
sensitive data. Tests redirect the API to a temporary SQLite file.

SQLite stores vehicles, telemetry, alerts, and trips. Timestamps are stored and
returned as UTC with an offset. A partial unique index allows one active trip
per vehicle. There is no versioned migration framework; schema changes are
additive compatibility steps in `database.py`. The `telemetry.trip_id`
association is application-managed and is not a database foreign key.

## Boundaries and limitations

- The server binds to loopback only; it has no authentication and is not
  configured as a public service. The WebSocket accepts only the local origins
  above.
- The simulator fault scenario is global and not tagged on stored rows.
- Alert, history, trip-list and report queries use the fixed vehicle ID `demo-vehicle`.
- Live reports score combustion-engine signals only.
- Maintenance, charge, and persisted diagnostic history are not implemented.
- DTC format/event types do not read or manufacturer-decode vehicle codes.
- Health, anomalies, generic thresholds, and trips are screening outputs, not
  certified diagnostics, safety alerts, or OEM measurements.

See [system design](SYSTEM_DESIGN.md), [testing](../guides/TESTING_AND_VALIDATION.md),
and [the project audit](../audit/AUDIT.md).
