import type {
  HealthReport,
  Powertrain,
  SafetyAlert,
  SourceRequest,
  SourceState,
  TelemetryRecord,
  TripRecord,
} from '../types'

const API_BASE: string = import.meta.env.VITE_API_BASE_URL
  ?? (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '')

function detailMessage(detail: unknown): string | null {
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    const messages = detail.flatMap((item) => (
      typeof item === 'object' && item !== null && 'msg' in item && typeof item.msg === 'string'
        ? [item.msg]
        : []
    ))
    return messages.length ? messages.join('; ') : null
  }
  return null
}

async function responseError(response: Response): Promise<Error> {
  const body = await response.text()
  if (!body) return new Error(`Request failed (${response.status})`)

  try {
    const parsed: unknown = JSON.parse(body)
    if (typeof parsed === 'object' && parsed !== null && 'detail' in parsed) {
      const message = detailMessage(parsed.detail)
      if (message) return new Error(message)
    }
  } catch (error) {
    if (!(error instanceof SyntaxError)) throw error
  }

  return new Error(body)
}

export async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { signal })
  if (!response.ok) throw await responseError(response)
  return (await response.json()) as T
}

export async function postJson<T>(path: string, body?: unknown): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    method: 'POST',
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) throw await responseError(response)
  return (await response.json()) as T
}

export async function patchJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { method: 'PATCH' })
  if (!response.ok) throw await responseError(response)
  return (await response.json()) as T
}

async function getBlob(path: string): Promise<Blob> {
  const response = await fetch(`${API_BASE}${path}`)
  if (!response.ok) throw await responseError(response)
  return response.blob()
}

async function postFile(path: string, file: File): Promise<Response> {
  const query = new URLSearchParams({ filename: file.name })
  const response = await fetch(`${API_BASE}${path}?${query}`, {
    method: 'POST',
    headers: { 'Content-Type': 'text/csv' },
    body: file,
  })
  if (!response.ok) throw await responseError(response)
  return response
}

export function telemetrySocketUrl(powertrain: Powertrain): string {
  const url = new URL(API_BASE || window.location.origin)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  url.pathname = '/ws/telemetry'
  url.search = new URLSearchParams({ powertrain }).toString()
  return url.toString()
}

export function getTelemetryHistory(includeSimulated: boolean, signal?: AbortSignal): Promise<TelemetryRecord[]> {
  const query = new URLSearchParams({ limit: '1000', include_simulated: String(includeSimulated) })
  return getJson(`/api/v1/telemetry/history?${query}`, signal)
}

export function getAlerts(signal?: AbortSignal): Promise<SafetyAlert[]> {
  return getJson('/api/v1/alerts?include_acknowledged=true&limit=100', signal)
}

export function getTrips(signal?: AbortSignal): Promise<TripRecord[]> {
  return getJson('/api/v1/trips?limit=50', signal)
}

export function getSource(signal?: AbortSignal, rescan = false): Promise<SourceState> {
  return getJson(`/api/v1/source${rescan ? '?rescan=true' : ''}`, signal)
}

export function setSource(request: SourceRequest): Promise<SourceState> {
  return postJson('/api/v1/source', request)
}

export function setFaultMode(mode: string): Promise<unknown> {
  return postJson('/api/v1/simulator/fault', { mode })
}

export function getHealthReport(powertrain: Powertrain, signal?: AbortSignal): Promise<HealthReport> {
  return getJson(`/api/v1/report?${new URLSearchParams({ powertrain })}`, signal)
}

export function getHealthReportPdf(powertrain: Powertrain): Promise<Blob> {
  return getBlob(`/api/v1/report.pdf?${new URLSearchParams({ powertrain })}`)
}

export async function analyzeCsv(file: File): Promise<HealthReport> {
  return (await postFile('/api/v1/analyze/csv', file)).json() as Promise<HealthReport>
}

export async function analyzeCsvPdf(file: File): Promise<Blob> {
  return (await postFile('/api/v1/analyze/csv.pdf', file)).blob()
}
