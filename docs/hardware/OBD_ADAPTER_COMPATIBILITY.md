# OBD Adapter Compatibility

The read-only polling adapter uses optional python-OBD and pyserial support.
No specific adapter or vehicle is physically verified.

## Driver details

- python-OBD for ELM327-compatible devices where supported
- pyserial for serial port discovery
- Bluetooth and Wi-Fi devices only through tested OS/network drivers
- Professional interfaces through separate read-only drivers

## How the app uses the adapter

1. **Discover ports.** The Connect page lists serial ports found
   by pyserial and refreshes the list on its own. A listed port is not proof of
   OBD-II compatibility. **Auto-detect** leaves the choice to python-OBD.
2. **Connect.** The server opens the adapter off the event loop with a 5 second
   timeout. If python-OBD reports no vehicle connection, the attempt fails and
   the page shows the reason.
3. **Report adapter information.** On success the page shows the port and the
   protocol name that python-OBD reports.
4. **Discover supported commands.** The adapter keeps only the entries of its
   polling map that the vehicle reports as supported.
5. **Poll.** Once per second it queries each supported entry in a worker
   thread. The map covers engine speed, vehicle speed, coolant temperature,
   intake air temperature, engine load, throttle position, short- and
   long-term fuel trim, intake pressure, mass air flow and control module
   voltage.
6. **Validate.** A null or non-numeric response becomes a record with no value
   and quality `INVALID`; it is not replaced with a default.
7. **Recover.** If polling fails, the adapter closes its connection and the
   source status becomes `error`. The acquisition loop retries the connection
   with a delay that grows to 10 seconds.

The adapter only reads. It exposes no way to send arbitrary commands. Adapter
discovery by serial port does not prove OBD compatibility.

The port list shows serial devices only. A Bluetooth ELM327 appears in it when
the operating system creates a serial (COM) port for it. A WiFi ELM327 is not
listed, and the page has no field for a network address, so WiFi adapters
cannot be selected in the current interface. Neither case has been tested.

## Verification status

The behavior above is covered by tests with fake drivers and a fake adapter.
**No physical adapter has been tested on this project.** The development
machine has no serial ports. The checklist below is open.

## Hardware validation checklist

- Adapter identification
- Protocol identification
- Supported-PID discovery
- Data reception
- Poll latency
- Invalid response handling
- Disconnect/reconnect
- DTC response where supported

Mark a result “physically verified” only after testing the exact adapter,
vehicle, and operating conditions.
