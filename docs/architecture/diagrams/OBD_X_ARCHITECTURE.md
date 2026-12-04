# OBD-X runtime and data flow

The solid lines below describe the current runtime. Dashed lines mark adapter
prototypes that are not selectable in the application.

```mermaid
flowchart LR
  subgraph CSV["CSV screening runtime"]
    Files["CSV files"] --> Loader["load_log / column normalization"]
    Loader --> Checks["ICE rules, scoring, anomaly and trend analysis"]
    Checks --> Streamlit["Streamlit dashboard"]
    Checks --> CLI["CLI report and static dashboard"]
  end

  subgraph App["One local server: React dashboard, REST and WebSocket"]
    Sim["SimulatorAdapter"] --> Service["AcquisitionService: one loop per powertrain"]
    OBD["Read-only OBD-II adapter"] --> Service
    Service --> Model["TelemetryRecord batches"]
    Model --> TelemetryDB["SQLite telemetry"]
    Model --> Alerts["SafetyAlertEngine"]
    Alerts --> AlertDB["SQLite alerts"]
    Model --> Socket["WebSocket subscribers"]
    Socket --> UI["React dashboard"]
    UI --> Trips["Trip REST lifecycle"]
    Trips --> TripDB["SQLite trips and summaries"]
    TelemetryDB --> Report["Report builder and PDF renderer"]
    Upload["Uploaded CSV"] --> Report
    Report --> UI
  end

  subgraph AdapterPrototypes["Adapter prototypes; not selectable in the app"]
    CSVReplay["CSV replay adapter"]
    CAN["Receive-only CAN / explicit DBC"]
    EV["EV/BMS placeholder"]
  end

  CSVReplay -.-> Model
  CAN -.-> Model
  EV -.-> Model
```

```mermaid
flowchart TD
  Input["Telemetry record"] --> Quality{"VALID and finite value?"}
  Quality -- No --> Ignore["Do not advance alert rule"]
  Quality -- Yes --> Fresh{"Timestamp within freshness bounds?"}
  Fresh -- No --> Ignore
  Fresh -- Yes --> Threshold{"Configured rule crossed?"}
  Threshold -- No --> Reset["Clear pending samples when below reset boundary"]
  Threshold -- Yes --> Debounce{"Required consecutive samples reached?"}
  Debounce -- No --> Pending["Keep pending count"]
  Debounce -- Yes --> Cooldown{"Alert cooldown elapsed?"}
  Cooldown -- No --> Active["Keep rule active; do not emit duplicate"]
  Cooldown -- Yes --> Emit["Persist evidence-backed screening alert"]
  Emit --> Active
  Active --> Hysteresis{"Value below hysteresis exit boundary?"}
  Hysteresis -- No --> Active
  Hysteresis -- Yes --> Reset
```

The second flow represents the alert engine's intended state handling; no
diagram implies an OEM safety certification. For source implementation see
[alerts.py](../../../src/obd_predictive/core/alerts.py), [acquisition.py](../../../src/obd_predictive/server/acquisition.py),
[api.py](../../../src/obd_predictive/server/api.py), and [architecture notes](../ARCHITECTURE.md).
