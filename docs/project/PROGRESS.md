# Project progress

## Phase 1 — Data format
- [x] Confirmed the project reads OBD-II CSV exports with common app-style headers.
- [x] Kept the input format simple: CSV logs, optional date names, and numeric sensor values.

## Phase 2 — Data loader
- [x] Added CSV reading and delimiter detection.
- [x] Matched common headers to normalized signal names.
- [x] Converted Fahrenheit coolant readings before analysis.

## Phase 3 — Rule checks
- [x] Added cooling checks for overheating and underheat risk.
- [x] Added charging and battery checks for voltage deviations.
- [x] Added fuel trim warnings for lean/rich drift.
- [x] Added idle and RPM-based engine checks.

## Phase 4 — Health scoring
- [x] Created a transparent scoring model from rule findings.
- [x] Kept scores at the supported-system level instead of inventing vehicle-wide conclusions.

## Phase 5 — Anomaly detection
- [x] Added Isolation Forest-based unusual-pattern detection.
- [x] Kept anomaly warnings separate from fault claims.

## Phase 6 — Trend projection
- [x] Added date detection from filenames and timestamp columns.
- [x] Added straight-line trend estimates for dated logs.
- [x] Labeled the output as indicative and not a life prediction.

## Phase 7 — CLI workflow
- [x] Added a command-line diagnosis tool.
- [x] Added a synthetic data generator for demo runs.

## Phase 8 — Dashboard
- [x] Added a static matplotlib dashboard image.
- [x] Added an interactive Streamlit dashboard for uploaded logs.

## Phase 9 — Tests
- [x] Added regression tests for analysis, trends, and dashboard rendering.
- [x] Kept checks focused on the current behavior and supported CSV flows.

## Phase 10 — Launchers and packaging
- [x] Added Windows helper scripts for setup and launch.
- [x] Added editable package metadata and a dev install route.

## Phase 11 — Documentation
- [x] Reworked the main README for a quick first-time understanding.
- [x] Added architecture, rule details, and progress notes.
- [x] Added repo hygiene and project-entry improvements.

## Phase 12 — Polish
- [x] Expanded the synthetic demo dataset to five logs.
- [x] Fixed anomaly-plot rendering when logs have no elapsed-time column.
- [x] Added regression tests; an active CI workflow is not present in the current repository.
- [x] Added a changelog.

## Phase 13 — OBD-X platform foundations
- [x] Added unified telemetry, simulation, and CSV replay interfaces.
- [x] Added local FastAPI/WebSocket services and SQLite persistence.
- [x] Added safety alerts, history, acknowledgement, and trip lifecycle.
- [x] Added read-only OBD/CAN adapter prototypes with fake-driver tests.
- [x] Kept physical hardware status explicitly unverified.

## Phase 14 — Repository audit and correctness
- [x] Recorded a complete maintained-file inventory and dependency/reference map.
- [x] Isolated API integration tests from the persistent local database.
- [x] Added freshness checking before safety alerts are emitted.
- [x] Corrected the negative fuel-trim trend projection.
- [x] Corrected signed EV energy integration when sampled power crosses zero.
- [x] Made sample-mode alert and trip states truthful; checked responsive layout and reduced motion in a browser.
- [x] Updated architecture and user-facing documentation to the implemented state.
- [ ] Render and visually inspect the Mermaid diagrams (no local renderer is installed).
- [ ] Validate an identified hardware/vehicle combination physically.

## Phase 15 — One local app (2026-12-03)
- [x] Added an acquisition service: one loop per powertrain reads the active source once, stores once and fans out to every WebSocket.
- [x] Added source switching between the simulator and a read-only OBD-II adapter, with the previous source kept when a connection fails.
- [x] Added health reports from stored telemetry or an uploaded CSV, with charts, text download and an offline PDF.
- [x] Served the built dashboard and the API from one process and made `Run_Dashboard.bat` the single launcher.
- [x] Removed the sample-snapshot mode and the `connection`, `telemetry/live` and trip-telemetry endpoints.
- [x] Made the simulator waveform continuous across reloads and restarts.
- [ ] Validate the OBD-II source on a physical adapter and vehicle (tested with fake drivers only).
