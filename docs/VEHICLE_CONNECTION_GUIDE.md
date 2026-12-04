# Vehicle Connection Guide

> **Status:** The OBD-II connection path is software-implemented but not physically tested. This guide describes the intended workflow. Actual behaviour with a real vehicle may differ.

---

## Before You Start

**What you need:**
- A vehicle with an OBD-II port (1996+ in the USA, 2001+ in the EU).
- An ELM327-compatible OBD-II adapter (USB or Bluetooth).
- Python `[hardware]` extra installed: `.\.venv\Scripts\python.exe -m pip install -e ".[hardware]"`

**What OBD-X reads:**
- Live engine and sensor data (Mode 01 PID polling).
- Read-only: OBD-X never writes to the ECU and cannot clear fault codes.

**What OBD-X does not read:**
- Stored DTCs (Mode 03). No fault code reading is implemented.
- Freeze-frame data (Mode 02).
- Vehicle info (Mode 09, VIN, calibration IDs).

---

## Connecting the Adapter

### USB adapter

1. Turn the vehicle's ignition to the **ACC** or **ON** position (engine on or off — both work for OBD polling).
2. Plug the ELM327 USB adapter into the OBD-II port.
3. Connect the USB end to the laptop.
4. Windows should enumerate a COM port (e.g., `COM3`). Check Device Manager under "Ports (COM & LPT)".

### Bluetooth adapter

1. Plug the Bluetooth adapter into the OBD-II port.
2. The adapter's LED should indicate it is powered.
3. On Windows, go to **Settings → Bluetooth & devices → Add device** and pair the adapter (PIN is usually `1234` or `0000`).
4. After pairing, Windows creates a virtual COM port. Check Device Manager to find the port number.

---

## Connecting in OBD-X

1. Launch OBD-X (`Run_Dashboard.bat` or `uvicorn` command).
2. Open **Connect** (first item in the sidebar).
3. Find the **OBD-II port** card (or **Network adapter or Raspberry Pi** for a Wi-Fi adapter).
   - If `[hardware]` is not installed, the card shows the install command. Run it and restart the server.
4. Select **Detect automatically** or your COM port (e.g., `COM3`); use **Rescan** after plugging the adapter in.
5. Click **Connect**.

The source indicator in the sidebar should change from `NO SOURCE` to `OBD-II`. If the connection fails, the error at the top of the Connect page describes why.

A failed connection does not stop the simulator. The previous source continues running.

---

## Verifying the Connection

After connecting, go to the **Diagnostics** page. It lists all parameters and their status:

| Status | Meaning |
|---|---|
| `VALID` | ECU is reporting this parameter. |
| `UNSUPPORTED` | ECU does not support this PID. Normal — not every car supports every parameter. |
| `INVALID` | ECU returned an error or out-of-range value. |
| `STALE` | Parameter has not updated recently. |

A healthy connection should show most of the standard ICE parameters as `VALID` within a few seconds of connecting with the engine running.

---

## Expected Signal Availability

Most modern ICE vehicles support these core parameters:

| Parameter | PID | Usually available |
|---|---|---|
| Engine speed (RPM) | 0x0C | Yes |
| Vehicle speed | 0x0D | Yes |
| Engine load | 0x04 | Yes |
| Coolant temperature | 0x05 | Yes |
| Throttle position | 0x11 | Yes |
| Intake air temperature | 0x0F | Usually |
| Intake manifold pressure | 0x0B | On MAP-based engines; not all MAF-only engines |
| MAF air flow | 0x10 | On MAF-equipped engines only |
| Short-term fuel trim | 0x06 | On closed-loop fuel systems |
| Long-term fuel trim | 0x07 | On closed-loop fuel systems |
| Control module voltage | 0x42 | Usually |

Diesel vehicles have different PID support. Fuel trim PIDs are rarely meaningful on diesel ECUs.

---

## Troubleshooting Connection Issues

### "OBD support not installed"

Run:
```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[hardware]"
```
Then restart the FastAPI server.

### "No ports available" / empty port dropdown

- Check Device Manager for COM port enumeration.
- For Bluetooth adapters: verify the device is paired and a COM port was assigned.
- Try unplugging and re-plugging the USB adapter.

### Connection fails with "unable to connect"

- Verify the ignition is on (ACC or ON position).
- Verify the COM port number matches Device Manager.
- Some cheap ELM327 clones require specific baud rates. `python-obd` tries auto-detection; a clone with unusual firmware may not respond.
- Try a different adapter.

### Parameters show STALE after connecting

- The acquisition loop may not have started. Confirm the **Live Cockpit** page shows live values updating.
- The WebSocket connection may have dropped. Refresh the browser page.

### All parameters show UNSUPPORTED

- Some older vehicles need the engine running (not just ignition on) for Mode 01 responses.
- A few vehicles require the adapter to send a wakeup sequence that `python-obd` may not send automatically.

---

## Disconnecting

Open **Connect** and click **Disconnect**. OBD-X returns to having no source. The OBD-II adapter can then be unplugged.

---

## Safety Notes

- OBD-X is **read-only**. It cannot change ECU parameters, clear fault codes, or actuate any vehicle system.
- Plugging or unplugging the OBD-II adapter while the vehicle is running is generally safe, but do it with the vehicle stationary.
- Do not operate the dashboard software while driving. Use a co-driver or review data after the journey.
- Do not use OBD-X output for safety-critical decisions. It is a development and monitoring tool, not a certified diagnostic instrument.
