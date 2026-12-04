# Installation and Setup

## Prerequisites

| Requirement | Minimum | Notes |
|---|---|---|
| Python | 3.10 | 3.11 or 3.12 recommended for best performance |
| Node.js | 18 LTS | Required to build the React dashboard |
| npm | 9+ | Bundled with Node.js |
| Operating system | Windows 10 or later | macOS and Linux supported with minor path adjustments |
| Disk space | ~300 MB | Includes Python virtualenv and Node.js modules |

**OBD-II hardware (optional):** An ELM327-compatible USB or Bluetooth adapter is required only if you want to connect to a real vehicle. The built-in simulator works without any hardware.

---

## Quick Start (Windows)

```powershell
# 1. Clone the repository
git clone https://github.com/Baliji-Niroop/OBD-II-X.git
cd "OBD-II X"

# 2. Create a Python virtual environment
python -m venv .venv

# 3. Install the Python package (core dependencies)
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# 4. Run the launcher
Run_Dashboard.bat
```

The launcher:
1. Verifies the Python environment.
2. Installs Node.js dependencies (`npm ci`) if `frontend/node_modules` is absent.
3. Builds the React dashboard (`npm run build`).
4. Checks that port 8000 is free.
5. Starts the FastAPI server on `http://127.0.0.1:8000`.
6. Opens the dashboard in the default browser.

---

## Manual Installation

### Python Environment

```powershell
# Core dependencies (required)
.\.venv\Scripts\python.exe -m pip install -e "."

# Development and testing tools
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"

# OBD-II hardware support (ELM327)
.\.venv\Scripts\python.exe -m pip install -e ".[hardware]"

# CAN bus libraries (python-can, cantools) — acquisition not yet implemented
.\.venv\Scripts\python.exe -m pip install -e ".[can]"
```

### React Dashboard

```powershell
Set-Location frontend
npm.cmd ci          # Install exact versions from package-lock.json
npm.cmd run build   # Compile TypeScript, bundle with Vite → frontend/dist/
```

The FastAPI server serves `frontend/dist/` as static files. No separate web server is required.

---

## Development Mode

Run the API and the Vite dev server separately for hot-module reload.

```powershell
# Terminal 1 — Python API server
.\.venv\Scripts\python.exe -m uvicorn obd_predictive.server.api:app --host 127.0.0.1 --port 8000 --reload
```

```powershell
# Terminal 2 — Vite dev server
Set-Location frontend
npm.cmd run dev
```

Open `http://127.0.0.1:5173`. The Vite dev server is pinned to port 5173 (`strictPort: true`) because the API's CORS and WebSocket allow-list is locked to that origin in development.

---

## Streamlit CSV Analyzer (Optional)

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Upload OBD-II CSV logs (oldest session first) or use the bundled synthetic samples. Output files (`report.txt`, `dashboard.png`) are written to the `output/` directory.

---

## Command-Line Screening Tool

```powershell
# Generate synthetic sample CSVs
obd-make-samples

# Screen one or more CSV sessions
obd-diagnosis data/sample/session_1.csv data/sample/session_2.csv --interval-days 30

# Custom output directory
obd-diagnosis data/sample/session_1.csv --output-dir C:\MyReports
```

---

## Database Location

The SQLite database defaults to `data/intellidrive.db` relative to the project root. Override it with an environment variable:

```powershell
$env:OBD_X_DATABASE_PATH = "C:\local-data\obd-x.db"
```

The database may contain sensitive vehicle data. It is listed in `.gitignore` and is never committed.

---

## Running Tests

```powershell
# Full test suite
.\.venv\Scripts\python.exe -m pytest -q

# Compile-check all Python source
python -m compileall -q src tests

# Validate documentation links
python scripts/validate_docs.py

# Type-check and build the frontend
Set-Location frontend
npm.cmd run build
```

Expected output: 63 tests pass, 0 failures, 1 deprecation warning (httpx + Starlette version mismatch — no functional impact).

---

## Configuration

### Streamlit Theme

`.streamlit/config.toml` sets the dark theme for the Streamlit analyzer. It has no effect on the React dashboard.

### API Server

The FastAPI server has no configuration file. All adjustable values are environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `OBD_X_DATABASE_PATH` | `data/intellidrive.db` | Absolute path to the SQLite database |

### CORS and WebSocket Origins

The API's allowed origins are defined in `src/obd_predictive/server/api.py`:

```python
ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
```

The server binds to `127.0.0.1` only. It is not intended to be exposed on a network.

---

## macOS / Linux Notes

The `Run_Dashboard.bat` launcher is Windows-specific. On macOS or Linux:

```bash
# Start the API server
.venv/bin/python -m uvicorn obd_predictive.server.api:app --host 127.0.0.1 --port 8000

# In a second terminal, build and serve the frontend
cd frontend
npm ci
npm run build
# The API server serves frontend/dist/ automatically
```

Serial port paths for OBD-II adapters on Linux follow `/dev/ttyUSB0` conventions rather than `COM3` Windows paths. Set the port in the **Connect** page.
