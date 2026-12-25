# API Documentation

**Base URL:** `http://127.0.0.1:8000`  
**WebSocket URL:** `ws://127.0.0.1:8000`

The FastAPI server exposes a JSON REST API and one WebSocket endpoint. All endpoints are local-only (`127.0.0.1`). OpenAPI documentation is auto-generated at `/docs` (Swagger UI) and `/redoc` while the server is running.

---

## Health

### `GET /api/health`

Returns service liveness.

**Response `200`**
```json
{ "status": "ok", "product": "OBD-X" }
```

---

## Telemetry

### `GET /api/v1/telemetry/history`

Returns the most recent stored telemetry records for the demo vehicle, oldest-first.

**Query parameters**

| Parameter | Type | Default | Range | Description |
|---|---|---|---|---|
| `limit` | integer | 100 | 1 – 1000 | Maximum records to return |
| `include_simulated` | boolean | `true` | — | Set `false` to leave out rows whose `source` is `SIMULATED` |

**Response `200`** — array of telemetry record objects

```json
[
  {
    "vehicle_id": "demo-vehicle",
    "parameter_id": "coolant_c",
    "parameter_name": "Coolant Temperature",
    "value": 88.4,
    "unit": "°C",
    "timestamp": "2025-01-15T10:23:45.123456+00:00",
    "powertrain": "ICE",
    "source": "SIMULATED",
    "validity": "VALID",
    "data_quality": 1.0
  }
]
```

**`validity` values:** `VALID` | `INVALID` | `STALE` | `UNSUPPORTED` | `ESTIMATED`  
**`source` values:** `SIMULATED` | `OBD` | `CSV` | `REPLAY` | `CAN` | `UNSUPPORTED`

### `WebSocket /ws/telemetry`

Streams live telemetry batches as JSON arrays. The server pushes a new batch on every acquisition cycle (approximately 1 Hz from the simulator).

**Query parameters**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `powertrain` | string | `ICE` | `ICE` or `EV` |

**Message format** — same schema as `GET /api/v1/telemetry/history` records.

The connection closes with code `1008` if the `Origin` header is not in the CORS allow-list, or if the `powertrain` parameter is invalid.

---

## Reports

### `GET /api/v1/report`

Generates a health report from the last N minutes of stored telemetry.

**Query parameters**

| Parameter | Type | Default | Range | Description |
|---|---|---|---|---|
| `powertrain` | string | `ICE` | `ICE` \| `EV` | Powertrain profile to screen |
| `window_minutes` | integer | 10 | 1 – 240 | Telemetry window to analyze |

**Response `200`** — report object

```json
{
  "available": true,
  "generated_at": "2025-01-15T10:30:00+00:00",
  "window": { "start": "...", "end": "...", "samples": 42 },
  "sources": ["SIMULATED"],
  "synthetic": true,
  "overall": { "score": 87, "label": "Good" },
  "scores": { "Engine": 90, "Fuel System": 82, "Electrical": 95 },
  "findings": [
    {
      "system": "Fuel System",
      "severity": "INFO",
      "title": "Long-term fuel trim elevated",
      "evidence": "LTFT measured at +12.3 %",
      "explanation": "..."
    }
  ],
  "anomaly_note": "Isolation Forest detected 2 anomalous samples in the analysis window.",
  "warnings": [],
  "report_text": "...",
  "series": {
    "coolant_c": { "unit": "°C", "points": [[1705312425.0, 88.4]] }
  }
}
```

When insufficient data is available:

```json
{
  "available": false,
  "reason": "Fewer than 10 samples recorded in the last 10 minutes.",
  "generated_at": "2025-01-15T10:30:00+00:00"
}
```

### `GET /api/v1/report.pdf`

Same as `GET /api/v1/report` but returns a PDF binary.

**Response `200`** — `application/pdf` with `Content-Disposition: attachment`  
**Response `409`** — report not available (insufficient data)

### `POST /api/v1/analyze/csv`

Analyzes an uploaded CSV file using the same scoring logic as the live report.

**Request:** raw CSV bytes in the request body. Use `Content-Type: text/csv` or `application/octet-stream`.  
**Query parameter:** `filename` (string, default `"upload.csv"`) — used to name the PDF.  
**Max body size:** 10 MB.

**Response `200`** — same schema as `GET /api/v1/report`  
**Response `413`** — CSV exceeds 10 MB  
**Response `422`** — empty body or unrecognized format

### `POST /api/v1/analyze/csv.pdf`

Same as `POST /api/v1/analyze/csv` but returns a PDF.

---

## Alerts

### `GET /api/v1/alerts`

Returns stored alerts for the demo vehicle, most recent first.

**Query parameters**

| Parameter | Type | Default | Description |
|---|---|---|---|
| `include_acknowledged` | boolean | `true` | Include acknowledged alerts |
| `limit` | integer | 100 | Maximum alerts to return (1 – 500) |

**Response `200`** — array of alert objects

```json
[
  {
    "id": 1,
    "alert_id": "coolant_c:WARNING",
    "parameter_id": "coolant_c",
    "timestamp": "2025-01-15T10:23:45+00:00",
    "severity": "WARNING",
    "measured_value": 107.2,
    "unit": "°C",
    "threshold": 105.0,
    "explanation": "Coolant temperature has exceeded 105 °C...",
    "evidence": "Measured 107.2 °C; screening threshold 105 °C.",
    "recommended_action": "Check the vehicle-specific temperature guidance...",
    "data_source": "SIMULATED",
    "confidence": 1.0,
    "acknowledged": false
  }
]
```

**`severity` values:** `INFO` | `WARNING` | `CRITICAL`

### `POST /api/v1/alerts/evaluate`

Evaluates a list of telemetry records against the alert engine rules.  
Used internally by the acquisition pipeline; available externally for testing.

**Request body:** array of telemetry records (same schema as `/api/v1/telemetry/history`)

**Response `200`** — array of generated alerts (may be empty)

### `PATCH /api/v1/alerts/{alert_record_id}/acknowledge`

Marks an alert as acknowledged. The `id` field from `/api/v1/alerts` is the record ID.

**Response `200`**
```json
{ "id": 1, "acknowledged": true }
```
**Response `404`** — alert not found

---

## Vehicles

### `GET /api/v1/vehicles`

Returns the registered vehicles.

**Response `200`**
```json
[
  { "id": "demo-vehicle", "name": "OBD-X EX1", "powertrain": "ICE" }
]
```

---

## Trips

### `POST /api/v1/trips` — `201 Created`

Starts a new trip recording session.

**Request body**
```json
{ "vehicle_id": "demo-vehicle", "powertrain": "ICE" }
```

**Response `201`** — trip object  
**Response `404`** — vehicle not found  
**Response `409`** — vehicle already has an active trip  
**Response `422`** — powertrain is `UNKNOWN`

### `POST /api/v1/trips/{trip_id}/end`

Ends an active trip and computes the summary.

**Response `200`** — trip object with summary  
**Response `404`** — trip not found  
**Response `409`** — trip is already complete

### `GET /api/v1/trips`

Lists trips for the demo vehicle, most recent first.

| Parameter | Type | Default | Range |
|---|---|---|---|
| `limit` | integer | 50 | 1 – 200 |

**Response `200`** — array of trip objects

```json
[
  {
    "id": "uuid-string",
    "vehicle_id": "demo-vehicle",
    "powertrain": "ICE",
    "status": "COMPLETE",
    "started_at": "2025-01-15T09:00:00+00:00",
    "ended_at": "2025-01-15T10:00:00+00:00",
    "source": "SIMULATED",
    "summary": {
      "duration_s": 3600,
      "distance_km": 54.2,
      "average_speed_kph": 54.2,
      "fuel_consumed_l": 3.8,
      "fuel_economy_km_per_l": 14.3,
      "energy_consumed_kwh": null,
      "energy_consumption_wh_per_km": null,
      "regenerative_energy_kwh": null,
      "data_gaps": 0,
      "limitations": []
    }
  }
]
```

### `GET /api/v1/trips/{trip_id}`

Returns a single trip.

**Response `200`** — trip object  
**Response `404`** — trip not found

---

## Data Source and Simulator

### `GET /api/v1/source`

Returns the current acquisition source state. The service starts with `active: "none"` and `state: "idle"`. The serial-port list is cached for 5 seconds; pass `?rescan=true` to force a fresh scan.

**Response `200`**
```json
{
  "active": "simulator",
  "state": "connected",
  "detail": "Simulator running: normal",
  "obd": {
    "available": false,
    "reason": "python-obd is not installed",
    "ports": [],
    "selected_port": null
  },
  "fault_mode": "normal",
  "fault_modes": ["normal", "overheat", "low_voltage", "rough_idle", "ev_degradation"]
}
```

### `POST /api/v1/source`

Switches the active data source.

**Request body**
```json
{ "source": "simulator" }
{ "source": "obd", "port": "COM3" }
{ "source": "obd", "port": "socket://192.168.0.10:35000" }
{ "source": "none" }
```

`port` may be omitted or empty to auto-detect, a serial device (`COM3`, `/dev/ttyUSB0`), or a `socket://host:port` network address. Any other value returns `422`.

**Response `200`** — updated source state  
**Response `409`** — switch failed (the previous source continues)

### `GET /api/v1/simulator/fault`

Returns the current fault mode and available modes.

### `POST /api/v1/simulator/fault`

Sets the fault mode for the built-in simulator.

**Request body**
```json
{ "mode": "overheat" }
```

**Available modes:** `normal` | `overheat` | `low_voltage` | `rough_idle` | `ev_degradation`

---

## Error Responses

All error responses follow FastAPI's standard format:

```json
{ "detail": "Human-readable error message" }
```

| Status | Meaning |
|---|---|
| `404` | Resource not found |
| `409` | Conflict (duplicate active trip, switch failed) |
| `413` | Request body too large (CSV upload) |
| `422` | Validation error or unprocessable input |
