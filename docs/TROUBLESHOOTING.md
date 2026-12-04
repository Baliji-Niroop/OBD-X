# Troubleshooting

## Application Won't Start

### "Port 8000 is already in use"

A previous server instance is still running. Find and stop it:

```powershell
netstat -ano | findstr :8000
# Note the PID in the last column
taskkill /PID <pid> /F
```

Then start OBD-X again.

### "ModuleNotFoundError: No module named 'obd_predictive'"

The Python package is not installed in the active virtual environment.

```powershell
.\.venv\Scripts\python.exe -m pip install -e "."
```

### "No module named 'uvicorn'" or similar

The virtual environment was not activated, or the install is incomplete.

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

### React dashboard shows blank page or 404

The frontend was not built. Run:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run build
```

Then restart the server. The build output goes to `frontend/dist/`, which FastAPI serves as static files.

---

## WebSocket / Live Data Issues

### "Live Cockpit shows no data" or values frozen

1. Check that the simulator is selected as the source (source indicator in topbar/sidebar).
2. Refresh the browser page (the WebSocket reconnects automatically, but a hard refresh resets all state).
3. Check the browser console for WebSocket errors (F12 → Console).
4. Verify the server is running: visit `http://127.0.0.1:8000/api/health` — it should return `{"status":"ok"}`.

### Values briefly disappear and reappear

This is the WebSocket reconnect cycle. The connection dropped and reconnected. Check for network-related issues (VPN, firewall, proxy) or high CPU load on the server.

### Source shows "ERROR"

A source switch failed. The previous source keeps running (or there is still no source). The error at the top of the **Connect** page describes the specific failure.

---

## OBD-II Adapter Issues

> These sections describe expected troubleshooting steps. No physical adapter has been tested with this codebase.

### "OBD support not installed"

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[hardware]"
```
Restart the server after installing.

### No ports appear in the COM port dropdown

- Check Device Manager for COM ports.
- For Bluetooth adapters: pair the device first (Windows Settings → Bluetooth → Add device), then check Device Manager for the assigned COM port.
- Try unplugging and re-plugging the USB adapter.

### Connection fails with error

- Confirm the vehicle ignition is on (ACC or ON position).
- Confirm the COM port number matches Device Manager.
- Some ELM327 clones have firmware issues with auto-detection. Try connecting with the engine running.
- If a Bluetooth adapter creates two COM ports (incoming/outgoing), try both.

### All parameters show UNSUPPORTED

- Some vehicles need the engine running (not just ignition on) for Mode 01 responses.
- Some older vehicles need an engine warmup period.
- Diesel vehicles support a different PID set than petrol vehicles.

---

## Report Issues

### "Report unavailable — insufficient data"

The report requires at least 10 telemetry samples in the analysis window (default: last 10 minutes). Wait a few minutes with the simulator running, then request the report again.

### PDF download is empty or corrupted

This can happen if the report generation encountered an error. Check the server output for a Python traceback. The plain-text report (`/api/v1/report`) often succeeds when the PDF path fails; use it to verify the data first.

### CSV upload fails with 422

- The CSV must have column names. OBD-X looks for recognized column-name variants (e.g., `"Speed (OBD)(km/h)"`, `"Vehicle Speed"`, `"speed_kph"`).
- If no recognized columns are found, the report will show no findings. Check `docs/DATA_ACQUISITION.md` for the supported column-name list.
- Maximum file size: 10 MB.

---

## Alert Issues

### No alerts fire in `overheat` fault mode

- The alert engine requires `debounce_samples` consecutive qualifying readings before firing. With the simulator at 1 Hz, this takes 2–3 seconds.
- Check that the coolant alert rule is active: visit `GET /api/v1/alerts/evaluate` or verify the server started without errors.
- The alert has a 60-second cooldown. If it already fired once, it won't repeat for 60 seconds.

### Alert fired but not shown on Safety Centre page

- Refresh the page. The Safety Centre polls for alerts on mount.
- Check `GET /api/v1/alerts` to verify the alert is in the database.

---

## Frontend Issues

### Role switch doesn't change available pages

- The role is stored in `localStorage`. If the page is cached, do a hard refresh (Ctrl+Shift+R).
- Check that the role was actually changed: **Settings** page should show the new role selected.

### Browser shows "Failed to fetch" errors

- The API server is not running. Start it and refresh.
- A CORS error can appear if the browser and server are on different ports. In development mode (Vite on port 5173, API on port 8000), `http://127.0.0.1:5173` is in the API's CORS allow-list. `http://localhost:5173` is also allowed.

---

## Test Failures

### Tests fail with "address already in use"

Another test run is still running. Wait for it to finish or kill it.

### "httpx" deprecation warning

One `DeprecationWarning` from `httpx` + Starlette version mismatch is expected and has no functional impact. It can be suppressed with:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -W ignore::DeprecationWarning
```

### Frontend build fails

```powershell
Set-Location frontend
npm.cmd ci      # Reinstall exact dependency versions
npm.cmd run build
```

If `npm.cmd ci` fails with peer dependency errors, check Node.js version (`node --version`; requires 18 LTS or later).

---

## Resetting the Database

The SQLite database is at `data/intellidrive.db`. To start fresh:

```powershell
Remove-Item data\intellidrive.db
```

The server recreates the schema on next startup. All stored telemetry, alerts, trips, and vehicle records are lost.

To use a different database path without deleting the original:

```powershell
$env:OBD_X_DATABASE_PATH = "C:\path\to\fresh.db"
```
