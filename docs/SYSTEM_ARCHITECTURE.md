# System Architecture

## Overview

OBD-X is a single-process, offline-first local application. One FastAPI/Uvicorn process serves the React dashboard (static files), the REST API, and the live WebSocket on `http://127.0.0.1:8000`. All data is local: SQLite on disk, no cloud dependencies, no external services.

---

## High-Level Component Map

```
┌──────────────────────────────────────────────────────────────────────┐
│                        OBD-X Process (Python)                        │
│                                                                      │
│  ┌────────────────┐    ┌─────────────────────────────────────────┐  │
│  │ AcquisitionSvc │───▶│ FastAPI / Uvicorn  (port 8000)          │  │
│  │                │    │  ├── Static files  → frontend/dist/     │  │
│  │  SimAdapter    │    │  ├── REST API      → /api/v1/...        │  │
│  │  OBD Adapter   │    │  └── WebSocket     → /ws/telemetry      │  │
│  │  CSV Adapter   │    └─────────────────────────────────────────┘  │
│  └───────┬────────┘                   │                              │
│          │                            │                              │
│          ▼                            ▼                              │
│  ┌───────────────┐         ┌──────────────────┐                     │
│  │ SafetyAlert   │         │ SQLite            │                     │
│  │ Engine        │◀────────│ (intellidrive.db) │                     │
│  └───────────────┘         │  telemetry table  │                     │
│                            │  alerts table     │                     │
│  ┌───────────────┐         │  trips table      │                     │
│  │ Report Engine │◀────────│  vehicles table   │                     │
│  │ (Isolation    │         └──────────────────┘                     │
│  │  Forest + PDF)│                                                   │
│  └───────────────┘                                                   │
└──────────────────────────────────────────────────────────────────────┘
              ▲
              │  HTTP / WebSocket
              ▼
┌─────────────────────────────────────────┐
│   React Dashboard (browser)             │
│   ├── 12 pages (role-gated)             │
│   ├── WebSocket client (live telemetry) │
│   └── REST client (trips, alerts, etc.) │
└─────────────────────────────────────────┘

              ▲
              │  Python CLI / Streamlit (separate processes)
              │
┌─────────────────────────────────────────┐
│   CLI tool: obd-diagnosis               │
│   Streamlit: app.py CSV analyzer        │
└─────────────────────────────────────────┘
```

---

## Data Flow

### Live Telemetry Path

```
Active source (1 Hz)
  │
  ▼
AcquisitionService._process_batch()
  ├── Write to SQLite (telemetry + alerts tables)
  │   ├── Link to active trip, if any
  │   └── Run SafetyAlertEngine.evaluate(batch)
  └── Fan out to each WebSocket subscriber queue
        └── React dashboard (1 connection per powertrain)
```

Key design decisions:
- One active source at a time. Switching stops the old adapter before starting the new one.
- Slow browser clients get back-pressure by dropping the oldest batch from their queue. A stalled tab cannot block acquisition.
- Two open browser tabs add a second subscriber but not a second database writer.

### Report Generation Path

```
GET /api/v1/report
  │
  ▼
SQLite: SELECT last N minutes of telemetry
  │
  ▼
ReportEngine
  ├── Score each signal against thresholds
  ├── Run Isolation Forest on the window
  ├── Compute per-system scores (0–100)
  └── Generate plain-text report + findings list
  │
  ├── Return JSON  → React dashboard
  └── Return PDF   → ReportLab → browser download
```

---

## Module Reference

### Backend (`src/obd_predictive/`)

| Module | Responsibility |
|---|---|
| `server/api.py` | FastAPI application, lifespan, route handlers, CORS, WebSocket |
| `server/acquisition.py` | `AcquisitionService`: source lifecycle, loop management, fan-out |
| `server/report.py` | `ReportEngine`: scoring, Isolation Forest, PDF generation |
| `acquisition/simulator_adapter.py` | Synthetic telemetry with fault injection |
| `acquisition/obd_adapter.py` | ELM327 live polling via `python-obd` |
| `acquisition/csv_adapter.py` | CSV log replay adapter |
| `acquisition/base_adapter.py` | `BaseAdapter` interface |
| `core/alerts.py` | `SafetyAlertEngine`, `AlertRule`, debounce/hysteresis logic |
| `core/database.py` | SQLAlchemy ORM setup, session management, `Database` class |
| `core/telemetry.py` | `TelemetryRecord` Pydantic model, enums |
| `core/models.py` | SQLAlchemy table models |
| `analysis/` | Signal analysis helpers shared by report engine and CLI |
| `cli/` | `obd-diagnosis` CLI entry point |

### Frontend (`frontend/src/`)

| File/Directory | Responsibility |
|---|---|
| `App.tsx` | Root: WebSocket client, state, role routing, source epoch resets |
| `components/AppShell.tsx` | Sidebar nav, topbar, role + powertrain switcher |
| `pages/` | 12 page components (Overview, LiveCockpit, Diagnostics, …) |
| `data/signals.ts` | Signal definitions (parameter_id, unit, range, label) |
| `data/roles.ts` | Role → allowed page IDs |
| `types.ts` | Shared TypeScript types (TelemetryRecord, SafetyAlert, …) |
| `hooks/` | Custom React hooks |

---

## State Management

The frontend uses React `useState` / `useEffect` only — no Redux or external state library.

Key state at the `App` level:
- `telemetry`: last WebSocket batch, keyed by `parameter_id`
- `alerts`: unacknowledged alert count
- `sourceState`: active source name and connection state
- `powertrain`: `"ICE"` | `"EV"` — controls signal set, page content
- `role`: `"owner"` | `"mechanic"` | `"fleet"` — controls page visibility

On source switch, `epoch` increments, which triggers a state reset in all subscribed pages to clear stale readings.

---

## WebSocket Protocol

```
Client → Server: ws://127.0.0.1:8000/ws/telemetry?powertrain=ICE
Server → Client: JSON array of TelemetryRecord objects (~1 Hz)
```

The server sends a full batch per cycle, not a delta. The client replaces its current readings map with the incoming batch. This keeps client logic simple at the cost of slightly higher bandwidth, which is acceptable for a localhost connection.

Reconnection logic (in `App.tsx`):
- Exponential backoff starting at 1 s, capped at 30 s.
- Resets on a successful `onmessage`.
- Stopped when the component unmounts.

---

## Deployment Model

OBD-X is designed for a single local machine. It is not a network service:
- Binds to `127.0.0.1` only.
- No authentication layer.
- No TLS (localhost connection; TLS adds no security benefit here).
- No multi-user or multi-vehicle support.
- Database path defaults to `data/intellidrive.db` and is listed in `.gitignore`.

For production or networked use, the architecture would need authentication, TLS, and multi-tenant isolation — none of which are implemented.
