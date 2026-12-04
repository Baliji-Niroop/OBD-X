# OBD-X development roadmap

## Implemented and software-tested

- Existing Python CSV screening, CLI, Streamlit workflow, and synthetic logs.
- Unified telemetry types, simulator, CSV replay adapter, and validation
  helpers.
- Read-only OBD polling (selectable in the app) and CAN receive/DBC adapters
  with injected-driver tests; physical hardware remains untested.
- One local server: FastAPI REST/WebSocket and the built React dashboard on one
  port, with an acquisition service that reads the active source once and
  fans out to every client.
- Source switching between the simulator and an OBD-II adapter, with the
  previous source kept when a connection fails.
- Local SQLite vehicles, telemetry, safety alerts, alert acknowledgement, and
  trip records.
- Health reports from stored telemetry or an uploaded CSV, with charts, a text
  download and an offline PDF.
- Signal-backed trip calculations and a React trip history/control view.
- React overview, cockpit, safety display, diagnostics summary, reports,
  hardware, settings, role-based navigation, and explicit placeholder sections
  for unimplemented areas.

## Next engineering priorities

1. Isolate remaining API/database state behind repositories and introduce
   versioned migrations before schema complexity grows.
2. Offer CSV replay as a live source (CSV upload scoring already exists in the
   Reports page) and let the OBD-II source take a WiFi adapter address.
3. Add automated browser interaction tests; the current browser checks are
   manual.
4. Add diagnostics history and DTC/freeze-frame integration only when verified
   protocol responses and definitions are available.
5. Add vehicle-specific calibration and validate trip estimates against
   trusted odometer/energy measurements.
6. Conduct a controlled, read-only physical validation of the OBD-II source
   with an explicitly identified adapter and a vehicle. This is the next
   hardware step; no physical adapter has been tested.
7. Evaluate predictive maintenance only after labeled service/failure data,
   chronological splits, model versioning, and independent validation exist.

## Deferred or blocked

- OEM EV/BMS protocols and cell-level telemetry.
- Manufacturer-specific DTC meanings and service thresholds.
- Maintenance, charging, diagnostic history, and hardware selection workflows.
- WiFi adapter selection and Bluetooth discovery; the port picker lists serial
  ports only and does not prove adapter compatibility.
- Continuous logging while the app is closed; the app records only while its
  server runs.
- Public deployment, authentication, and multi-user data isolation.

This roadmap is planning, not a feature claim. See
[capability status](../architecture/PARAMETER_CAPABILITY_MATRIX.md) and
[consolidated audit](../audit/AUDIT.md).
