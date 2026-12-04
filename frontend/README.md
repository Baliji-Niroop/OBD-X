# OBD-X React application

The React/TypeScript dashboard for the local OBD-X server. In normal use it is
built into `frontend/dist` and served by the API on `http://127.0.0.1:8000`, so
`Run_Dashboard.bat` in the project root is all you need. It makes no requests
to external hosts.

Data comes from the source you connect on **Connect**: the built-in simulator,
an OBD-II serial adapter, or a network adapter / Raspberry Pi. The app starts
with no source and shows no graphs until one is connected. There is no
sample-snapshot mode. The
**Reports** page scores recent telemetry or an uploaded CSV and downloads the
report as text or PDF. The OBD-II source has been tested with fake drivers only.

## Development

Start the API from the project root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn obd_predictive.server.api:app --host 127.0.0.1 --port 8000
```

In another terminal:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
```

Open `http://127.0.0.1:5173`. The dev server is pinned to port 5173 and stops
with an error if that port is busy, because the API only accepts that origin in
development. In development the app calls the API at `http://127.0.0.1:8000`; in
the production build it uses the page's own origin.

## Build and checks

```powershell
npm.cmd run build
```

`npm.cmd run build` runs the TypeScript project check and the Vite production
build into `dist/`. `npm.cmd run lint` is configured, but Oxlint's native binding
is blocked by Windows Application Control on the development machine, so lint is
unverified. The frontend has no automated component or end-to-end tests.

## Layout

- `src/App.tsx` holds page state, the telemetry WebSocket (with reconnect) and
  the report polling. Pages are code-split and loaded on first visit.
- `src/hooks/useSource.ts` polls `/api/v1/source` and switches sources.
- `src/pages/` has one file per page; `src/components/` holds the shell, tables,
  the SVG chart and gauge, and the shared report view; `src/data/` holds the role and signal
  definitions; `src/services/api.ts` is the only code that calls the API.

See the [architecture](../docs/architecture/ARCHITECTURE.md), the [user
guide](../docs/guides/USER_GUIDE.md) and the [design
system](../docs/design/DESIGN_SYSTEM.md).
