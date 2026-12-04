# OBD-X project audit

**Audit date:** 2026-12-03
**Workspace:** local Windows project. No `.git` directory or Git history.
**Scope:** project-owned Python, TypeScript, CSS, configuration, tests,
documentation, launchers and sample data, plus the local runtime state that
existed at the time of the audit.

This file replaces the earlier audit set (`PROJECT_AUDIT.md`,
`REPOSITORY_AUDIT.md`, `BUGS_AND_ROOT_CAUSES.md`, `TECHNICAL_DEBT.md`,
`DEPENDENCY_AND_REFERENCE_MAP.md`, `FILE_INVENTORY.md`,
`LINK_VALIDATION_REPORT.md`, `VISUAL_ASSET_AUDIT.md`). Facts that remain true
are kept below. Stale inventory lists, link counts and retention notes were
removed.

## Summary

OBD-X is a local, offline prototype. One FastAPI process serves a
React/TypeScript dashboard, a REST API and a telemetry WebSocket, with SQLite
persistence. Readings come from a built-in simulator or a read-only OBD-II
adapter. The Python analysis package also drives a Streamlit CSV workflow and a
CLI.

Software tests show application behavior only. The OBD-II, CAN and EV/BMS
paths have not been validated against physical hardware or vehicles. The
application is not a certified diagnostic, safety, or predictive-maintenance
system.

## Capability status

| Area | Status |
|---|---|
| CSV parser, generic screening, CLI | Implemented; covered by Python tests |
| Streamlit upload, demo and report workflows | Implemented; dashboard tests present |
| Telemetry contracts, CSV replay, simulator | Implemented; software-tested |
| FastAPI REST and WebSocket, SQLite | Implemented; API tests use an isolated temporary database |
| Acquisition service (one loop per powertrain, one writer, fan-out) | Implemented; tested with two sockets and with a fake OBD-II adapter |
| Source switching (simulator, OBD-II) | Implemented; a failed switch keeps the previous source; tested with fakes |
| Health reports (live window and uploaded CSV), charts, text and PDF export | Implemented; software-tested; PDF inspected by rendering |
| Single launcher and static serving of the dashboard | Implemented; launcher run with its server steps stubbed, not launched end to end |
| Safety alerts | Freshness checks, debounce, hysteresis, cooldown, evidence and history implemented |
| Trip lifecycle and metrics | Persisted; metrics require normalized timestamped signals |
| React dashboard | Builds; no component or end-to-end test runner configured |
| OBD-II source | Selectable in the app; polls supported standard parameters; fake-driver tests only; not physically tested |
| CAN/DBC adapter | Receive and decode prototype with injected bus and DBC; not physically tested |
| EV/BMS | Interface boundary only; no live adapter |
| Predictive failure, remaining useful life | Not implemented; not validated |
| DTC reader, freeze-frame | Not implemented |

The active source is the simulator unless an OBD-II adapter is connected from
Hardware & Connections. Adapter code, screenshots or settings do not prove that
a physical adapter or vehicle is connected.

## Verified defects fixed before this audit

These were reproduced in tests or confirmed in the execution path and fixed
earlier.

| Defect | Root cause | Correction |
|---|---|---|
| A stale `VALID` telemetry record could trigger a safety alert | Alert evaluation trusted the validity label without checking the timestamp; a record timestamped in 2000 reproduced an alert | Reject records older than the five-second freshness limit or more than 60 seconds in the future before evaluating thresholds |
| A falling negative fuel-trim trend could report no threshold crossing | Projection always targeted the positive-side limit | Select the target limit from slope direction; regression case added |
| Battery discharge and regeneration were over-counted when signed power crossed zero between samples | Endpoints were clipped independently and then trapezoid-integrated | Interpolate the zero-crossing time and integrate positive and negative areas separately. A `+10 kW` to `-2 kW` one-second interval yields `25/21600 kWh` discharge and `1/21600 kWh` regeneration |
| API tests shared the persistent local SQLite database | Default DB path was relative to the working directory | Anchor the default path to the project root, add `OBD_X_DATABASE_PATH`, and use a per-test temporary DB |
| Dashboard showed unavailable coolant as a fixed 92 °C and a hard-coded zero alert count | UI fallback values looked like live measurements | Remove fabricated values; show source and unavailable states |
| Sample mode claimed zero active alerts without running alert evaluation | Empty alert array rendered as a measured count | Mark alert screening as not evaluated in sample mode |
| Opening Trip Analytics in sample mode called the local API | Page effect loaded trip history without checking the data source | Fetch trip history only in Live API mode |

## Open findings from the 2026-12-03 audit

Status values: **Open** means no fix has been confirmed at the time of
writing. Update the status when a fix is verified.

### Backend

| ID | Severity | Finding | Root cause and evidence | Status |
|---|---|---|---|---|
| B-1 | High | Alert cooldown drops a whole alert episode | `alerts.py` sets the active state before the cooldown check. Reproduced: 110 → 90 → 110 within a 2 s cooldown, then five readings at 110 after the cooldown produced one alert in total | Fixed 2026-12-03: suppressed onsets are announced once cooldown expires; regression test added |
| B-2 | High | Telemetry is written more than once | Three writers: `GET /api/v1/telemetry/live`, the WebSocket, and `POST /api/v1/trips/{trip_id}/telemetry`. Reproduced: one GET call wrote 7 rows; after a trip post each sample appeared twice in history | Fixed 2026-12-03: the WebSocket is the only writer and links rows to the active trip; `GET /telemetry/live` is read-only; the trip POST route is removed. Verified: 581 history rows, 0 duplicates |
| B-3 | High | Timestamps are naive UTC in API responses | Columns are `DateTime` without timezone; responses use `isoformat()` without an offset, so browsers parse them as local time. Reproduced in a UTC+05:30 browser: a 17:01 UTC alert displayed as 5:01 PM instead of 10:31 PM local | Fixed 2026-12-03: UTC-aware column type; responses carry +00:00. Verified: 17:09 UTC shows 10:39 PM in a UTC+05:30 browser |
| B-4 | Medium | Overheat fault jumps instead of ramping | Ramp used the per-stream sample index, so a new stream started at full offset. Reproduced: index 1000 gives 112.7 °C immediately | Fixed 2026-12-03: ramp is timed from fault activation |
| B-5 | Medium | WebSocket accepts any origin | CORS does not cover WebSocket connections. Reproduced: a foreign Origin header received live data | Fixed 2026-12-03: unknown Origin closed with 1008 before accept; test added |
| B-6 | Medium | Trip start is check-then-insert | No unique constraint on active trips; two concurrent POSTs can create two active trips (by reading) | Fixed 2026-12-03: partial unique index on active trips; second start returns 409; test added |
| B-7 | Medium | Trip telemetry accepts any timestamp | No window check against `started_at` or the current time (by reading) | Resolved 2026-12-03: the trip telemetry POST route was removed; the server links WebSocket rows to the active trip |
| B-8 | Low | `GET /api/v1/connection` always reports `connected` | Status is hard-coded (by reading) | Fixed 2026-12-03: status reflected simulator connection state. Resolved later the same day: the endpoint was removed and `GET /api/v1/source` reports the real state |
| B-9 | Low | Unit vocabulary is split | OBD adapter uses `degC`, `volt`, `percent`; simulator and CSV use `°C`, `V`, `%`. Unit-matching consumers drop OBD data | Fixed 2026-12-03: OBD records use °C, V and %; test added |
| B-10 | Low | `vehicle_id` is hard-coded to `demo-vehicle` | Alert and trip code paths (by reading) | Open |
| B-11 | Low | Fault mode is global and unauthenticated; not tagged on stored rows | Local-only design; relevant if the API is ever exposed | Open |
| B-12 | Medium | OBD lost connection leaks the serial handle | `obd_adapter.py` sets the connection to `None` without closing it. python-OBD was not installed, so it was not run at the time | Fixed 2026-12-03: the adapter closes its connection when polling fails and reports `ERROR`. Verified with a fake connection only |
| B-13 | Medium | OBD stream dies silently on query error | Exceptions in `query` and unit conversion are not handled; status stays READY. Not run | Fixed 2026-12-03: query and conversion errors close the connection, set `ERROR` and are retried by the acquisition loop. Verified with a fake connection only |

### Frontend

| ID | Severity | Finding | Root cause and evidence | Status |
|---|---|---|---|---|
| F-1 | High | WebSocket never reconnects | `onclose` only sets the status to disconnected. Backend restart leaves the UI disconnected until reload or powertrain toggle (by reading) | Fixed 2026-12-03: reconnect with backoff capped at 10 s. Verified in browser after an API restart |
| F-2 | Medium | Trips and history never retry after a failed load; Start trip stays disabled | `loadTrips` runs only on effect, start or end (by reading) | Fixed 2026-12-03: trip and history loads retry every 5 s |
| F-3 | Medium | Closed mobile sidebar stays keyboard-reachable | Off-canvas transform hides visually only; items remain in the tab order and accessibility tree (by reading) | Fixed 2026-12-03: closed drawer gets visibility: hidden |
| F-4 | Medium | After picking a nav item on mobile, focus lands on the hidden Close control | Observed in the browser: active element is "Close navigation" after selection | Fixed 2026-12-03: focus moves to the menu button synchronously before the drawer closes; the drawer becomes visible instantly on open. Verified: open focuses Close, Escape and nav pick return to Menu |
| F-5 | Medium | Battery & Energy shows speed as battery data for ICE vehicles | Page is not gated by powertrain. Observed: speed listed under battery trends for an ICE profile | Fixed 2026-12-03: Battery and Engine pages show an empty state for the other powertrain |
| F-6 | Medium | End-trip race | The trip ID ref is cleared after the await; a telemetry post in flight can receive 409 and leave an error shown (logic verified, timing not) | Resolved 2026-12-03: the frontend no longer posts trip telemetry |
| F-7 | Low | Role boundary leaks | Topbar cable button opens Hardware for roles that do not have it in the nav; Overview "Trip analytics" link ignores role (verified in browser) | Fixed 2026-12-03: topbar buttons and Overview link follow the role. Verified in browser for all three roles |
| F-8 | Low | Toggling ICE/EV clears alerts | Alert reset depends on powertrain as well as source mode (by reading) | Fixed 2026-12-03: alert state depends only on source mode |
| F-9 | Low | Stale WebSocket messages are not ignored after cleanup | No per-effect guard; an old-powertrain frame can overwrite the new view (timing not verified) | Fixed 2026-12-03: per-effect active flag ignores messages from old sockets |
| F-10 | Low | An in-flight alert poll can overwrite a local acknowledgement | Poll response replaces local state for up to five seconds (timing not verified) | Fixed 2026-12-03: local acknowledgements are merged into every poll result |
| F-11 | Low | History fetch overwrites live telemetry | `setTelemetry` runs on history load (by reading) | Fixed 2026-12-03: history load no longer sets live telemetry |
| F-12 | Low | Raw labels and values reach the UI | Labels such as "Speed Kph", "Coolant C" and "Stft Pct" come from `parameter_id` formatting. Alert evidence shows raw floats such as `109.88462882260748 °C` (observed in browser) | Fixed 2026-12-03: one signal label map; alert evidence uses one decimal. Verified in browser on every page for all roles |
| F-13 | Low | Duration units mixed on one page | Trip analytics shows minutes and seconds (by reading) | Fixed 2026-12-03: one formatDuration helper |
| F-14 | Low | Chart tooltips show unformatted values | `TelemetryTrendChart.tsx` tooltip (by reading) | Fixed 2026-12-03: tooltips use formatReading |
| F-15 | Low | Sample mode says "Just received" | Sample timestamp is fixed at selection and ages on screen (by reading) | Fixed 2026-12-03: sample mode shows Sample snapshot with its time |
| F-16 | Low | Cockpit shows raw ISO timestamps | `CockpitPage` does not use the shared formatter (by reading) | Fixed 2026-12-03: Cockpit uses formatTimestamp |
| F-17 | Low | Unused code and endpoints | `getVehicles` and `VehicleRecord` are unused. Backend `/api/v1/vehicles`, `/api/v1/connection`, `/api/v1/telemetry/live` and `/api/v1/alerts/evaluate` were not called by the frontend | Fixed 2026-12-03: unused frontend code removed. `/api/v1/connection` and `/api/v1/telemetry/live` were removed from the backend; `/api/v1/vehicles` and `/api/v1/alerts/evaluate` are kept for API clients |

### Second 2026-12-03 pass: one local app

The app was reshaped into one offline process with two sources, reports and
PDF export. These defects were found and fixed during that work.

| ID | Severity | Finding | Root cause and evidence | Status |
|---|---|---|---|---|
| N-1 | Medium | Simulator waveform restarted on every reload | Each stream counted its own sample index from zero, so a reload or a second stream jumped back to the start of the curves. A saved report showed a sawtooth at the join | Fixed 2026-12-03: values follow a continuous process clock shared by all streams; regression tests added |
| N-2 | High | Every WebSocket persisted its own copy of each sample | The handler for each connection read the source, stored the batch and evaluated alerts, so two open pages stored every sample twice | Fixed 2026-12-03: one acquisition loop per powertrain reads the source once, stores once and fans out. Verified with two sockets: 84 rows, 0 duplicates |
| N-3 | Medium | The launcher could serve a stale dashboard | The launcher built the dashboard only when `frontend/dist/index.html` was missing, so later source changes never reached the served page | Fixed 2026-12-03: the launcher rebuilds on every start and uses the previous build only if the build fails or Node.js is missing |
| N-4 | Medium | Streamlit and the CSV tests could not run in the rebuilt `.venv` | Application Control blocked the native module of the freshly installed pandas 3.1.2. Streamlit and the CLI could not import pandas, and three test modules, including the CSV and Streamlit tests, failed at collection | Fixed 2026-12-03: pandas 3.1.1, the version the system Python already loads, was installed into the `.venv`. Verified: 59 tests pass in the `.venv` and the Streamlit app runs headlessly without exceptions. The version is not pinned in `pyproject.toml`, so a clean install can pull a different pandas |

Removed endpoints on 2026-12-03: `GET /api/v1/connection`,
`GET /api/v1/telemetry/live` and `POST /api/v1/trips/{trip_id}/telemetry`.

### Tooling and environment

| ID | Finding | Status |
|---|---|---|
| T-1 | `npm run lint` cannot start: Windows Application Control blocks Oxlint's native binding. This is an environment restriction, not a code result | Open (environment) |
| T-2 | The `.venv` was broken: created from an Espressif Python for an older folder name, with no packages installed. The editable `.pth` pointed to a missing path | Fixed 2026-12-03: venv recreated from `C:\Python315\python.exe`; `obd` and `pyserial` were added for the OBD-II source |
| T-3 | Global Python site-packages contained the same stale editable `.pth`, which printed a warning on each run | Fixed 2026-12-03: the user ran `python -m pip uninstall -y obd-predictive-maintenance` |
| T-4 | No frontend component or end-to-end test runner | Open |
| T-5 | The OBD-II source has not run on a real adapter or vehicle. The development machine has no serial ports; behavior is covered by fake drivers only | Open |

## Repository inventory

Current top-level layout after the 2026-12-03 cleanup:

- `app.py`, `README.md`, `CHANGELOG.md`, `LICENSE`, `pyproject.toml`,
  `requirements.txt`, `Run_Dashboard.bat`, `.gitignore`
- `.streamlit/config.toml`
- `data/sample/` (five synthetic CSV sessions), `data/uploads/README.md`
- `docs/` (index, product and engineering documents, `audit/AUDIT.md`,
  `design/` with the design system and master brief, diagrams, and images used
  by the README)
- `frontend/` (React and TypeScript source, configuration, README)
- `scripts/validate_docs.py`, `scripts/windows/Create_Desktop_Shortcuts.ps1`
- `src/obd_predictive/` with the packages `acquisition/`, `core/`, `server/`,
  `analysis/` and `paths.py`; `tests/`
- `docs/` is grouped into `guides/`, `architecture/` (with `diagrams/`),
  `hardware/`, `project/`, `audit/`, `design/` and `images/`

Removed on 2026-12-03 with user approval:

- `data/intellidrive.db` (local SQLite history from browser testing; simulated
  rows only). The API creates an empty database when it starts, so the file
  reappears once the API has run.
- `output/report.txt` and `output/dashboard.png` (generated by the
  `obd-diagnosis` command; regenerable). `output/.gitkeep` is kept.
- `.vscode/settings.json` (ESP-IDF path from another project).
- `design-system/`: its one file, `intellidrive/MASTER.md`, moved to
  `docs/design/MASTER.md`; the folder was removed.
- `docs/design/DESIGN_AUDIT.md` and `DESIGN_REVIEW.md` (merged into
  `docs/design/DESIGN_SYSTEM.md` and this audit).
- `docs/images/obd-x-redesign-overview.png` and `obd-x-redesign-mobile.png`
  (pre-redesign review captures).
- `.github/` (empty folder).
- `frontend/dist/`, `__pycache__/`, `.pytest_cache/`,
  `src/obd_predictive_maintenance.egg-info/`, `.playwright-mcp/`. Build and test
  runs have since recreated `frontend/dist/` and `.pytest_cache/`. The launcher
  now rebuilds `frontend/dist/` on every start, and the API serves it.
- The previous audit files listed at the top of this document.

Images used by the README: `docs/images/streamlit-dashboard.png`,
`dashboard.png` and `cli-report.png`. These are synthetic captures, not live
vehicle data. `docs/images/obd-x-dashboard.png` is no longer referenced: it
shows the removed sample-snapshot mode and should be replaced with a current
capture of the dashboard.

The `.venv/` and `frontend/node_modules/` directories are local installs. They
are gitignored and regenerable.

## Dependency and reference map

```text
simulator | OBD-II adapter (one active source)
        |
        v
AcquisitionService (one loop per powertrain)
        |-> SQLite telemetry, alerts, trips
        +-> WebSocket subscribers -> React dashboard
SQLite telemetry (last N minutes) | uploaded CSV
        -> report builder -> JSON report -> PDF renderer

legacy CSV -> obd_analysis -> CLI / Streamlit reports

FastAPI serves the built React dashboard and the API on one port.
```

The CAN adapter, CSV replay adapter and EV/BMS interface exist in source but
are not selectable in the app. The OBD-II adapter is selectable and has been
tested with fake drivers only.

Python dependencies are declared in `pyproject.toml`; `requirements.txt` holds
`-e .`. The optional `hardware` extra holds `obd` and `pyserial`; the `can`
extra holds `python-can` and `cantools`. Injected-driver tests do not establish
device compatibility. `pandas` is not pinned (see N-4).

| Group | Used by |
|---|---|
| FastAPI, Uvicorn, Pydantic | REST and WebSocket service; telemetry contracts |
| SQLAlchemy | SQLite models, persistence, additive schema migration |
| pandas, NumPy | CSV processing, live-report tables and numerical analysis |
| scikit-learn | Isolation Forest anomaly screening |
| Matplotlib | Static report images and the PDF report |
| Streamlit, Plotly | Legacy interactive upload and demo workflow |
| pytest, HTTPX | Test suite and FastAPI TestClient |

Frontend dependencies are declared in `frontend/package.json` and pinned by
`frontend/package-lock.json`: React, React DOM, Recharts, lucide-react, Vite
with the React plugin, TypeScript and Oxlint. The unused `framer-motion`
dependency was removed earlier.

| Test file | Coverage |
|---|---|
| `tests/test_analysis.py` | CSV analysis, screening rules, trend calculations |
| `tests/test_streamlit_dashboard.py` | Streamlit dashboard and report behavior |
| `tests/test_telemetry.py` | Telemetry, alerts, adapters, persistence, WebSocket origin, one active trip |
| `tests/test_trips.py` | Trip lifecycle and signal-based metrics |
| `tests/test_report.py` | Live report rules |
| `tests/test_server.py` | Acquisition service, source switching, reports, PDF, CSV upload, static serving |
| `tests/test_simulator.py` | Simulator waveform continuity |
| `tests/conftest.py` | Temporary per-test database configuration |

Launch and documentation references: root `README.md` is the install and run
entry point. `Run_Dashboard.bat` builds the dashboard and starts the single
server.
`scripts/validate_docs.py` checks local Markdown links, fragments and image
targets without network access. No `.github/workflows` CI configuration exists.

## Technical debt and open risks

### P1: before broader use

- **No authentication or deployment controls.** The API is intended for
  loopback only. Before any network deployment, implement authentication,
  HTTPS, origin allow-listing, rate limits and retention controls.
- **CSV upload limits are partial.** A 10 MB size limit is enforced and tested,
  with a clear error for empty, oversized and unreadable files. Row and column
  limits are not enforced.
- **No physical OBD, CAN or EV validation.** Select a supported adapter and
  vehicle, then record protocol, conditions and repeatable observations before
  making hardware claims.

### P2: reliability and maintainability

- **No frontend component or end-to-end suite.** Build success does not verify
  interactions or accessibility states. Select a browser test runner.
- **Diagrams not rendered locally.** The Mermaid sources are valid text but
  have not been rendered in this workspace.
- **Limited structured logging and metrics.** Add privacy-conscious error
  logging and basic health metrics.
- **Dependency reproducibility.** Validate a clean install in an isolated
  environment and define tested dependency bounds. `pandas` is not pinned, and
  the `.venv` currently runs 3.1.1 because a newer build was blocked on the
  development machine (N-4).
- **Alert freshness defaults are fixed.** Five seconds of freshness and one
  minute of future tolerance are not tuned per sensor source.

### P3: capability boundaries

- No DTC polling, decoding or freeze-frame history in the API.
- No vehicle-specific thresholds, calibration or OEM data source.
- No predictive model, labeled validation dataset, model versioning or
  remaining-useful-life estimate.
- EV/BMS metrics need a normalized signed `battery_power_kw`; the simulator
  supplies it, but no physical BMS does.
- Fuel metrics need a normalized `fuel_rate_lph`; the simulator does not supply it.
- CSV files can be scored in the React Reports page, but CSV replay as a live
  source exists only as a Python adapter.
- The OBD-II port picker lists serial devices; WiFi ELM327 adapters cannot be
  selected in the interface.
- Frontend REST and WebSocket synchronization is partial.

## Validation status

Latest measured checks are recorded in
[Testing and validation](../guides/TESTING_AND_VALIDATION.md): 59 tests pass in
the `.venv`, the frontend builds, and Oxlint is blocked by the environment, so
lint is unverified. Browser checks were run on the single-process app with the
simulator. No physical OBD-II adapter has been tested. Design verification
notes are in [the design system](../design/DESIGN_SYSTEM.md#verification).

Software tests do not establish hardware compatibility, safety certification
or security certification.
