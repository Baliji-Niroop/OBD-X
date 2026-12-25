# Software Documentation

## Technology Stack

### Backend

| Component | Technology | Version |
|---|---|---|
| Language | Python | 3.10+ |
| Web framework | FastAPI | 0.111+ |
| ASGI server | Uvicorn | 0.29+ |
| ORM | SQLAlchemy | 2.x |
| Database | SQLite | bundled with Python |
| Data validation | Pydantic v2 | 2.x |
| OBD-II interface | python-obd | 0.7+ (optional) |
| Anomaly detection | scikit-learn (Isolation Forest) | 1.x |
| PDF generation | ReportLab | 4.x |
| Testing | pytest + httpx (ASGI transport) | — |
| CSV analysis | Streamlit + Plotly | standalone tool |

### Frontend

| Component | Technology | Version |
|---|---|---|
| Language | TypeScript | 5.x |
| Framework | React | 19 |
| Build tool | Vite | 8 |
| Charts | Custom SVG component | n/a |
| Icons | Lucide React | 0.4+ |
| HTTP client | Native fetch API | — |
| WebSocket | Native WebSocket API | — |

---

## Backend Module Reference

### `server/api.py` — FastAPI application

The root module. Defines:
- `app`: the FastAPI application instance.
- `lifespan`: async context manager that starts the `AcquisitionService`, registers the `SafetyAlertEngine` rules, and shuts everything down cleanly on SIGTERM.
- All REST route handlers under `/api/v1/`.
- The WebSocket handler at `/ws/telemetry`.
- Static file serving from `frontend/dist/`.

**Alert rules configured in lifespan:**

| parameter_id | direction | threshold | severity |
|---|---|---|---|
| `coolant_c` | above | 105 °C | WARNING |
| `rpm` | above | 6500 rpm | WARNING |
| `voltage_v` | below | 11.5 V | WARNING |
| `load_pct` | above | 97 % | INFO |
| `stft_pct` | above | +25 % | INFO |
| `battery_soc_pct` | below | 10 % | WARNING |
| `battery_temp_c` | above | 45 °C | WARNING |

### `server/acquisition.py` — AcquisitionService

Manages the active adapter lifecycle:
- `start_source(source_name, **kwargs)`: shuts down the previous adapter, starts the new one.
- Internal `_run_loop()`: reads one batch per cycle, calls `_process_batch()`.
- `_process_batch()`: writes telemetry to SQLite, runs the alert engine, fans out to WebSocket queues.
- WebSocket subscriber registration/deregistration with per-subscriber `asyncio.Queue`.

**Back-pressure:** Each subscriber queue is bounded. A slow client's queue drops its oldest batch, so it cannot block acquisition.

### `core/alerts.py` — SafetyAlertEngine

```python
class AlertRule:
    parameter_id: str         # Signal to watch
    threshold: float          # Trigger value
    direction: str            # "above" | "below"
    severity: AlertSeverity   # INFO | WARNING | CRITICAL
    hysteresis: float         # Dead-band on exit
    debounce_samples: int     # Samples required before firing
    cooldown_s: float         # Minimum seconds between repeat alerts
    explanation: str
    recommended_action: str
```

State is keyed by `parameter_id`. Each rule must have a unique `parameter_id` — two rules sharing the same `parameter_id` would corrupt each other's debounce and hysteresis state.

### `core/telemetry.py` — TelemetryRecord

Pydantic v2 model with `model_config = ConfigDict(extra="forbid")`.

Key fields:
- `parameter_id: str` — canonical signal name.
- `value: float | None` — None for UNSUPPORTED/INVALID readings.
- `validity: TelemetryQuality` — VALID | INVALID | STALE | UNSUPPORTED | ESTIMATED.
- `powertrain: Powertrain` — ICE | EV | UNKNOWN.
- `source: TelemetrySource` — SIMULATED | OBD | CSV | REPLAY | CAN | UNSUPPORTED.

A model validator enforces that UNSUPPORTED and INVALID records have `value = None`.

### `server/report.py` — ReportEngine

```
Input: N minutes of telemetry from SQLite
Output: HealthReport (JSON) or PDF (ReportLab)

Steps:
1. Query telemetry for the window.
2. For each signal: compute mean, std, min, max.
3. Start each system at 100 and subtract points per finding; overall health is the lowest system score, at most 64 with a critical finding.
4. Run scikit-learn Isolation Forest on the numeric matrix; count anomaly flags.
5. Compose findings list (evidence strings).
6. Write plain-text report.
7. If PDF requested: compose ReportLab canvas with header, findings, signal plots.
```

Health score labels: GOOD (85–100), FAIR (65–84), POOR (below 65).

---

## Frontend Architecture

### App.tsx — Root Component

Owns global state:
- WebSocket connection with exponential backoff reconnect.
- `telemetry` map: `parameter_id → TelemetryRecord` (last reading).
- `alerts`, `sourceState`, `powertrain`, `role`, `epoch`.

`epoch` increments on source switch. Pages subscribe to `epoch` and reset their local state to clear stale readings from the previous source.

### AppShell.tsx — Layout

Sidebar with role-gated navigation items. Topbar with powertrain toggle (ICE/EV), source indicator, and alert badge. Renders the active page component.

Navigation items use Lucide React icons. Each nav item maps to a page component rendered in the main content area.

### Pages

| Page | Route key | Roles | Description |
|---|---|---|---|
| Overview | `Overview` | all | Condition snapshot, signal trends, recent trips |
| Live Cockpit | `LiveCockpit` | owner, mechanic | Real-time signal readouts |
| Diagnostics | `Diagnostics` | mechanic | All parameters with validity status |
| Safety Centre | `SafetyCentre` | all | Alert list, acknowledge actions |
| Trip Analytics | `TripAnalytics` | owner, fleet | Trip history, start/end, summaries |
| Fuel & Engine | `FuelEngine` | mechanic | ICE signal deep-dive |
| Battery & Energy | `BatteryEnergy` | mechanic | EV signal deep-dive |
| Vehicle History | `VehicleHistory` | mechanic, fleet | Historical records |
| Maintenance | `Maintenance` | owner, fleet | Service interval reference |
| Reports | `Reports` | owner, fleet | Health report, PDF export, CSV upload |
| Connect | `Connect` | all | Serial, network/Raspberry Pi, simulator and CSV entry point |
| Settings | `Settings` | all | Role selection, preferences |

### Data Files

**`data/signals.ts`** — Signal definition array. Each entry:
```typescript
{
  parameter_id: string,
  label: string,
  unit: string,
  min: number,
  max: number,
  powertrain: "ICE" | "EV" | "both",
  priority: number,
}
```

**`data/roles.ts`** — Maps role name to allowed page IDs.

---

## Build System

### Python

`pyproject.toml` defines the package. Extras:
- `[dev]`: pytest, httpx, pytest-asyncio.
- `[hardware]`: python-obd, pyserial.
- `[can]`: python-can, cantools.

Entry points:
- `obd-diagnosis`: CLI screening tool.
- `obd-make-samples`: sample CSV generator.

### React / Vite

`frontend/vite.config.ts` configures:
- Dev server: port 5173, `strictPort: true`.
- Build output: `frontend/dist/` — served by FastAPI as static files.
- Path alias: `@` → `src/`.

No separate web server is needed in production: the FastAPI process serves both the API and the built React app.

---

## Testing Infrastructure

**Test files:** `tests/` directory.

| Test file | Coverage area |
|---|---|
| `test_api.py` | REST endpoints via ASGI test client |
| `test_alerts.py` | Alert engine rules, debounce, hysteresis |
| `test_acquisition.py` | Adapter lifecycle, source switching |
| `test_report.py` | Report engine scoring logic |
| `test_telemetry.py` | TelemetryRecord validation |
| `test_trips.py` | Trip lifecycle, summary computation |

Run with: `.\.venv\Scripts\python.exe -m pytest -q`

Expected baseline: 63 tests, 0 failures.
