# OBD-X system design

## Product boundary

OBD-X is a local, offline vehicle-data screening and engineering project. Its
verified workflows are CSV-based ICE screening, and a simulator-backed
dashboard with reports, PDF export, CSV upload and trip recording. The source
includes a read-only OBD-II source and a CAN prototype; physical connection,
OEM diagnosis, and EV/BMS operation are not verified.

## Runtime data flow

```text
CSV -> pandas normalization -> ICE screening -> score/findings/anomalies/trends
                                    -> Streamlit charts / CLI report
                                    -> dashboard report / PDF (uploaded CSV)

simulator | OBD-II adapter (one active source)
        -> AcquisitionService (one loop per powertrain)
        -> TelemetryRecord batch
              |-> SQLite telemetry (linked to the active trip)
              |-> safety engine -> SQLite alerts
              +-> every /ws/telemetry subscriber -> React

SQLite telemetry (last N minutes) -> ICE screening -> dashboard report / PDF
```

There is exactly one writer of telemetry: the acquisition loop. A subscriber
only forwards batches, so any number of open pages stores each sample once.
Trips are started and ended through REST; while a trip is active, the loop
attaches the samples of that powertrain to it.

### Source selection

The service starts with no source. `POST /api/v1/source` activates the simulator
or the OBD-II source; the OBD-II source becomes active only after the adapter
connects, and on failure the previous source keeps running and the API returns
409. The `port` must be a serial device (`COM3`, `/dev/ttyUSB0`) or a
`socket://host:port` address; anything else is rejected with 422. The OBD-II source polls the standard parameters the
vehicle reports as supported and tags its records as `OBD`. It serves the ICE
view only. CSV replay and the CAN adapter produce the same record shape but are
not selectable in the application.

### Reports

A report builder turns either stored telemetry (last N minutes, at least 10
samples) or an uploaded CSV into one payload: overall score and label,
per-system scores, findings with evidence, anomaly note, data notes, chart
series (at most 300 points per signal) and the plain text. A Matplotlib PDF
renderer on the server produces the downloadable PDF. Nothing leaves the
computer.

## Data contracts

`TelemetryRecord` carries `vehicle_id`, `parameter_id`, a nullable numeric
`value`, `unit`, timestamp, `powertrain`, `source`, adapter metadata, validity,
quality, acquisition state, and optional raw/diagnostic metadata. Unknown or
unsupported measurements must not be replaced with plausible-looking defaults.

Trip metrics accept only valid records with expected normalized signal IDs and
units. Current calculations use speed (`speed_kph`, `km/h`), fuel rate
(`fuel_rate_lph`, `L/h`), and signed battery power (`battery_power_kw`, `kW`).
The simulator supplies signed battery power for the EV view but no fuel rate,
so fuel metrics are normally unavailable. See [trip calculation
assumptions](../guides/TRIP_METRICS.md).

## Safety and evidence policy

- The OBD adapter polls only standard commands reported supported by its
  connected driver. It exposes no command-transmission API. It has been tested
  only with fake drivers.
- CAN support is receive-only and requires a user-supplied DBC plus explicit
  signal mappings. No vehicle identifiers or OEM definitions are bundled.
- The generic coolant alert rule is a software screening default, not an
  OEM temperature limit. It requires debounce and freshness checks.
- Missing, invalid, stale, and unsupported readings remain distinguishable.
- Rule scores, anomaly labels, and trends do not prove a component fault or
  predict a failure date.
- EV high-voltage access is outside the software scope.

## Persistence

SQLite stores vehicles, telemetry, safety alerts, and trips. The database path
defaults to the project-local `data/intellidrive.db`; `OBD_X_DATABASE_PATH`
overrides it. Timestamps are stored as UTC and returned with an offset. At most
one trip per vehicle can be active, enforced by a partial unique index.
Existing telemetry and alert schemas are extended additively. Database
migrations are not yet versioned by Alembic.

## Deferred design

The following are planned interfaces or future work, not implemented services:
physical validation of the OBD-II source; CAN acquisition in the app;
OEM-specific EV/BMS acquisition; a continuous background logger; DTC reading and manufacturer definitions;
diagnostic, maintenance, and charging history; trip calibration against
odometer/OEM measurements; a labeled failure-prediction model; and public
deployment controls.

For module responsibilities see [architecture](ARCHITECTURE.md); for current
feature state see the [capability matrix](PARAMETER_CAPABILITY_MATRIX.md).
