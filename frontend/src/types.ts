export type Powertrain = 'ICE' | 'EV'

export type PageId =
  | 'Connect'
  | 'Overview'
  | 'Live Cockpit'
  | 'Diagnostics'
  | 'Safety Centre'
  | 'Trip Analytics'
  | 'Fuel & Engine'
  | 'Battery & Energy'
  | 'Maintenance'
  | 'Vehicle History'
  | 'Reports'
  | 'Settings'

export type TelemetryRecord = {
  vehicle_id: string
  parameter_id: string
  parameter_name: string | null
  value: number | null
  unit: string | null
  timestamp: string
  powertrain: Powertrain | 'UNKNOWN'
  source: 'SIMULATED' | 'CSV' | 'REPLAY' | 'OBD' | 'CAN' | 'UNSUPPORTED'
  validity: 'VALID' | 'INVALID' | 'STALE' | 'UNSUPPORTED' | 'ESTIMATED'
  data_quality: number
}

export type TelemetrySample = {
  timestamp: string
  values: Record<string, number>
}

export type TelemetryPoint = {
  timestamp: string
  value: number
  label?: string
}

export type SafetyAlert = {
  id: number
  parameter_id: string
  timestamp: string
  severity: 'INFO' | 'WARNING' | 'CRITICAL'
  measured_value: number
  unit: string | null
  threshold: number
  explanation: string
  evidence: string
  recommended_action: string
  data_source: string
  confidence: number
  acknowledged: boolean
}

export type TripSummary = {
  duration_s: number | null
  distance_km: number | null
  average_speed_kph: number | null
  fuel_consumed_l: number | null
  fuel_economy_km_per_l: number | null
  energy_consumed_kwh: number | null
  energy_consumption_wh_per_km: number | null
  regenerative_energy_kwh: number | null
  data_gaps: number
  limitations: string[]
}

export type TripRecord = {
  id: string
  vehicle_id: string
  powertrain: Powertrain
  status: 'ACTIVE' | 'COMPLETE'
  started_at: string
  ended_at: string | null
  source: string | null
  summary: TripSummary | null
}

export type ReportFinding = {
  system: string
  severity: string
  title: string
  evidence: string
  explanation: string
}

export type ReportSeries = Record<string, { unit: string | null; points: [number, number][] }>

export type AvailableReport = {
  available: true
  generated_at: string
  window: { start: string | null; end: string | null; samples: number }
  sources: string[]
  synthetic: boolean
  source_name?: string
  overall: { score: number | null; label: string }
  scores: Record<string, number>
  findings: ReportFinding[]
  anomaly_note: string
  warnings: string[]
  report_text: string
  series: ReportSeries
}

export type HealthReport =
  | { available: false; reason: string; generated_at: string }
  | AvailableReport

export type SourceKind = 'simulator' | 'obd' | 'none'

export type SourceConnectionState = 'connected' | 'connecting' | 'disconnected' | 'error' | 'idle'

export type ObdPort = {
  device: string
  description: string
}

export type SourceState = {
  active: SourceKind
  state: SourceConnectionState
  detail: string
  obd: {
    available: boolean
    reason: string | null
    ports: ObdPort[]
    selected_port: string | null
  }
  fault_mode: string
  fault_modes: string[]
}

export type SourceRequest = { source: 'simulator'; fault_mode?: string } | { source: 'obd'; port: string | null } | { source: 'none' }
