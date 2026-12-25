# OBD-X Project Overview

**Intelligent Vehicle Diagnostics, Monitoring and Predictive Maintenance Platform**

---

## What OBD-X Is

OBD-X is a **local, offline** automotive diagnostics and telemetry platform. It runs entirely on a single machine, serves a React-based engineering dashboard and a FastAPI REST + WebSocket service on `http://127.0.0.1:8000`, and stores all vehicle data in a local SQLite database. No data leaves the host.

It is **not** a certified safety system, a scan tool replacement, or a real-time failure predictor. It is an engineering demonstration of how OBD-II data can be acquired, persisted, visualized, analyzed, and reported in a coherent software architecture.

---

## Purpose and Motivation

Modern vehicles expose a rich stream of diagnostic data via the SAE J1979 / ISO 15031 OBD-II standard. That data is routinely read by scan tools but rarely stored, trended, or analyzed in an open, auditable way. OBD-X demonstrates:

- A clean separation between acquisition, persistence, analysis, and presentation layers.
- How WebSocket-based live telemetry can feed a real-time engineering dashboard.
- How rule-based alert engines with debouncing and hysteresis prevent alarm flooding.
- How CSV logs from aftermarket OBD loggers can be re-analyzed with the same pipeline.
- How PDF and text health reports can be generated from stored telemetry without cloud services.

---

## Key Features

| Feature | Status |
|---|---|
| Built-in ICE + EV simulator with fault scenarios | ✅ Implemented |
| Live telemetry via WebSocket | ✅ Implemented |
| OBD-II adapter source (ELM327) | ✅ Implemented (software-tested only) |
| SQLite telemetry persistence | ✅ Implemented |
| Rule-based alert engine (hysteresis + debounce) | ✅ Implemented |
| Multi-role navigation (owner / mechanic / fleet) | ✅ Implemented |
| Trip recording with computed summary metrics | ✅ Implemented |
| Health report (live telemetry window) | ✅ Implemented |
| CSV upload and re-analysis | ✅ Implemented |
| PDF report export | ✅ Implemented |
| Streamlit CSV analyzer (standalone) | ✅ Implemented |
| CLI screening tool | ✅ Implemented |
| CAN bus live acquisition | 🔲 Planned |
| EV/BMS live acquisition | 🔲 Planned |
| Predictive failure models | 🔲 Planned |
| DTC (trouble code) retrieval | 🔲 Planned |

---

## Technology Stack

### Backend (Python)
| Component | Technology |
|---|---|
| REST + WebSocket API | FastAPI + Uvicorn |
| Data models | Pydantic v2 |
| ORM + SQLite | SQLAlchemy 2.x |
| OBD-II communication | python-obd (optional `hardware` extra) |
| Analysis + anomaly detection | pandas, scikit-learn (Isolation Forest) |
| PDF generation | ReportLab |
| Streamlit dashboard | Streamlit + Plotly |
| Testing | pytest + httpx |

### Frontend (TypeScript)
| Component | Technology |
|---|---|
| Framework | React 19 |
| Language | TypeScript 7 |
| Build tool | Vite 8 |
| Charts | Custom SVG (no chart library) |
| Icons | Lucide React |
| Styling | CSS custom properties (dark design system) |

---

## Data Sources

| Source | Description |
|---|---|
| **Simulator** | Built-in ICE and EV signal generator with configurable fault injection. Default source. |
| **OBD-II adapter** | Read-only connection to a real vehicle via ELM327. Polls only SAE J1979 mode 01 PIDs that the vehicle reports as supported. |
| **CSV replay** | Upload or reference a CSV file from an aftermarket OBD logger. Columns are matched against a known-header table. |

---

## Architecture Summary

```
┌─────────────────────────────────────────────────────────────┐
│                    OBD-X Application                        │
│                                                             │
│  ┌──────────────┐   WebSocket    ┌──────────────────────┐  │
│  │ React Frontend│◄──────────────│   FastAPI Server     │  │
│  │  (Vite/TS)   │   REST /api/  │   (Uvicorn)          │  │
│  └──────────────┘               └──────────┬───────────┘  │
│                                            │               │
│                               ┌────────────▼────────────┐  │
│                               │   Acquisition Service   │  │
│                               │  (Simulator | OBD-II)   │  │
│                               └────────────┬────────────┘  │
│                                            │               │
│                               ┌────────────▼────────────┐  │
│                               │   SQLite Database       │  │
│                               │  (Telemetry | Alerts |  │  │
│                               │   Vehicles | Trips)     │  │
│                               └─────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

Full architecture detail is in [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md).

---

## Repository Structure

```
Run_Dashboard.bat               Single launcher (builds frontend, starts API)
app.py                          Streamlit entry point
pyproject.toml                  Python package definition
src/obd_predictive/
  acquisition/                  Simulator, CSV, OBD-II, CAN and EV adapters
  core/                         Telemetry model, alerts, trips, diagnostics, database
  server/                       FastAPI app, acquisition service, reports, PDF, static files
  analysis/                     CSV analysis, charts, Streamlit dashboard
  paths.py                      Canonical paths for data, output, and dashboard build
frontend/                       React + TypeScript dashboard
  src/
    components/                 Shared UI components (AppShell, charts, panels)
    pages/                      One file per route/page
    data/                       Signal definitions, role configuration
    hooks/                      Custom React hooks
    services/                   API client functions
    utils/                      Telemetry helpers, formatting
data/sample/                    Synthetic demonstration CSVs
docs/                           All project documentation
tests/                          Python unit and API integration tests
scripts/                        Docs link checker, Windows shortcut helper
output/                         Local reports (git-ignored)
```

---

## Honest Boundaries

The following capabilities are **not implemented** in this repository:

- **No DTC retrieval.** Diagnostic trouble codes and freeze-frame data are not read.
- **No physical hardware validation.** No physical OBD-II adapter or vehicle has been used to test this codebase. The OBD-II source is tested with injected/fake drivers only.
- **No CAN bus live acquisition.** The `can_adapter.py` module is a planned stub.
- **No EV/BMS live protocol.** EV telemetry is simulated only.
- **No predictive failure model.** Health scores are screening heuristics, not failure probabilities.
- **No network sharing.** The server binds to `127.0.0.1` only. This is not a fleet telemetry platform.

These boundaries are stated clearly because misrepresenting them in professional or safety contexts would be harmful.

---

## Resume Project Description

> **OBD-X** — Automotive diagnostics and monitoring platform built with FastAPI (Python), React 19 (TypeScript), and SQLite. Implements WebSocket-based live telemetry streaming, a configurable rule-based safety alert engine with hysteresis and debounce, trip recording with computed summary metrics, PDF health report generation, and an engineering dashboard with custom SVG charts. Supports ICE and EV signal profiles via a built-in fault-injection simulator, with an optional ELM327 OBD-II adapter source. Fully local: no cloud dependencies, no data egress.

**Tech keywords for ATS:** FastAPI, Uvicorn, React, TypeScript, Vite, SQLAlchemy, SQLite, Pydantic, pandas, scikit-learn, Isolation Forest, WebSocket, OBD-II, ELM327, Python, PDF generation, automotive diagnostics.
