# Testing and validation

## Repeatable software checks

Run from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
python -m compileall -q src tests
python -m pip check
python scripts/validate_docs.py
```

Run the frontend type-check/build:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run build
```

`npm.cmd run lint` is configured, but Oxlint could not load its native Windows
binding in the current environment because Windows Application Control blocked
the `.node` module. This is an environment-blocked check, not a successful lint.

## Baseline and regression evidence

At the start of the repository audit, `python -m pytest -q` reported 33 passed,
`python -m compileall -q src tests` passed, `python -m pip check` passed, and
`npm run build` passed with a Vite large-bundle warning. Regression tests were
then added for stale safety-alert input, negative fuel-trim trend projection,
and signed-power integration across zero.
See [the consolidated audit](../audit/AUDIT.md) for the final results from
this pass.

The Python API tests use FastAPI's TestClient and an isolated temporary SQLite
database. Adapter tests inject fake OBD/CAN drivers, and the acquisition tests
use a fake OBD-II adapter; they demonstrate code behavior only.

| Test file | Covers |
|---|---|
| `tests/test_analysis.py` | CSV analysis, screening rules, trend calculations |
| `tests/test_streamlit_dashboard.py` | Streamlit dashboard and report behavior |
| `tests/test_telemetry.py` | Telemetry, alerts, adapters, persistence, WebSocket origin, one active trip |
| `tests/test_trips.py` | Trip lifecycle and signal-based metrics |
| `tests/test_report.py` | Live report: sample minimum, EV unavailable, healthy and overheating logs |
| `tests/test_server.py` | One row per sample with two sockets, source switching and failure, fake OBD stream, EV with OBD, report series and PDF, CSV analysis and rejection, static serving |
| `tests/test_simulator.py` | Simulator waveform continues across stream restarts |

## Final audit-pass results

Measured on 2026-12-03:

- `.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider`: **63 passed**,
  one upstream Starlette/httpx deprecation warning. This includes the CSV and
  Streamlit tests, which run inside the project `.venv`.
- `npm run build`: passed TypeScript compilation and the Vite production build.
- `npm run lint`: **not verified.** Windows Application Control prevents loading
  Oxlint's native `.node` binding. This is not a lint pass.
- `python scripts/validate_docs.py`: all local Markdown links, fragments and
  image targets resolved.
- Browser review of the single-process app at `http://127.0.0.1:8000`: every
  page for the three roles loaded with no console errors and no requests to
  other hosts; the simulator fault scenarios changed the live values; a failed
  OBD-II connection (no adapter attached) showed its reason and left the
  simulator active; the Reports page produced a live report with seven charts,
  a CSV upload of an overheating log scored a critical coolant finding, and a
  recorded trip stored 0 duplicate rows. The live-report PDF was rendered to
  images and inspected; the CSV-report PDF was checked by file signature only.
  Reconnection after an API restart was checked earlier against the Vite dev
  server (see F-1 in the audit).

## Evidence classes

- **Software-tested:** deterministic test with synthetic data or an injected
  driver.
- **Ready for physical validation:** software interface exists, but no real
  device/vehicle test has been recorded.
- **Physically verified:** requires repeatable evidence naming adapter,
  vehicle, protocol, conditions, and observed results. There are currently no
  physically verified hardware combinations.

## Not covered yet

- No full Playwright/Vitest frontend component or end-to-end suite. The browser
  checks above were manual.
- No physical OBD-II, CAN, or EV/BMS validation. The OBD-II source has only
  run against fake drivers; the development machine has no serial ports.
- `Run_Dashboard.bat` was exercised with its server and browser steps replaced
  by echo commands, not launched end to end.
- No DTC response or freeze-frame integration test against a real vehicle.
- No predictive failure-model evaluation or remaining-useful-life validation.
- No local Mermaid renderer/validator is installed; Mermaid sources must be
  rendered and reviewed in a compatible viewer before release.
- No performance, packaging reproducibility, or deployment security audit.
