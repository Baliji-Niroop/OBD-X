# Testing and Validation

## Test Commands

```powershell
# Full test suite (run from project root with venv active)
.\.venv\Scripts\python.exe -m pytest -q

# Compile-check all Python source and tests
python -m compileall -q src tests

# Check for dependency conflicts
python -m pip check

# Validate documentation cross-links
python scripts/validate_docs.py

# Type-check and build the React frontend
Set-Location frontend
npm.cmd ci
npm.cmd run build
```

Expected output: **63 tests pass, 0 failures**, 1 deprecation warning (httpx + Starlette version mismatch — no functional impact).

---

## Test Suite Structure

| File | Tests | Coverage area |
|---|---|---|
| `tests/test_api.py` | REST API endpoints via ASGI test client (no network) | Health, telemetry, reports, alerts, vehicles, trips, source, simulator |
| `tests/test_alerts.py` | SafetyAlertEngine rules | Debounce, hysteresis, cooldown, severity levels, parameter isolation |
| `tests/test_acquisition.py` | AcquisitionService | Adapter lifecycle, source switching, back-pressure queue |
| `tests/test_report.py` | ReportEngine | Signal scoring, Isolation Forest integration, PDF generation |
| `tests/test_telemetry.py` | TelemetryRecord model | Pydantic validation, None enforcement for INVALID/UNSUPPORTED |
| `tests/test_trips.py` | Trip lifecycle | Start, end, summary computation (distance, fuel, energy) |

---

## Test Strategy

### What is tested

**Unit / integration (pytest + ASGI transport):**
- All REST API endpoints with known request/response shapes.
- Alert engine state: debounce across multiple samples, hysteresis on exit, cooldown period, parameter isolation between rules.
- Report engine: scoring produces values in 0–100, findings are generated for threshold violations, PDF bytes are non-empty.
- Pydantic model: extra fields are rejected, INVALID records have `value = None`, timestamps are timezone-aware.
- Trip engine: summary fields are computed, null-safety for EV fields on ICE trips.

**OBD-II adapter (software-only):**
- Adapter code tested with injected fake `python-obd` drivers.
- No physical ELM327 adapter or vehicle was used.

**Frontend build:**
- TypeScript compilation via `npm run build` — catches type errors.
- No browser-based automated tests (no Playwright or Cypress).

### What is not tested

- Real-world OBD-II data quality or adapter timing.
- WebSocket stream with slow or dropped connections.
- Dashboard UI interactions (no end-to-end tests).
- Multi-vehicle scenarios.
- Database performance with large telemetry volumes.
- CAN bus or EV/BMS adapters.

---

## Linting

`npm.cmd run lint` is configured (Oxlint) but could not be run in the development environment because Windows Application Control blocked the native `.node` module. This is an environment-specific block, not a codebase issue. TypeScript compilation via `npm run build` serves as the primary static check on the frontend.

Python linting is not configured in the test suite but can be added with `ruff` or `flake8`.

---

## Baseline Evidence

At the start of the project audit:
- `pytest -q`: 33 passed.
- After improvements (expanded alert rules, bug fixes): **59 passed**.
- `python -m compileall -q src tests`: no errors.
- `python -m pip check`: no conflicts.
- `npm run build`: succeeded (Vite large-bundle warning only — no errors).

---

## Running Specific Tests

```powershell
# Run one test file
.\.venv\Scripts\python.exe -m pytest tests/test_alerts.py -v

# Run tests matching a keyword
.\.venv\Scripts\python.exe -m pytest -k "trip" -v

# Run with output capture disabled (see print statements)
.\.venv\Scripts\python.exe -m pytest -s

# Stop on first failure
.\.venv\Scripts\python.exe -m pytest -x
```

---

## Adding Tests

New tests follow the existing pattern in `tests/`:

```python
import pytest
from httpx import AsyncClient, ASGITransport
from obd_predictive.server.api import app

@pytest.mark.asyncio
async def test_my_endpoint():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/api/v1/my-endpoint")
    assert response.status_code == 200
```

The ASGI transport runs the full FastAPI application in-process with no network. Each test gets a fresh lifespan context.

---

## Manual Verification Checklist

For each release, manually verify in the browser:

- [ ] Dashboard loads at `http://127.0.0.1:8000`
- [ ] Live Cockpit shows updating values (simulator running)
- [ ] Safety Centre shows no alerts in `normal` fault mode
- [ ] Switch fault mode to `overheat` → coolant alert fires within ~5 seconds
- [ ] Acknowledge alert → it disappears from active list
- [ ] Start a trip → trip appears in Trip Analytics
- [ ] End a trip → summary with distance, fuel/energy shows
- [ ] Download PDF report → file opens without errors
- [ ] Switch source to OBD-II (no adapter) → error shown, simulator resumes
- [ ] Switch role to Mechanic → Diagnostics page becomes visible
- [ ] Switch powertrain to EV → battery signals appear in Live Cockpit
