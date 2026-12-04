# Diagnostic Workflow

This document describes how to use OBD-X for a complete diagnostic session, from connection through interpretation to report export.

---

## Workflow Overview

```
1. Launch application
      │
      ▼
2. Select data source
   (Simulator or OBD-II adapter)
      │
      ▼
3. Select powertrain profile (ICE / EV)
      │
      ▼
4. Monitor live telemetry
   ├── Live Cockpit  — real-time signal values
   ├── Overview      — condition snapshot + trends
   └── Diagnostics   — all measured parameters
      │
      ▼
5. Record a trip (optional)
      │
      ▼
6. Review alerts
   └── Safety Centre
      │
      ▼
7. Generate and export health report
   └── Reports
```

---

## Step 1: Launch the Application

Double-click `Run_Dashboard.bat` or run it from PowerShell:

```powershell
.\Run_Dashboard.bat
```

The launcher builds the React dashboard (if needed) and opens `http://127.0.0.1:8000` in the default browser. The simulator starts automatically.

---

## Step 2: Select a Data Source

Open **Connect** (first item in the sidebar; the status pill in the top bar also opens it). OBD-X starts with no source, so the other live pages show a prompt until you connect one.

### Using the Simulator

Choose **Built-in simulator** and a scenario on **Connect**. It requires no hardware. You can change the scenario at any time from the same page:

| Fault mode | What it simulates |
|---|---|
| `normal` | Healthy ICE or EV operation |
| `overheat` | Coolant temperature rising above 105 °C |
| `low_voltage` | Control module voltage sitting near 13 V |
| `rough_idle` | Unstable RPM with large fuel-trim swings (ICE) |
| `ev_degradation` | Hotter battery and weaker power response (EV) |

Change the fault mode and watch the **Safety Centre** page generate and clear alerts in real time.

### Using an OBD-II Adapter

> **Hardware note:** No physical adapter has been tested with this codebase. The OBD-II source is functional in software but its behaviour with a real vehicle is unverified.

1. Connect an ELM327-compatible USB or Bluetooth adapter to the vehicle's OBD-II port (located under the dashboard, typically near the steering column).
2. Plug the adapter into your computer (USB) or pair it (Bluetooth → virtual serial port).
3. On **Connect**, open the **OBD-II port** card.
4. Pick **Detect automatically** or a listed serial port (e.g., `COM3` on Windows, `/dev/ttyUSB0` on Linux). Use **Rescan** after plugging the adapter in.
5. Click **Connect**. The source label in the sidebar changes from NO SOURCE to OBD-II, or an error appears at the top of the page.

For a Wi-Fi adapter or a Raspberry Pi that forwards the adapter over TCP (for example with `ser2net`), use the **Network adapter or Raspberry Pi** card and enter its address and port. OBD-X connects to `socket://address:port`.

A failed switch leaves the previous source running (or no source if there was none). The error message is shown at the top of the Connect page.

---

## Step 3: Select Powertrain Profile

Use the **ICE / EV** toggle in the topbar.

- **ICE** shows engine speed, coolant temperature, fuel trim, voltage, and related signals.
- **EV** shows battery state of charge, temperature, and signed power.

The powertrain selection controls which signals appear on the Overview, Live Cockpit, Engine, and Battery pages, and which signals are scored in health reports.

---

## Step 4: Monitor Live Telemetry

### Overview Page

The Overview page provides a snapshot of vehicle condition at a glance:

- **Vehicle condition** — the most recent health score and label (requires at least one report cycle).
- **Source and freshness** — data source and time since last sample.
- **Current measurements** — the top 3–4 priority signals for the selected powertrain.
- **Signal trends** — 4 key signals plotted over the recorded history window.
- **Safety alerts** — count of unacknowledged active alerts.
- **Recent trips** — the last 3 completed trip records.

### Live Cockpit Page

Shows all currently measured signals as large numeric readouts, updated in real time. Each reading shows:
- Current value and unit.
- Validity flag (`VALID`, `INVALID`, `STALE`, `UNSUPPORTED`).
- Data source and age.

### Diagnostics Page

Lists all parameters tracked by the application, distinguishing:
- Parameters currently being received from the active source.
- Parameters not supported by the current source or vehicle.
- Parameters with INVALID or STALE readings.

Use this page to verify what data the OBD-II adapter is successfully retrieving.

---

## Step 5: Record a Trip

Navigate to **Trip Analytics** and click **Start trip**. OBD-X will:

1. Create a trip record in SQLite tagged with the current powertrain.
2. Associate all subsequent telemetry records with that trip.

When the journey ends, click **End trip**. The server computes a summary:

| Metric | Computed from |
|---|---|
| `duration_s` | `ended_at − started_at` |
| `distance_km` | Numerical integration of `speed_kph` over time |
| `average_speed_kph` | `distance_km / duration_h` |
| `fuel_consumed_l` (ICE) | Integration of MAF-derived fuel flow estimate |
| `fuel_economy_km_per_l` (ICE) | `distance_km / fuel_consumed_l` |
| `energy_consumed_kwh` (EV) | Integration of `battery_power_kw` over time |

**Limitations:**
- Fuel consumption is estimated from MAF and an assumed stoichiometric air-fuel ratio. It is not a certified measurement.
- Distance is derived from OBD speed, which may not match GPS distance.
- `data_gaps` counts telemetry windows with missing samples. High gap counts degrade estimate accuracy.

---

## Step 6: Review Alerts

Navigate to **Safety Centre**.

Each alert shows:
- **Parameter and timestamp** of the trigger event.
- **Measured value** at the time the alert fired.
- **Generic threshold** crossed.
- **Evidence** string (e.g., "Measured 107.2 °C; screening threshold 105 °C").
- **Recommended action** — a generic investigation direction.

Click **Acknowledge** to mark an alert as seen. Acknowledged alerts remain in the history.

**Alert engine behaviour:**
- A rule does not fire until the trigger condition has been met for `debounce_samples` consecutive evaluations.
- After firing, the alert will not repeat for 60 seconds (cooldown).
- The trigger condition must drop below `threshold − hysteresis` before the rule can re-arm.

---

## Step 7: Generate and Export a Health Report

Navigate to **Reports**.

### Live Report

The live report analyzes the last 10 minutes (configurable via API) of stored telemetry. It shows:

- **Overall score** (0 – 100) with a label (Good / Fair / Degraded / Poor).
- **System scores** — per-subsystem breakdown.
- **Findings** — specific signal deviations with evidence strings.
- **Anomaly note** — count of Isolation Forest anomaly flags in the window.
- **Report text** — a human-readable summary suitable for a technician.
- **Signal charts** — trend lines for each measured parameter.

### CSV Report

Upload a CSV file exported from an aftermarket OBD logger. The same analysis pipeline runs on the uploaded data. This is useful for:
- Analyzing historical logs.
- Comparing sessions from different dates.
- Testing the analysis pipeline with known fault data.

### Export

Click **Download PDF** to export the report. The PDF is generated entirely on the local machine (no cloud service).

Click **Download text** to export the plain-text version of the report.

---

## Role-Based Access

Different user roles see different pages:

| Role | Available pages |
|---|---|
| **Car owner** | Connect, Overview, Live Cockpit, Safety Centre, Trip Analytics, Maintenance, Reports, Settings |
| **Mechanic** | Connect, Overview, Live Cockpit, Diagnostics, Safety Centre, Fuel & Engine, Battery & Energy, Vehicle History, Settings |
| **Fleet operator** | Connect, Overview, Trip Analytics, Safety Centre, Vehicle History, Reports, Maintenance, Settings |

Switch role in **Settings**. The role selection persists in `localStorage`.

---

## Interpreting the Results

### What the report can tell you

- Signal values were within or outside generic screening thresholds during the analysis window.
- Specific signals showed statistically unusual patterns compared to the rest of the window.
- The fuel system was running lean or rich relative to typical operating ranges.

### What the report cannot tell you

- Whether any specific vehicle component is failing.
- Whether a threshold crossing will cause damage.
- Remaining useful life of any component.
- Whether the signals are correct for your specific vehicle model.

Always combine report findings with physical inspection, vehicle-specific documentation, and professional diagnosis before acting on any finding.
