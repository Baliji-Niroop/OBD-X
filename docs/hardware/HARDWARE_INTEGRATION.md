# Hardware Integration

OBD-X hardware support is read-only and software interfaces are preferred to
physical assumptions. No ELM327, CAN, or EV/BMS hardware is claimed as
physically validated.

## Supported software modes

| Mode | State |
|---|---|
| Built-in simulator | Implemented, selectable in the app, software-tested |
| OBD-II live | Selectable in the app (Connect). Read-only python-OBD polling of supported standard parameters. Tested with fake drivers only; no physical adapter or vehicle has been tested |
| CSV replay | Python adapter, software-tested. Not selectable in the app; CSV files are scored through the Reports upload instead |
| CAN receive | Read-only python-can receive with explicit DBC mapping implemented as a prototype. Not wired into the app; physical validation pending |
| EV/BMS live | Interface only; OEM/BMS validation pending |

The application activates one source at a time. The simulator is the default.
The OBD-II source is activated from **Connect**: pick a serial
port (or auto-detect) and connect. If the connection fails, the reason is shown
and the previous source keeps running. **Disconnect** returns to the simulator.
The OBD-II source supplies combustion-engine (ICE) readings only.

Install the optional libraries with
`.\.venv\Scripts\python.exe -m pip install -e ".[hardware]"`, which installs
`obd` and `pyserial`. CAN libraries are the separate `can` extra. Without the
hardware extra, the OBD-II card reports that support is not installed and shows
the install command.

## What is verified

- The acquisition service switches between the simulator and a fake OBD-II
  adapter, streams the fake adapter's records through the same persistence,
  alert and WebSocket path, and keeps the simulator running when a connection
  attempt fails (409 with the reason). The EV view reports that an OBD-II source
  provides no data.
- The adapter filters its polling map against the supported commands that the
  driver reports, normalizes units to `°C`, `V` and `%`, marks null responses
  invalid, and closes its connection when polling fails.
- The machine used for development has no serial ports, so the port list,
  adapter identification and protocol detection have not run against a device.

## What is not verified

No ELM327 adapter, USB, Bluetooth or WiFi link, vehicle, protocol, poll rate or
reconnect behavior has been exercised on real hardware. Results from the fake
driver do not predict real adapter timing, supported-PID coverage, or error
behavior. Treat the OBD-II source as ready for physical validation, not as
validated.

## Safe integration rules

- Do not transmit arbitrary OBD or CAN commands.
- Keep the default receive-only.
- Never poll unsupported PIDs continuously.
- Handle timeout, disconnection, invalid response, stale data, and reconnect.
- Identify adapter, protocol, source, and data quality.
- Treat the supported-PID map as a software capability list; actual vehicle and
  adapter responses still require physical validation.
- Poll supported standard PIDs off the async event loop; unsupported PIDs are not polled.
- Decode CAN only from a user-supplied DBC and explicit signal mappings.
- Never fabricate missing or unsupported parameters.
- EV high-voltage probing is outside this software and must not be performed.
