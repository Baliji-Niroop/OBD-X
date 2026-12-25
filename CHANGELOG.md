# Changelog

## Unreleased

### Changed

- Overall health is now the lowest system score, not the average, and a critical
  finding caps it at 64 (POOR). Healthy systems no longer hide a faulty one.

### Fixed

- The simulator's low-voltage scenario falls below the 11.5 V alert limit, so it
  raises a live alert.
- Documentation: score labels, simulator scenario names, and a chart library that
  is no longer used.

## 1.1.0 - 2026-12-24

The three dated sections below, up to 1.0.0, are part of this release.

### Added

- GitHub Actions runs the Python tests on Linux and Windows, checks the
  documentation links, and lints and builds the dashboard.

### Fixed

- CAN decode crash, WebSocket disconnect handling, CSV alias matching and the
  database migration default.
- Trend projections round the same way on every platform.
- Repository links and a broken documentation link.
- `Run_Dashboard.bat` no longer reports a failed install on the first run when
  the install succeeded.
- Chart lines stay inside the plot instead of running over the title.
- The simulator's engine speed follows its road speed, and its rough-idle
  scenario is stationary, so the report can detect it.

### 1.1.0 work: light redesign and connect-first flow, 2026-12-04

#### Changed

- The dashboard uses a light neutral theme with soft per-signal icon tiles,
  press and hover animations, and a custom SVG chart and gauge. The chart
  library is removed; the entry bundle is about 81 KB gzipped and pages load on
  first visit.
- **Connect** is the first page for every role and replaces the setup wizard
  and Hardware & Connections. It offers an OBD-II serial port (auto-detect or a
  listed port, with rescan), a network adapter or Raspberry Pi (`socket://host:port`),
  the built-in simulator with scenarios, and a CSV entry point.
- The app starts with no source. Overview, Live Cockpit, Diagnostics and the
  engine and battery pages show a "no data source" prompt instead of empty
  tiles and graphs until a source is connected.
- Graphs are drawn only from readings received since the source connected, and
  only for signals with at least two readings. Engine and battery analytics
  list the required signals first.
- Vehicle History reads stored data on demand and hides simulated rows unless
  you include them.
- `Run_Dashboard.bat` rebuilds the dashboard only when the sources changed and
  opens the browser as soon as the API answers.

#### Added

- `GET /api/v1/source?rescan=true`; the serial-port list is otherwise cached for
  5 seconds. `GET /api/v1/telemetry/history?include_simulated=false` and
  `limit` on `GET /api/v1/alerts`.
- `POST /api/v1/source` rejects a `port` that is not a serial device or a
  `socket://host:port` address (422).
- An error boundary that offers a reload when a page cannot load.

#### Fixed

- The old setup wizard offered simulator scenarios the API rejects (`lean`,
  `ev_thermal`) and never listed detected serial ports.
- EV live cockpit showed three signals instead of four.
- The API tests assumed the simulator was the default source and hung once the
  service started with no source; they now select the simulator explicitly, and
  a new test pins the no-source default. The suite runs in about 6 seconds.

### 1.1.0 work: one local app, 2026-12-03

#### Added

- One local, offline server: the API, the telemetry WebSocket and the built
  dashboard run in one process at `http://127.0.0.1:8000`. `Run_Dashboard.bat`
  is the single launcher; it rebuilds the dashboard on each start.
- Source switching on Hardware & Connections between the built-in simulator and
  a read-only ELM327 OBD-II adapter (serial port picker). A failed switch keeps
  the previous source and shows the reason. `GET` and `POST /api/v1/source`.
- An acquisition service that reads the active source once per powertrain,
  stores each sample once and fans it out to every client.
- Health reports from the last N minutes of stored telemetry or from an uploaded
  CSV, with per-system scores, findings with evidence, a chart for every signal,
  a text download and an offline PDF (`/api/v1/report`, `/api/v1/report.pdf`,
  `/api/v1/analyze/csv`, `/api/v1/analyze/csv.pdf`). CSV uploads are limited to
  10 MB.
- Role-based navigation (car owner, mechanic, fleet operator) and simulator
  fault scenarios (overheating, low voltage, rough idle, battery degradation).
- The `hardware` extra now installs `obd` and `pyserial`. CAN libraries are the
  separate `can` extra.
- Source modules are grouped into `acquisition/`, `core/`, `server/` and
  `analysis/` packages; documents are grouped into `guides/`, `architecture/`,
  `hardware/` and `project/`.

#### Changed

- The dashboard no longer has a sample-snapshot mode; data always comes from the
  active source.
- Timestamps are stored and returned as UTC with an offset.
- The simulator waveform follows a continuous process clock, and fault ramps
  start from the moment a scenario is selected.
- The WebSocket accepts only local origins. The dashboard reconnects on its own
  after the server restarts.
- At most one trip per vehicle can be active.
- Alerts that start during a cooldown are announced when the cooldown ends.

#### Removed

- `GET /api/v1/connection`, `GET /api/v1/telemetry/live` and
  `POST /api/v1/trips/{trip_id}/telemetry`. Clients no longer post telemetry.
- The separate React dev-server step from the launcher. `npm run dev` remains
  for development, pinned to port 5173.

#### Known limits

- The OBD-II source has been tested with fake drivers only; no physical adapter
  or vehicle has been tested.
- The project `.venv` runs pandas 3.1.1 because a newer build was blocked on the
  development machine; `pandas` is not pinned in `pyproject.toml`.
- Open audit items are listed in [the audit](docs/audit/AUDIT.md).

### 1.1.0 work: OBD-X audit and correctness

- Reproduced and fixed stale safety-alert input, negative fuel-trim trend
  projection, and signed battery-power integration across zero.
- Anchored the local database default to the project root and isolated API
  tests from the persistent local database.
- Removed fabricated dashboard values, refreshed documentation and audit
  references, and retained local user data and outputs.
- Clarified unevaluated sample alerts and stopped Trip Analytics from calling
  the API when sample mode is selected. Sample mode has since been removed.
- Corrected the Windows React/API launcher to honor the project environment
  and avoid nested path quoting.
- Physical OBD/CAN/EV hardware validation and frontend end-to-end testing remain
  open.

## 1.0.0 - Initial release (2026-10-13)

- Initial release.
