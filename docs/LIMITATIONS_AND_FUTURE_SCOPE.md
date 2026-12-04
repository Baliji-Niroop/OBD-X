# Limitations and Future Scope

## Current Limitations

### Hardware

| Limitation | Detail |
|---|---|
| No physical hardware tested | The ELM327 OBD-II source compiles and unit tests pass using fake drivers. No real adapter or vehicle has been connected. |
| No DTC reading | Stored fault codes (Mode 03), freeze-frame data (Mode 02), and pending codes are not polled. |
| No ECU write | OBD-X is strictly read-only. It cannot clear codes, actuate outputs, or change ECU parameters. |
| CAN bus not wired | `can_adapter.py` prototype exists but is not connected to the application's source-switching logic. |
| EV/BMS adapter stub | `ev_adapter.py` defines the interface; acquisition logic is not implemented. |
| Single vehicle | `vehicle_id` is hardcoded to `"demo-vehicle"`. |

### Analysis

| Limitation | Detail |
|---|---|
| Generic thresholds | All alert and scoring thresholds are automotive engineering rules of thumb, not vehicle-specific service limits. |
| No DTC interpretation | No fault code decoding or symptom mapping. |
| Short analysis window | Health reports analyze the last 10 minutes (default). Long-duration trend analysis is not implemented. |
| No predictive model | The Isolation Forest detects statistical outliers; it does not predict component failure or remaining useful life. |
| Fuel consumption estimate only | MAF-derived fuel consumption uses a stoichiometric assumption. It is not a certified measurement. |

### Software

| Limitation | Detail |
|---|---|
| Local-only | Binds to `127.0.0.1`. Not designed for network access, remote monitoring, or multi-device use. |
| No authentication | Anyone who can access port 8000 can read and control the application. |
| No database pruning | Telemetry accumulates indefinitely. Long sessions will grow the database without bound. |
| No adaptive sample rates | Acquisition runs at a fixed rate with no backpressure to the OBD adapter. |
| No multi-vehicle | Multi-vehicle fleets would need significant architecture changes. |
| Windows-primary | `Run_Dashboard.bat` is Windows-only. macOS/Linux require manual startup commands. |

---

## What This Project Demonstrates

This is a software engineering portfolio project. It demonstrates:

- **Full-stack Python + React architecture**: FastAPI backend with async WebSocket streaming, React SPA with live data.
- **Domain modeling**: OBD-II signal pipeline from adapter interface through Pydantic validation to storage.
- **Real-time systems**: WebSocket fan-out with back-pressure, exponential backoff reconnect, source-epoch state resets.
- **Data engineering**: SQLAlchemy ORM, Isolation Forest anomaly detection, ReportLab PDF generation.
- **Safety-critical design patterns**: debounce, hysteresis, and cooldown in the alert engine to prevent alert fatigue.
- **Role-based UI**: Three user roles with distinct page sets, all gated client-side.
- **Testing**: 59 pytest tests covering API, alert engine, report engine, and data models.

It does not demonstrate a production-ready diagnostic tool and should not be used as one.

---

## Future Scope

The following directions would extend this project toward production capability. They are not implemented.

### Hardware Integration

- **Physical ELM327 testing:** Connect a real adapter to a real vehicle, verify PID support detection, validate signal values against a reference gauge.
- **DTC reading:** Add Mode 03 polling and a DTC code library for human-readable fault descriptions.
- **CAN bus production path:** Wire `can_adapter.py` into the source-switching logic, add DBC file upload, test with a real CAN interface.
- **EV/BMS acquisition:** Partner with an EV owner to test manufacturer-specific PIDs or CAN decoding for a specific model.

### Analysis

- **Vehicle-specific profiles:** Allow the user to select a vehicle make/model/year and load calibrated thresholds from a database.
- **Long-term trending:** Analyze weeks or months of stored telemetry to detect gradual degradation (e.g., coolant temperature slowly climbing over 50 trips).
- **Predictive maintenance model:** Train a time-series model on labeled fault data to predict component failures ahead of time.
- **DTC-to-symptom mapping:** Cross-reference active alerts with known DTC patterns to suggest probable fault locations.

### Infrastructure

- **Network mode:** Add authentication (JWT or session), TLS, and multi-user support for fleet monitoring.
- **Database pruning:** Time-based retention policy to cap database size.
- **Multi-vehicle:** VIN-keyed vehicle registry, per-vehicle signal history and alert state.
- **Mobile dashboard:** Responsive or native mobile UI for real-time monitoring during a drive.
- **Cloud sync:** Optional upload of anonymized trip summaries for fleet analytics.

### Developer Experience

- **End-to-end tests:** Playwright or Cypress tests for key user flows (source switch, alert fire, trip record, PDF download).
- **CI/CD pipeline:** GitHub Actions workflow for lint, test, build on every push.
- **OpenAPI client generation:** Generate TypeScript client types from the FastAPI OpenAPI schema to keep frontend types in sync automatically.
- **Oxlint:** Resolve the Windows Application Control block on the native `.node` module so the configured ESLint-compatible linter can run in CI.
