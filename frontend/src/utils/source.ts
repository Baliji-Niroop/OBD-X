import type { SourceRequest, SourceState } from '../types'

export type SocketStatus = 'connected' | 'connecting' | 'disconnected'

export function sourceLabel(
  source: SourceState | null,
  unreachable: boolean,
  socket: SocketStatus,
): string {
  if (unreachable) return 'SERVICE OFFLINE'
  if (!source) return 'STARTING'
  if (source.active === 'none' || source.state === 'idle') return 'NO SOURCE'
  if (source.state === 'error') return 'ERROR'
  if (source.state === 'connecting') return 'CONNECTING'
  if (source.state === 'disconnected') return 'DISCONNECTED'
  if (socket === 'disconnected') return 'DISCONNECTED'
  if (socket === 'connecting') return 'CONNECTING'
  if (source.active === 'simulator') return 'SIMULATOR'
  return `OBD-II · ${source.obd.selected_port ?? 'auto'}`
}

export function hasSource(source: SourceState | null): boolean {
  return source !== null && source.active !== 'none'
}

export function isSimulated(source: SourceState | null): boolean {
  return source?.active === 'simulator'
}

export type LastSource = { request: Exclude<SourceRequest, { source: 'none' }>; label: string }

const LAST_SOURCE_KEY = 'obdx.lastSource'

export function readLastSource(): LastSource | null {
  try {
    const raw = window.localStorage.getItem(LAST_SOURCE_KEY)
    if (!raw) return null
    const parsed = JSON.parse(raw) as LastSource
    if (parsed?.request?.source === 'simulator' || parsed?.request?.source === 'obd') return parsed
  } catch {
    window.localStorage.removeItem(LAST_SOURCE_KEY)
  }
  return null
}

export function saveLastSource(value: LastSource): void {
  window.localStorage.setItem(LAST_SOURCE_KEY, JSON.stringify(value))
}
