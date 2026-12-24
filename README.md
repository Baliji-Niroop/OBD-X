# OBD-X

[![ci](https://github.com/Baliji-Niroop/OBD-X/actions/workflows/ci.yml/badge.svg)](https://github.com/Baliji-Niroop/OBD-X/actions/workflows/ci.yml)

**See what your car's engine data is saying, on your own computer.**

OBD-X is an offline app for viewing and screening vehicle data. Start the
built-in simulator, upload an OBD-II CSV log from a phone app, or connect an
ELM327 adapter. You get a live dashboard, alerts that show their evidence, and a
health report you can save as a PDF.

![OBD-X overview page running on simulated data](docs/images/overview.png)

| Alert with its evidence | Health report |
|---|---|
| ![Overheating alert on simulated data](docs/images/safety-alert.png) | ![Health report on simulated data](docs/images/health-report.png) |

*All screenshots use simulated data.*

> **Status:** the simulator, CSV reports, PDF export and trip recording are
> covered by automated tests. **The ELM327 connection has not been tested on a
> real adapter or vehicle yet.** OBD-X is a screening tool, not a certified
> diagnostic or safety system.

## Quick start (Windows)

You need [Git](https://git-scm.com/), [Python 3.10+](https://www.python.org/)
and [Node.js](https://nodejs.org/).

```powershell
git clone https://github.com/Baliji-Niroop/OBD-X.git
cd OBD-X
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\Run_Dashboard.bat
```

The first start takes longer because it installs and builds the dashboard. Your
browser then opens `http://127.0.0.1:8000`. On the **Connect** page, start the
**Built-in simulator**, then open **Overview**. Choose the **Overheating**
scenario and wait about a minute to see an alert.

**Want to help?** [Test it on a car](docs/hardware/REAL_VEHICLE_TEST.md), or
[try it and tell me what was confusing](https://github.com/Baliji-Niroop/OBD-X/issues/new/choose).

## What is implemented

- **One local app.** `Run_Dashboard.bat` builds the dashboard and starts one
  process. The page makes no requests to external hosts.
- **Two data sources.** The built-in simulator (ICE and EV signals with fault
  scenarios) and a read-only OBD-II adapter (ICE signals), reached over a
  serial port or a `socket://host:port` network address. Connect on
  **Connect**; the app starts with no source and shows nothing until you
  connect one. A failed switch leaves the previous source running.
- **Health reports.** Per-system scores, findings with evidence, anomaly flags
  and a chart for every recorded signal. The report scores the last ten minutes
  of recorded telemetry or an uploaded CSV with the same rules. Download it as
  text or as a PDF. The PDF is rendered on this computer.
- **Dashboard.** Overview, live cockpit, diagnostics, safety alerts, trip
  analytics, engine and battery views, history, and three roles (car owner,
  mechanic, fleet operator) that show different pages.
- **Storage.** SQLite holds vehicles, telemetry, alerts and trips.
- **Analysis tools.** CSV parsing, common-header matching, generic ICE
  screening, Isolation Forest anomaly flags and indicative trends, available in
  the CLI and the Streamlit analyzer.

Health scores are not failure probabilities. An anomaly is not a confirmed
fault. Trend projections are not remaining-useful-life estimates.

## Architecture

```mermaid
graph TD
    SIM[Built-in Simulator\nICE + EV fault modes] -->|TelemetryRecord batch| ACQ
    OBD[ELM327 OBD-II Adapter\nUSB / Bluetooth] -->|TelemetryRecord batch| ACQ
    CSV[CSV Log Replay\naftermarket loggers] -->|TelemetryRecord batch| ACQ

    ACQ[AcquisitionService\nacquisition.py]
    ACQ -->|write| DB[(SQLite\nintellidrive.db)]
    ACQ -->|evaluate| AE[SafetyAlertEngine\nalerts.py]
    AE -->|store alerts| DB
    ACQ -->|fan-out| WS[WebSocket\n/ws/telemetry]

    WS -->|JSON ~1 Hz| REACT[React Dashboard\nport 8000]
    DB -->|query| API[FastAPI REST API\n/api/v1/...]
    DB -->|query| RPT[ReportEngine\nIsolation Forest + PDF]
    API --> REACT
    RPT --> REACT

    REACT -->|12 pages, 3 roles| USER[Car owner / Mechanic / Fleet]
```

## React Dashboard Pages

| Page | Roles | Description |
|---|---|---|
| Overview | All | Health snapshot, signal trends, recent trips |
| Live Cockpit | Owner, Mechanic | Real-time signal readouts at ~1 Hz |
| Diagnostics | Mechanic | All parameters with VALID/UNSUPPORTED/STALE status |
| Safety Centre | All | Active alerts with acknowledge, debounced & hysteresis-gated |
| Trip Analytics | Owner, Fleet | Start/end trips, distance, fuel/energy summaries |
| Fuel & Engine | Mechanic | ICE signal deep-dive |
| Battery & Energy | Mechanic | EV signal deep-dive |
| Vehicle History | Mechanic, Fleet | Historical records |
| Maintenance | Owner, Fleet | Service interval reference, signal health indicators |
| Reports | Owner, Fleet | Health score (0–100), PDF export, CSV upload |
| Connect | All | Serial port, network adapter / Raspberry Pi, simulator, CSV entry point |
| Settings | All | Role selection |

## Legacy Tools

The Streamlit CSV analyzer and CLI screening tool are still available alongside the React dashboard:

![Streamlit dashboard, synthetic demo](docs/images/streamlit-dashboard.png)

![CLI report, synthetic demo](docs/images/cli-report.png)

## Requirements and installation

- Python 3.10 or newer.
- Node.js and npm to build the dashboard. Without Node.js the launcher serves an
  existing `frontend/dist` build.
- An ELM327 adapter and the `hardware` extra only if you want live OBD-II data.

Create the virtual environment and install the project:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

For the OBD-II source (`obd` and `pyserial`):

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[hardware]"
```

CAN libraries (`python-can`, `cantools`) are a separate `can` extra. CAN
acquisition is planned and is not wired into the app.

## Run the app

Double-click `Run_Dashboard.bat`, or run it from the project root. It:

1. finds `.venv\Scripts\python.exe` (or `python` on PATH) and checks that the
   backend imports;
2. installs dashboard dependencies with `npm ci` when `frontend\node_modules`
   is missing, then builds the dashboard when its source has changed. If the
   build fails, it uses the previous build when one exists;
3. refuses to start if port 8000 is already in use;
4. starts one server window and opens `http://127.0.0.1:8000`.

The server binds to loopback only. The API and the page share the same origin,
so no CORS setup is needed.

No source is active at start. Open **Connect** to start the simulator (and pick a
fault scenario) or to connect an OBD-II adapter. See the
[user guide](docs/guides/USER_GUIDE.md).

### Development mode

Run the API and the Vite dev server separately:

```powershell
.\.venv\Scripts\python.exe -m uvicorn obd_predictive.server.api:app --host 127.0.0.1 --port 8000
```

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open `http://127.0.0.1:5173`. The dev server is pinned to port 5173
(`strictPort`) because the API only accepts that origin in development.

### Streamlit CSV analyzer

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Choose the bundled synthetic samples or upload CSV logs oldest first. Upload
contents are analyzed from a temporary directory. Generated `report.txt` and
`dashboard.png` files are written to `output/`; keep real logs and reports
private.

### Command-line screening

```powershell
obd-make-samples
obd-diagnosis data/sample/session_1.csv data/sample/session_2.csv data/sample/session_3.csv --interval-days 30
```

The CLI accepts one or more CSV paths and supports `--output-dir` to change the
report/image destination.

### Local database location

By default, the API uses `data/intellidrive.db` relative to the project root.
The path can be overridden without editing source:

```powershell
$env:OBD_X_DATABASE_PATH = "C:\local-data\obd-x.db"
```

The database may contain sensitive vehicle data. It is ignored by the project
`.gitignore`; keep a separate backup if needed.

## Tests and quality checks

From the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
python -m compileall -q src tests
python scripts/validate_docs.py
```

Build the dashboard:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run build
```

GitHub Actions runs the Python tests on Linux and Windows, checks the
documentation links, and lints and builds the dashboard. Current measured
results and limits are in [test results](docs/guides/TESTING_AND_VALIDATION.md).

## Hardware readiness and safety boundary

The OBD-II source polls only standard parameters that the connected vehicle
reports as supported, and it sends no other commands. All adapter tests use
injected or fake drivers. There is no physically tested adapter, vehicle, CAN
mapping, or EV/BMS protocol in this repository. The software does not send
arbitrary OBD or CAN commands and does not perform EV high-voltage access.

See the [hardware readiness guide](docs/hardware/HARDWARE_INTEGRATION.md),
[OBD adapter notes](docs/hardware/OBD_ADAPTER_COMPATIBILITY.md),
[CAN integration notes](docs/hardware/CAN_INTEGRATION.md), and
[EV/BMS boundary](docs/hardware/EV_BMS_INTEGRATION.md).

## Documentation

Start at the [documentation index](docs/index.md). It links the user guide,
architecture, telemetry capabilities, safety limitations, test strategy,
roadmap, and the project audit.

## Project layout

```text
Run_Dashboard.bat               Single launcher: build dashboard, start the app
app.py                          Streamlit entry point
src/obd_predictive/
  acquisition/                  Simulator, CSV, OBD-II, CAN and EV adapters
  core/                         Telemetry model, alerts, trips, diagnostics, database
  server/                       FastAPI app, acquisition service, reports, PDF, static serving
  analysis/                     CSV analysis, reports, charts, Streamlit dashboard
  paths.py                      Project data, output and dashboard build directories
frontend/                       React + TypeScript dashboard
data/sample/                    Synthetic demonstration CSVs
data/uploads/                   Local user data location; not used by upload flow
docs/
  guides/                       User guide, how it works, trip metrics, testing
  architecture/                 Architecture, system design, parameters, diagrams
  hardware/                     OBD, CAN and EV integration
  project/                      Roadmap and progress
  audit/  design/  images/      Audit record, design system, screenshots
output/                         Local reports and images, excluded by .gitignore
scripts/                        Docs link checker and Windows shortcut helper
tests/                          Python unit and API integration tests
```

The package and its CLI retain the established `obd_predictive` names for
compatibility. See the [audit](docs/audit/AUDIT.md) for current findings.
