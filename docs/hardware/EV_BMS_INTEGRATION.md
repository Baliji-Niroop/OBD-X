# EV/BMS Integration

EV telemetry is not standard across vehicles or standard OBD-II. BMS, OEM
diagnostic, CAN, and proprietary protocol availability varies.

The EV/BMS adapter interface requires:

- Explicit parameter definitions
- Verified source and protocol
- Unit and range validation
- Timestamp and adapter identity
- Stale-data handling
- No cell-level claim without verified measurements
- Read-only operation

SOC, SOH, pack voltage/current, temperatures, cell data, charging, and
regenerative energy remain hardware-dependent and unsupported by default.
