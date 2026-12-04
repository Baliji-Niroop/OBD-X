import type { Powertrain, TelemetryPoint, TelemetryRecord, TelemetrySample } from '../types'

const HISTORY_LIMIT = 180

export function recordsToSamples(records: TelemetryRecord[], powertrain?: Powertrain): TelemetrySample[] {
  const grouped = new Map<string, Record<string, number>>()

  for (const record of records) {
    if (
      record.validity !== 'VALID'
      || record.value === null
      || !Number.isFinite(record.value)
      || !Number.isFinite(Date.parse(record.timestamp))
      || (powertrain !== undefined && record.powertrain !== powertrain)
    ) continue

    const values = grouped.get(record.timestamp) ?? {}
    values[record.parameter_id] = record.value
    grouped.set(record.timestamp, values)
  }

  return Array.from(grouped, ([timestamp, values]) => ({ timestamp, values }))
    .sort((left, right) => Date.parse(left.timestamp) - Date.parse(right.timestamp))
}

export function mergeTelemetrySample(
  history: TelemetrySample[],
  records: TelemetryRecord[],
  powertrain: Powertrain,
): TelemetrySample[] {
  const [sample] = recordsToSamples(records, powertrain).slice(-1)
  if (!sample) return history

  const remaining = history.filter((item) => item.timestamp !== sample.timestamp)
  return [...remaining, sample]
    .sort((left, right) => Date.parse(left.timestamp) - Date.parse(right.timestamp))
    .slice(-HISTORY_LIMIT)
}

export function findTelemetry(
  records: TelemetryRecord[],
  parameterId: string,
): TelemetryRecord | undefined {
  return records.find((record) => record.parameter_id === parameterId)
}

export function latestTimestamp(records: TelemetryRecord[]): string | null {
  return records.reduce<string | null>((latest, record) => {
    const timestamp = Date.parse(record.timestamp)
    if (!Number.isFinite(timestamp)) return latest
    if (!latest || timestamp > Date.parse(latest)) return record.timestamp
    return latest
  }, null)
}

export function formatAge(timestamp: string | null): string {
  if (!timestamp) return 'No sample received'
  const ageSeconds = Math.floor((Date.now() - Date.parse(timestamp)) / 1000)
  if (!Number.isFinite(ageSeconds)) return 'Timestamp unavailable'
  if (ageSeconds < -60) return 'Clock is ahead'
  if (ageSeconds < 0) return 'Just received'
  if (ageSeconds < 5) return 'Just received'
  if (ageSeconds < 60) return `${ageSeconds}s ago`
  const ageMinutes = Math.floor(ageSeconds / 60)
  if (ageMinutes < 60) return `${ageMinutes}m ago`
  return `${Math.floor(ageMinutes / 60)}h ago`
}

export function formatReading(value: number): string {
  return new Intl.NumberFormat(undefined, { maximumFractionDigits: 1 }).format(value)
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds == null || !Number.isFinite(seconds)) return 'Not available'
  const total = Math.max(0, Math.round(seconds))
  if (total < 60) return `${total} s`
  const minutes = Math.floor(total / 60)
  if (minutes < 60) {
    const remainderSeconds = total % 60
    return remainderSeconds ? `${minutes} min ${remainderSeconds} s` : `${minutes} min`
  }
  const hours = Math.floor(minutes / 60)
  const remainderMinutes = minutes % 60
  return remainderMinutes ? `${hours} h ${remainderMinutes} min` : `${hours} h`
}

export function formatElapsed(seconds: number): string {
  const total = Math.max(0, Math.round(seconds))
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const rest = String(total % 60).padStart(2, '0')
  return hours ? `${hours}:${String(minutes).padStart(2, '0')}:${rest}` : `${minutes}:${rest}`
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function formatTimestamp(timestamp: string | null): string {
  if (!timestamp) return 'Not recorded'
  const date = new Date(timestamp)
  if (Number.isNaN(date.getTime())) return 'Timestamp unavailable'
  return new Intl.DateTimeFormat(undefined, {
    dateStyle: 'medium',
    timeStyle: 'medium',
  }).format(date)
}

export type SignalState = 'live' | 'stale' | 'invalid' | 'missing'

export function signalState(record: TelemetryRecord | undefined): SignalState {
  if (!record || record.validity === 'UNSUPPORTED') return 'missing'
  if (record.validity === 'INVALID' || record.value === null) return 'invalid'
  if (record.validity === 'STALE') return 'stale'
  return 'live'
}

export function pointsFor(history: TelemetrySample[], signalId: string): TelemetryPoint[] {
  return history.flatMap((sample) => {
    const value = sample.values[signalId]
    return value === undefined ? [] : [{ timestamp: sample.timestamp, value }]
  })
}

const SOURCE_TEXT: Record<TelemetryRecord['source'], string> = {
  OBD: 'OBD-II',
  CAN: 'CAN bus',
  SIMULATED: 'Simulated',
  CSV: 'CSV log',
  REPLAY: 'Replay',
  UNSUPPORTED: 'Unsupported',
}

export function sourceText(source: TelemetryRecord['source']): string {
  return SOURCE_TEXT[source] ?? source
}
