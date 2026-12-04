# OBD-X SQLite entities

```mermaid
erDiagram
  VEHICLE {
    string id PK
    string name
    string powertrain
    datetime created_at
  }
  TELEMETRY {
    integer id PK
    string vehicle_id FK
    string parameter_id
    float value
    string unit
    datetime timestamp
    string powertrain
    string source
    string validity
    float data_quality
    string trip_id
  }
  ALERT {
    integer id PK
    string vehicle_id FK
    string alert_id
    string parameter_id
    datetime timestamp
    string severity
    boolean acknowledged
  }
  TRIP {
    string id PK
    string vehicle_id FK
    string powertrain
    string status
    datetime started_at
    datetime ended_at
    string source
    json summary
  }
  VEHICLE ||--o{ TELEMETRY : records
  VEHICLE ||--o{ ALERT : raises
  VEHICLE ||--o{ TRIP : drives
```

`TELEMETRY.trip_id` is an optional application-level association and is not
currently declared as a database foreign key. SQLite schema additions for
telemetry and alerts are additive; migrations are not yet versioned.
`diagnostics`, `maintenance`, and charging tables do not exist.

See [database models](../../../src/obd_predictive/core/database.py) and the
[system architecture](OBD_X_ARCHITECTURE.md).
