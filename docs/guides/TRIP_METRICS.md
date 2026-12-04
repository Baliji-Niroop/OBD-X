# Trip recording and metrics

Trip records are stored in the local SQLite database. The API supports starting a trip, ending a trip, and listing saved trips:

- `POST /api/v1/trips` with `vehicle_id` (default `demo-vehicle`) and `powertrain`
- `POST /api/v1/trips/{trip_id}/end`
- `GET /api/v1/trips` and `GET /api/v1/trips/{trip_id}`

A second start for the same vehicle returns 409 while a trip is active; the
database allows one active trip per vehicle. Clients do not post telemetry.
The acquisition loop behind `/ws/telemetry` stores each batch of samples once.
Samples received while a trip is active for their powertrain are attached to
that trip; other samples are stored without a trip. The active source is the
built-in simulator or an OBD-II adapter. The simulator is not evidence of
physical vehicle connectivity, and the OBD-II source has not been tested on
hardware.

## Calculation rules

- Distance uses trapezoidal integration of valid `speed_kph` values in `km/h`.
- Fuel consumption requires valid `fuel_rate_lph` values in `L/h`; fuel economy
  also requires a positive measured distance and fuel quantity.
- EV energy uses `battery_power_kw` in `kW`, normalized so positive means
  battery discharge and negative means regenerative charging. Energy per
  distance requires a positive measured distance. Signed power is integrated
  as a piecewise-linear signal; intervals that cross zero are split at the
  interpolated zero crossing before discharge and regeneration are accumulated.
- Integrations use adjacent samples no more than 10 seconds apart. Larger gaps
  are skipped and counted; no interpolation is performed across them.
- Invalid, missing, unsupported, or unit-mismatched values are excluded.
- Metrics that lack their required signals remain `null` and include a
  limitation message. No fuel or energy values are inferred from unrelated
  signals.
- Average speed is computed over valid speed intervals, not across unobserved
  gaps. Duration spans the first to last valid telemetry timestamp.

The source adapter is responsible for normalizing units and the battery-power
sign convention before its samples are stored. These metrics are estimates from
the recorded sample stream, not certified odometer or OEM energy readings.
