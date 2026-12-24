# Real-vehicle test

No physical adapter or vehicle has been verified yet. This page is the procedure
for the first tests and the place to record their results. Record failures too.

## Safety rules

- Get the owner's permission, or the lab supervisor's in a college workshop.
- Park outdoors or use exhaust extraction. Never run an engine in a closed space.
- Apply the handbrake and select neutral or park. Keep clear of moving parts.
- Never use the laptop while driving.
- Only read data. Do not clear fault codes or send commands with any tool.
- Stop and disconnect if a warning light appears or the car behaves oddly.

## Before the car

1. Install adapter support and restart OBD-X:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -e ".[hardware]"
   ```

2. Pair the adapter if it uses Bluetooth, and note its COM port.
3. Have a second tool ready for comparison: a scan tool or another OBD app. Most
   adapters serve one app at a time, so take the readings one after the other.

## Test

| Step | Do this | Record |
|---|---|---|
| 1 | Ignition on, engine off. Connect from the **Connect** page. | Connected or not, protocol, any error text |
| 2 | Open **Diagnostics** (choose the Mechanic role in Settings). | Which signals are VALID, UNSUPPORTED or INVALID |
| 3 | Start the engine and idle for 10 minutes. | Whether readings keep arriving |
| 4 | Compare RPM, coolant temperature and module voltage with the second tool. | Both values and the time |
| 5 | Unplug the adapter for 10 seconds and plug it back in. | Whether OBD-X recovers |
| 6 | Download the report as a PDF. | Whether the findings make sense |

Compare steady readings. RPM changes from second to second, so a small
difference between two tools is normal.

## Before sharing results

Remove the VIN, number plate, owner's name and location from every file, photo
and screenshot. Do not commit the database in `data/`.

## Results

| Date | Vehicle (make, model, year, fuel) | Adapter | Protocol | Connected? | RPM (OBD-X / other) | Coolant °C (OBD-X / other) | Notes |
|---|---|---|---|---|---|---|---|
| None yet | | | | | | | |
