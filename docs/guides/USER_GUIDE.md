# OBD-X user guide

OBD-X is a local, offline application. One server shows a dashboard of live
readings from a built-in simulator or an OBD-II adapter, scores recent
telemetry or an uploaded CSV in a report, and can export that report as a PDF.
A separate Streamlit analyzer and a command-line tool screen CSV logs. None of
these is a certified vehicle diagnostic system.

## Start the app

Double-click `Run_Dashboard.bat` in the project root. It builds the dashboard,
starts one server window and opens `http://127.0.0.1:8000`. The page works
without an internet connection. Close the server window to stop the app. If the
launcher reports that port 8000 is in use, close the other OBD-X window first.

The app starts with no data source. Open **Connect**, find **Built-in simulator**
and start it. Graphs fill in within a few seconds.

## CSV screening in Streamlit

From the project root:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Select **Bundled synthetic demo** or upload CSV files in oldest-first order.
The uploader accepts CSV files and analyzes their contents from a temporary
directory. Choose a sensor to inspect supported data, review warnings and input
coverage, and download the plain-text report or static dashboard. The CLI and
dashboard write report/image outputs under `output/` by default.

See [supported headers and screening thresholds](HOW_IT_WORKS.md). Thresholds
are generic screens, not vehicle-specific service limits.

## CLI

After installing the package:

```powershell
obd-make-samples
obd-diagnosis data/sample/session_1.csv data/sample/session_2.csv --interval-days 30
```

Use `--output-dir` to choose another output directory. Supply log paths
oldest-first. Trend calculations need at least three logs and dates or an
explicit positive `--interval-days`.

## Roles and pages

Settings has a **Workspace role** control. The role only changes which pages
appear in the sidebar; it does not change any data. The choice is remembered in
the browser.

| Role | Pages |
|---|---|
| Car owner | Connect, Overview, Live Cockpit, Safety Centre, Trip Analytics, Maintenance, Reports, Settings |
| Mechanic | Connect, Overview, Live Cockpit, Diagnostics, Safety Centre, Fuel & Engine, Battery & Energy, Vehicle History, Settings |
| Fleet operator | Connect, Overview, Trip Analytics, Safety Centre, Vehicle History, Reports, Maintenance, Settings |

The **ICE / EV** switch in the top bar chooses which signal set the pages show.
Maintenance is an informational page; it holds no maintenance records.

## Choose a data source

Open **Connect** (every role; it is the first item in the sidebar, and the app opens on it until a source is connected).

- **Built-in simulator.** Generated engine and battery signals. It is the
  quickest way to try the app and needs no hardware. While it is active you can pick a fault
  scenario: normal operation, overheating, low voltage, rough idle, or battery
  degradation. A scenario takes effect on the next sample. Overheating ramps
  coolant up over time from the moment you select it.
- **OBD-II adapter.** An ELM327 adapter on a serial port (USB, or Bluetooth when
  the operating system creates a COM port for it). For a Wi-Fi
  adapter, use the **Network adapter** card and enter its address instead. Install the
  support once with `.\.venv\Scripts\python.exe -m pip install -e ".[hardware]"`,
  plug in the adapter, choose its port (or **Auto-detect**) and press
  **Connect**. The page shows the port list and updates it on its own. If the
  support is not installed, the card says so and shows the install command.

If a connection attempt fails, the page shows the reason and the source that was
running before keeps running. **Disconnect** stops the source; the app then waits for you to choose another. If
an adapter stops answering while it is the active source, the app retries with
a growing delay (up to 10 seconds) and shows the status **ERROR** or
**CONNECTING** until it recovers.

The OBD-II source reports combustion-engine signals only. With the EV view
selected, the page explains that no data arrives. No physical adapter has been
tested with this project; see [hardware integration](../hardware/HARDWARE_INTEGRATION.md).

The source label in the top bar reads **SIMULATOR**, **OBD-II · port**,
**CONNECTING**, **DISCONNECTED** or **ERROR**. It shows **DISCONNECTED** while
the page cannot reach the local server, and the page reconnects on its own.

## Reports

The **Reports** page has two modes. Both show the same report.

- **Live telemetry** scores the last ten minutes recorded from the active
  source and refreshes every 15 seconds. It needs at least 10 samples, so a
  new session shows a waiting message for the first seconds. The report covers
  combustion-engine signals; for the EV view it explains that scoring is not
  configured.
- **Upload CSV** scores an OBD-II CSV log with the same rules. Drop a `.csv`
  file on the zone or choose one. The limit is 10 MB. The file is analyzed by
  the local server and is not sent anywhere else. A file with no recognized
  sensor columns is rejected with the list of header names that are supported.

Each report shows the overall score and label, a score bar for every scored
system, findings with their evidence and meaning, any data notes, a chart of
every recorded signal, and a note when the data is simulated. **Download text**
saves the plain-text report. **Download PDF** saves a PDF built on this
computer: a summary page with the scores and findings, then the signal charts.

Scores and labels follow the rules in [How it works](HOW_IT_WORKS.md). Thresholds
are generic screens, not vehicle-specific service limits.

## Safety alerts and trips

The Safety Centre lists persisted alerts from the generic coolant rule. A
warning is raised when coolant stays above 105 °C. Acknowledge an alert to move
it out of the active list.

Trip Analytics can start and end a trip. While a trip is active, the server
attaches the samples of its powertrain to it. The simulator provides no
fuel-rate signal, so fuel metrics stay unavailable. The [trip metrics
guide](TRIP_METRICS.md) lists the required normalized values.

Vehicle History lists stored telemetry rows. DTC reading and freeze-frame data
are not available.

## Data states and interpretation

- **VALID:** record passed the current adapter/model checks; this does not
  certify sensor accuracy.
- **INVALID:** a value could not be accepted.
- **STALE:** timestamp is older than the applicable freshness check.
- **UNSUPPORTED:** a source did not provide the parameter.
- **MISSING:** no record/value was received.
- **SIMULATED / REPLAY / OBD / CAN:** source provenance; not an accuracy claim.

A system health score is not a probability of failure. Anomaly markers are
unusual patterns, not fault codes. For limitations and validation status, see
[testing and validation](TESTING_AND_VALIDATION.md) and
[hardware integration](../hardware/HARDWARE_INTEGRATION.md).
