# Data Acquisition

This document describes the complete data pipeline from source to storage.

---

## Pipeline Overview

```
Vehicle / Simulator
      │
      ▼
Acquisition Adapter
(simulator_adapter.py | obd_adapter.py | csv_adapter.py)
      │  List[TelemetryRecord]
      ▼
Acquisition Service
(server/acquisition.py)
      │  per-batch callback
      ▼
Alert Engine                   WebSocket subscribers
(core/alerts.py)               (browser dashboard)
      │                              │
      ▼                              │
SQLite Database ◄──────────────────┘
(core/database.py)
      │
      ▼
REST API + Report Engine
(server/api.py | server/report.py)
      │
      ▼
React Dashboard / PDF / CLI
```

---

## Acquisition Adapters

All adapters implement the `BaseAdapter` interface defined in `acquisition/base_adapter.py`. Each adapter runs in its own asyncio task managed by the `AcquisitionService`.

### SimulatorAdapter (`acquisition/simulator_adapter.py`)

Generates synthetic telemetry at approximately 1 Hz. Supports ICE and EV profiles with configurable fault injection.

**ICE signals produced:**

| Parameter ID | Signal | Unit | Nominal range |
|---|---|---|---|
| `speed_kph` | Vehicle speed | km/h | 0 – 160 |
| `rpm` | Engine speed | rpm | 650 – 4 500 (idle to cruise) |
| `coolant_c` | Coolant temperature | °C | 80 – 95 |
| `voltage_v` | Control-module voltage | V | 13.5 – 14.8 |
| `stft_pct` | Short-term fuel trim | % | −5 to +5 |
| `ltft_pct` | Long-term fuel trim | % | −5 to +5 |
| `load_pct` | Engine load | % | 20 – 80 |
| `throttle_pct` | Throttle position | % | 0 – 100 |
| `intake_air_temp_c` | Intake air temperature | °C | 20 – 40 |
| `intake_pressure_kpa` | Intake manifold pressure | kPa | 30 – 100 |
| `maf_gps` | Mass air flow | g/s | 2 – 20 |

**EV signals produced:**

| Parameter ID | Signal | Unit | Nominal range |
|---|---|---|---|
| `speed_kph` | Vehicle speed | km/h | 0 – 160 |
| `battery_soc_pct` | Battery state of charge | % | 20 – 90 |
| `battery_temp_c` | Battery temperature | °C | 20 – 35 |
| `battery_power_kw` | Signed battery power (+discharge / −regen) | kW | −50 to +80 |

**Fault modes:**

| Mode | Effect |
|---|---|
| `normal` | Nominal signal values |
| `overheat` | `coolant_c` ramped above 105 °C |
| `low_voltage` | `voltage_v` falls from 14.2 V to about 11.2 V in 30 seconds |
| `rough_idle` | Vehicle stationary, unstable `rpm`, larger fuel-trim swings |
| `ev_degradation` | Warmer battery and weaker `battery_power_kw` |

All simulated data has `source = "SIMULATED"` and `validity = "VALID"` unless a fault scenario explicitly marks a value as estimated.

### OBD-II Adapter (`acquisition/obd_adapter.py`)

Connects to a physical vehicle via an ELM327-compatible USB or Bluetooth serial adapter using the `python-obd` library.

**Operating principles:**
1. Opens the serial port at the configured baud rate.
2. Calls `obd.OBD.supported_commands` to determine which PIDs the ECU reports as supported.
3. Polls **only** those supported commands, never issuing unsupported PIDs.
4. Maps OBD response objects to `TelemetryRecord` with appropriate units and validity flags.
5. Records `validity = "UNSUPPORTED"` and `value = None` for any parameter the ECU does not support.

**Hardware tested:** None. All adapter tests use injected/fake `python-obd` drivers. No physical adapter or vehicle has been used with this codebase.

### CSV Adapter (`acquisition/csv_adapter.py`)

Reads OBD-II log files produced by aftermarket loggers (e.g., Torque Pro, OBD Auto Doctor, CarScanner).

**Column matching:** The adapter maintains a table of known column-name variants (e.g., `"Speed (OBD)(km/h)"`, `"Vehicle Speed"`, `"speed_kph"`) and maps them to canonical `parameter_id` values. Unrecognised columns are silently skipped.

**Replay source:** Replayed CSV records are tagged `source = "CSV"` and `validity = "VALID"` for numeric values, `"INVALID"` for unparseable cells.

---

## Acquisition Service (`server/acquisition.py`)

The `AcquisitionService` manages a single active adapter at a time and distributes telemetry to:

1. **WebSocket subscribers** — the React dashboard connects via `WebSocket /ws/telemetry?powertrain=ICE`. The service maintains a per-powertrain asyncio queue for each connected client.
2. **The batch callback** — a coroutine passed at construction time (`_process_batch` in `api.py`) that persists records to SQLite and runs the alert engine.

Switching the active source (`POST /api/v1/source`) shuts down the current adapter gracefully before starting the new one. If the new adapter fails to start, the service reports an error but does not restart the previous adapter automatically — this is a deliberate design decision to prevent silent reconnects to a faulty OBD port.

---

## Telemetry Record Model (`core/telemetry.py`)

Every measurement is a `TelemetryRecord` Pydantic model:

```python
class TelemetryRecord(BaseModel):
    vehicle_id: str
    parameter_id: str           # Canonical signal name, e.g. "coolant_c"
    parameter_name: str | None  # Human-readable name, e.g. "Coolant Temperature"
    value: float | None         # None if unsupported or invalid
    unit: str | None            # SI unit string, e.g. "°C", "rpm", "km/h"
    timestamp: datetime         # UTC, timezone-aware
    powertrain: Powertrain      # ICE | EV | UNKNOWN
    source: TelemetrySource     # SIMULATED | OBD | CSV | REPLAY | CAN | UNSUPPORTED
    adapter_id: str | None
    validity: TelemetryQuality  # VALID | INVALID | STALE | UNSUPPORTED | ESTIMATED
    data_quality: float         # 0.0 – 1.0 quality score
    acquisition_status: AcquisitionStatus
    raw_value: str | int | float | None
    diagnostic_metadata: dict[str, Any]
```

A model validator enforces that `UNSUPPORTED` and `INVALID` records have `value = None`.

---

## Persistence (`core/database.py`)

Records are written to a SQLite database via SQLAlchemy 2.x. The schema has four tables:

| Table | Purpose |
|---|---|
| `vehicles` | Vehicle registry (id, name, powertrain) |
| `telemetry` | Individual telemetry records |
| `alerts` | Triggered safety alerts |
| `trips` | Trip sessions with computed summaries |

The `telemetry` table retains all records indefinitely. No automatic pruning is implemented. For long-running sessions, database size should be monitored.

---

## Alert Engine (`core/alerts.py`)

The `SafetyAlertEngine` evaluates each incoming telemetry batch against a configurable rule set.

**Rule properties:**

| Property | Description |
|---|---|
| `parameter_id` | Signal to monitor |
| `threshold` | Trigger value |
| `direction` | `"above"` or `"below"` |
| `severity` | `INFO` \| `WARNING` \| `CRITICAL` |
| `hysteresis` | Dead-band to prevent oscillation on trigger exit |
| `debounce_samples` | Consecutive samples required before firing |
| `cooldown_s` | Minimum seconds between repeat alerts for the same rule (default 60 s) |

**Currently configured rules** (see `server/api.py` lifespan):

| Parameter | Direction | Threshold | Severity |
|---|---|---|---|
| `coolant_c` | above | 105 °C | WARNING |
| `rpm` | above | 6 500 rpm | WARNING |
| `voltage_v` | below | 11.5 V | WARNING |
| `load_pct` | above | 97 % | INFO |
| `stft_pct` | above | +25 % | INFO |
| `battery_soc_pct` | below | 10 % | WARNING |
| `battery_temp_c` | above | 45 °C | WARNING |

All thresholds are generic screening values. They are not vehicle-specific service limits.

---

## Data Quality Fields

| Field | Meaning |
|---|---|
| `validity = VALID` | The value is a real measurement within plausible range. |
| `validity = INVALID` | The ECU returned an error response or an out-of-range value. `value` is null. |
| `validity = STALE` | The timestamp is older than the acquisition cycle permits. |
| `validity = UNSUPPORTED` | The ECU reported this parameter as not supported. `value` is null. |
| `validity = ESTIMATED` | The value was computed or interpolated, not directly measured. |
| `data_quality` | Float 0.0 – 1.0 from the adapter. 1.0 means high confidence; < 0.5 means degraded quality. |

---

## Limitations

- **No DTC retrieval.** Mode 03 (read stored codes) is not polled.
- **No freeze-frame data.** Mode 02 is not polled.
- **No adaptive data.** Mode 09 (vehicle info, calibration IDs) is not polled.
- **Single vehicle.** The API is hardcoded to `vehicle_id = "demo-vehicle"`. Multi-vehicle support is not implemented.
- **No adaptive sample rates.** The acquisition loop runs at a fixed rate. No dynamic backpressure or rate limiting is implemented for the OBD adapter.
- **CAN and EV/BMS acquisition stubs only.** `can_adapter.py` and `ev_adapter.py` contain interface definitions but no live acquisition logic.
