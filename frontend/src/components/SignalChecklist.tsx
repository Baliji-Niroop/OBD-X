import type { SignalDefinition } from '../data/signals'
import type { TelemetryRecord } from '../types'
import { findTelemetry, formatReading, signalState, type SignalState } from '../utils/telemetry'
import { SignalIcon } from './ui/SignalIcon'
import { StatusBadge, type StatusTone } from './ui/StatusBadge'

const STATE_COPY: Record<SignalState | 'waiting', { label: string; tone: StatusTone }> = {
  live: { label: 'Receiving', tone: 'positive' },
  stale: { label: 'Stale', tone: 'warning' },
  invalid: { label: 'Invalid reading', tone: 'critical' },
  missing: { label: 'Not reported', tone: 'muted' },
  waiting: { label: 'Waiting', tone: 'neutral' },
}

export function SignalChecklist({
  signals,
  telemetry,
}: {
  signals: SignalDefinition[]
  telemetry: TelemetryRecord[]
}) {
  return (
    <ul className="checklist">
      {signals.map((signal) => {
        const record = findTelemetry(telemetry, signal.id)
        const state = telemetry.length === 0 ? 'waiting' : signalState(record)
        const copy = STATE_COPY[state]
        return (
          <li key={signal.id} className="checklist__row">
            <SignalIcon signalId={signal.id} />
            <div className="checklist__text">
              <strong>{signal.label}</strong>
              <span>{signal.hint}</span>
            </div>
            {state === 'live' && record?.value != null && (
              <span className="checklist__value">{formatReading(record.value)}<small>{signal.unit}</small></span>
            )}
            <StatusBadge tone={copy.tone} dot>{copy.label}</StatusBadge>
          </li>
        )
      })}
    </ul>
  )
}
