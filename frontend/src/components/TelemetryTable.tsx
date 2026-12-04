import { EmptyState } from './ui/EmptyState'
import { StatusBadge, type StatusTone } from './ui/StatusBadge'
import type { TelemetryRecord } from '../types'
import { signalLabel } from '../data/signals'
import { formatTimestamp, sourceText } from '../utils/telemetry'

const qualityTone: Record<TelemetryRecord['validity'], StatusTone> = {
  VALID: 'positive',
  ESTIMATED: 'info',
  STALE: 'warning',
  INVALID: 'critical',
  UNSUPPORTED: 'muted',
}

function displaySignal(record: TelemetryRecord): string {
  return record.parameter_name ?? signalLabel(record.parameter_id)
}

export function TelemetryTable({
  records,
  emptyTitle = 'No telemetry records',
  emptyDescription = 'No measurements are available from the selected source.',
}: {
  records: TelemetryRecord[]
  emptyTitle?: string
  emptyDescription?: string
}) {
  if (records.length === 0) {
    return <EmptyState title={emptyTitle} description={emptyDescription} />
  }

  return (
    <div className="table-scroll" role="region" aria-label="Telemetry records" tabIndex={0}>
      <table className="data-table">
        <thead>
          <tr>
            <th scope="col">Signal</th>
            <th scope="col">Reading</th>
            <th scope="col">Quality</th>
            <th scope="col">Source</th>
            <th scope="col">Recorded</th>
          </tr>
        </thead>
        <tbody>
          {records.map((record) => (
            <tr key={`${record.parameter_id}-${record.timestamp}-${record.source}`}>
              <th scope="row">{displaySignal(record)}</th>
              <td className="data-table__value">
                {record.value === null
                  ? '—'
                  : new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 }).format(record.value)}
                {record.unit && <span className="data-table__unit">{record.unit}</span>}
              </td>
              <td><StatusBadge tone={qualityTone[record.validity]}>{record.validity.toLowerCase()}</StatusBadge></td>
              <td>{sourceText(record.source)}</td>
              <td>{formatTimestamp(record.timestamp)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
