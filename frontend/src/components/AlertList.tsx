import { Check, ShieldAlert } from 'lucide-react'
import { signalLabel } from '../data/signals'
import type { SafetyAlert } from '../types'
import { formatReading, formatTimestamp } from '../utils/telemetry'
import { EmptyState } from './ui/EmptyState'
import { StatusBadge, type StatusTone } from './ui/StatusBadge'

const severityTone: Record<SafetyAlert['severity'], StatusTone> = {
  INFO: 'info',
  WARNING: 'warning',
  CRITICAL: 'critical',
}

export function AlertList({
  alerts,
  onAcknowledge,
  busyAlertId,
  history = false,
}: {
  alerts: SafetyAlert[]
  onAcknowledge: (alertId: number) => void
  busyAlertId: number | null
  history?: boolean
}) {
  if (alerts.length === 0) {
    return (
      <EmptyState
        icon={<ShieldAlert size={20} />}
        title={history ? 'No alert history' : 'No active alerts'}
        description={history
          ? 'Acknowledged or resolved alerts will appear here when available.'
          : 'No unacknowledged API alerts were returned for this vehicle.'}
      />
    )
  }

  return (
    <div className="alert-list">
      {alerts.map((alert) => (
        <article className={`alert-row alert-row--${alert.severity.toLowerCase()}`} key={alert.id}>
          <div className="alert-row__icon" aria-hidden="true">
            <ShieldAlert size={18} />
          </div>
          <div className="alert-row__main">
            <div className="alert-row__heading">
              <div>
                <StatusBadge tone={severityTone[alert.severity]}>{alert.severity}</StatusBadge>
                <strong>{signalLabel(alert.parameter_id)}</strong>
              </div>
              {alert.acknowledged && <StatusBadge tone="muted">Acknowledged</StatusBadge>}
            </div>
            <p>{alert.explanation}</p>
            <p className="alert-row__evidence">{alert.evidence}</p>
            <p className="alert-row__action">{alert.recommended_action}</p>
            <div className="alert-row__meta">
              <span>{formatTimestamp(alert.timestamp)}</span>
              <span>{alert.data_source}</span>
              <span>Measured {formatReading(alert.measured_value)}{alert.unit ? ` ${alert.unit}` : ''}</span>
              <span>Threshold {formatReading(alert.threshold)}{alert.unit ? ` ${alert.unit}` : ''}</span>
              <span>Confidence {Math.round(alert.confidence * 100)}%</span>
            </div>
          </div>
          {!history && !alert.acknowledged && (
            <button
              className="button button--secondary alert-row__ack"
              disabled={busyAlertId === alert.id}
              onClick={() => onAcknowledge(alert.id)}
            >
              <Check size={15} aria-hidden="true" />
              {busyAlertId === alert.id ? 'Saving…' : 'Acknowledge'}
            </button>
          )}
        </article>
      ))}
    </div>
  )
}
