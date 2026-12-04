import type { ReactNode } from 'react'
import type { TelemetryRecord } from '../../types'
import { StatusBadge, type StatusTone } from './StatusBadge'

const validityTone: Record<TelemetryRecord['validity'], StatusTone> = {
  VALID: 'positive',
  ESTIMATED: 'info',
  STALE: 'warning',
  INVALID: 'critical',
  UNSUPPORTED: 'muted',
}

export type MetricState = 'ready' | 'waiting' | 'missing'

export function MetricValue({
  label,
  value,
  unit,
  quality,
  meta,
  icon,
  state = 'ready',
  compact = false,
}: {
  label: string
  value: number | string | null | undefined
  unit?: string | null
  quality?: TelemetryRecord['validity']
  meta?: string
  icon?: ReactNode
  state?: MetricState
  compact?: boolean
}) {
  const empty = value === null || value === undefined
  const formattedValue = typeof value === 'number'
    ? new Intl.NumberFormat(undefined, { maximumFractionDigits: 1 }).format(value)
    : value

  return (
    <div className={`metric-value${compact ? ' metric-value--compact' : ''}`}>
      <div className="metric-value__top">
        {icon}
        <span className="metric-value__label">{label}</span>
        {quality && quality !== 'VALID' && (
          <StatusBadge tone={validityTone[quality]}>{quality.toLowerCase()}</StatusBadge>
        )}
      </div>
      <div className="metric-value__reading">
        {state === 'waiting' && empty ? (
          <span className="skeleton skeleton--number" role="status" aria-label={`${label} is waiting for its first reading`} />
        ) : (
          <>
            <span className={`metric-value__number${empty ? ' metric-value__number--empty' : ''}`}>
              {empty ? '—' : formattedValue}
            </span>
            {unit && !empty && <span className="metric-value__unit">{unit}</span>}
          </>
        )}
      </div>
      {meta && <p className="metric-value__meta">{meta}</p>}
    </div>
  )
}
