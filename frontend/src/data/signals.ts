import type { Powertrain } from '../types'

export type SignalDefinition = {
  id: string
  label: string
  unit: string
  hint: string
}

const signalLabels: Record<string, string> = {
  speed_kph: 'Vehicle speed',
  rpm: 'Engine speed',
  coolant_c: 'Coolant temperature',
  voltage_v: 'Control module voltage',
  stft_pct: 'Short-term fuel trim',
  ltft_pct: 'Long-term fuel trim',
  load_pct: 'Engine load',
  throttle_pct: 'Throttle position',
  intake_air_temp_c: 'Intake air temperature',
  intake_pressure_kpa: 'Intake pressure',
  maf_gps: 'Mass air flow',
  battery_soc_pct: 'Battery state of charge',
  battery_temp_c: 'Battery temperature',
  battery_power_kw: 'Signed battery power',
}

export function signalLabel(parameterId: string): string {
  return signalLabels[parameterId] ?? parameterId
}

function define(id: string, unit: string, hint: string): SignalDefinition {
  return { id, label: signalLabel(id), unit, hint }
}

const engineSignals: SignalDefinition[] = [
  define('speed_kph', 'km/h', 'Trip distance and driving context'),
  define('rpm', 'rpm', 'Idle stability and over-revving'),
  define('coolant_c', '°C', 'Cooling system health'),
  define('voltage_v', 'V', 'Charging system health'),
  define('stft_pct', '%', 'Fuel mixture, short term'),
  define('ltft_pct', '%', 'Fuel mixture, long term'),
  define('load_pct', '%', 'How hard the engine is working'),
  define('throttle_pct', '%', 'Driver demand'),
  define('intake_air_temp_c', '°C', 'Intake conditions'),
  define('intake_pressure_kpa', 'kPa', 'Intake manifold pressure'),
  define('maf_gps', 'g/s', 'Air flow into the engine'),
]

const batterySignals: SignalDefinition[] = [
  define('speed_kph', 'km/h', 'Trip distance and driving context'),
  define('battery_soc_pct', '%', 'Charge level'),
  define('battery_temp_c', '°C', 'Battery thermal state'),
  define('battery_power_kw', 'kW', 'Energy use and regeneration'),
]

export function signalsFor(powertrain: Powertrain): SignalDefinition[] {
  return powertrain === 'ICE' ? engineSignals : batterySignals
}
