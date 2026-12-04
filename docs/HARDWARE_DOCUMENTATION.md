# Hardware Documentation

> **Validation status:** No physical hardware has been tested with this codebase. All hardware-related statements describe the software interface and its design intent. Behaviour with a real vehicle or adapter is unverified.

---

## Supported Hardware Modes

| Mode | Software state | Physical test |
|---|---|---|
| Built-in simulator | Implemented and selectable | N/A (no hardware) |
| ELM327 OBD-II adapter (USB or Bluetooth) | Implemented and selectable via Connect page | Not tested |
| CSV log replay | Python adapter implemented | Not tested with real logger output |
| CAN bus (python-can) | Prototype receive loop, not wired into app | Not tested |
| EV / BMS live | Interface stub only | Not implemented |

---

## OBD-II Standard (SAE J1979 / ISO 15031)

OBD-II is a mandatory diagnostic interface for all passenger vehicles sold in the USA since 1996 and in the EU since 2001.

### Physical connector

- 16-pin DLC (Data Link Connector), trapezoid shape.
- Located in the driver's footwell, within 61 cm of the steering column (US regulation).
- Always unswitched 12 V power on pin 16, chassis ground on pin 4/5.

### Protocol stack

```
Application layer: SAE J1979 OBD-II service modes (Mode 01–09)
  │
Transport layer: depends on vehicle year and market:
  ├── ISO 15765-4 CAN (mandatory 2008+ US, common from ~2003)
  ├── ISO 14230-4 KWP2000 (older vehicles)
  ├── ISO 9141-2 (European and Asian vehicles, 1996–2004)
  └── SAE J1850 PWM/VPW (older Ford / GM)
  │
Physical layer: CAN bus (500 kbps or 250 kbps) or K-line
```

ELM327-compatible adapters handle protocol auto-detection, exposing a simple ASCII serial interface over USB or Bluetooth serial.

### Mode 01 PIDs used by OBD-X

| PID (hex) | Parameter | Unit | Parameter ID in OBD-X |
|---|---|---|---|
| 0x04 | Engine load | % | `load_pct` |
| 0x05 | Coolant temperature | °C | `coolant_c` |
| 0x06 | STFT bank 1 | % | `stft_pct` |
| 0x07 | LTFT bank 1 | % | `ltft_pct` |
| 0x0B | Intake manifold pressure | kPa | `intake_pressure_kpa` |
| 0x0C | Engine speed | rpm | `rpm` |
| 0x0D | Vehicle speed | km/h | `speed_kph` |
| 0x0F | Intake air temperature | °C | `intake_air_temp_c` |
| 0x10 | MAF air flow rate | g/s | `maf_gps` |
| 0x11 | Throttle position | % | `throttle_pct` |
| 0x42 | Control module voltage | V | `voltage_v` |

The OBD-II adapter queries `supported_commands` before polling; parameters not supported by the ECU are recorded with `validity = UNSUPPORTED` and `value = None`.

---

## ELM327 Adapter

### Interface summary

The ELM327 is an integrated circuit (and clones thereof) that translates between the OBD-II vehicle bus and a simple ASCII serial command set. The `python-obd` library wraps this command set.

```
PC/laptop ─── USB or Bluetooth serial ─── ELM327 ─── OBD-II DLC ─── Vehicle ECU(s)
```

### Connection sequence (software)

```
python-obd OBD() constructor
  │
  ├── Open serial port at configured baud rate
  ├── Send ATZ (reset ELM327)
  ├── Send ATI (read ELM327 firmware version)
  ├── Send 0100 (query supported PIDs 01–20)
  ├── Send 0120, 0140, 0160 (query further PID ranges)
  └── Build supported_commands set
        │
        ▼
  Polling loop:
    For each supported PID:
      Send mode+PID command → parse response → TelemetryRecord
```

### Known adapter compatibility considerations

- Cheap ELM327 clones may implement only a subset of the AT command set.
- Some clones have firmware bugs with multi-frame CAN responses.
- Bluetooth adapters expose as a virtual serial port (Windows: `COMx`, Linux: `/dev/rfcomm0`).
- Baud rate auto-detection works on most ELM327 versions.
- **None of the above has been verified with this codebase.**

---

## EV / BMS Interface (Stub)

Electric vehicle battery data is not available on standard OBD-II PIDs in most vehicles. Access requires:

1. **Manufacturer-specific PIDs** — requires reverse-engineering or service documentation.
2. **CAN bus DBC decoding** — requires a vehicle-specific DBC file.
3. **Third-party apps** — some EVs expose BMS data via apps (e.g., Leaf Spy for Nissan Leaf).

The `EV` powertrain mode in OBD-X uses the **simulator** only. The EV adapter stub (`acquisition/ev_adapter.py`) defines the interface but contains no acquisition logic.

---

## CAN Bus Integration (Prototype)

`acquisition/can_adapter.py` implements a read-only python-can receive loop with explicit DBC message mapping. It is not wired into the application's source-switching logic and has not been physically tested.

**Required hardware:**
- USB CAN interface (e.g., PCAN-USB, Kvaser Leaf, CANable)
- Vehicle-specific DBC file

**Current state:** Interface prototype. No production path.

---

## Hardware Installation (Optional)

Install hardware support libraries:

```powershell
# ELM327 OBD-II support
.\.venv\Scripts\python.exe -m pip install -e ".[hardware]"

# CAN bus support
.\.venv\Scripts\python.exe -m pip install -e ".[can]"
```

Without the `[hardware]` extra, the OBD-II source card reports that support is not installed and displays the install command.

---

## What Is and Is Not Verified

### Verified (software-only)

- Simulator produces telemetry matching the ICE and EV signal profiles.
- Alert engine evaluates simulated data and fires/clears correctly.
- OBD-II adapter code compiles and unit tests pass using injected fake python-obd drivers.
- CSV adapter reads known-format log files in tests.
- WebSocket stream delivers data to the React dashboard in browser.
- PDF and text reports generate from simulated data.

### Not verified

- ELM327 connection to any real vehicle.
- PID support detection on a real ECU.
- CAN frame decoding with any real DBC file.
- EV/BMS data retrieval from any vehicle.
- Bluetooth serial port behaviour on Windows.
- Adapter behaviour when the vehicle turns off mid-session.
