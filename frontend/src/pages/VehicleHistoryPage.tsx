import { useEffect, useState } from 'react'
import { Database, History } from 'lucide-react'
import { getTelemetryHistory } from '../services/api'
import type { Powertrain, TelemetryRecord } from '../types'
import { formatTimestamp } from '../utils/telemetry'
import { EmptyState } from '../components/ui/EmptyState'
import { IconTile } from '../components/ui/IconTile'
import { MetricValue } from '../components/ui/MetricValue'
import { Panel } from '../components/ui/Panel'
import { StatusBadge } from '../components/ui/StatusBadge'
import { TelemetryTable } from '../components/TelemetryTable'

const DISPLAY_LIMIT = 500

export function VehicleHistoryPage({ powertrain }: { powertrain: Powertrain }) {
  const [includeSimulated, setIncludeSimulated] = useState(false)
  const [records, setRecords] = useState<TelemetryRecord[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    setRecords(null)
    setError('')
    getTelemetryHistory(includeSimulated, controller.signal).then((rows) => {
      if (!controller.signal.aborted) setRecords(rows)
    }).catch((failure: unknown) => {
      if (!controller.signal.aborted) setError(failure instanceof Error ? failure.message : 'Could not load the stored history')
    })
    return () => controller.abort()
  }, [includeSimulated])

  const shown = (records ?? []).filter((record) => record.powertrain === powertrain).reverse().slice(0, DISPLAY_LIMIT)
  const signalCount = new Set(shown.map((record) => record.parameter_id)).size
  const newest = shown[0]?.timestamp ?? null
  const oldest = shown[shown.length - 1]?.timestamp ?? null
  const loading = records === null && !error

  return (
    <div className="page-stack">
      <section className="metric-grid metric-grid--3" aria-label="History summary">
        <MetricValue
          icon={<IconTile icon={Database} tone="blue" size="sm" />}
          label="Stored readings"
          value={loading ? null : shown.length}
          state={loading ? 'waiting' : 'ready'}
          meta={shown.length >= DISPLAY_LIMIT ? `Latest ${DISPLAY_LIMIT} shown` : 'On this computer'}
        />
        <MetricValue
          icon={<IconTile icon={History} tone="violet" size="sm" />}
          label="Signals recorded"
          value={loading ? null : signalCount}
          state={loading ? 'waiting' : 'ready'}
          meta={powertrain === 'ICE' ? 'Combustion profile' : 'Electric profile'}
        />
        <MetricValue
          icon={<IconTile icon={History} tone="teal" size="sm" />}
          label="Last recorded"
          value={newest ? formatTimestamp(newest) : null}
          state={loading ? 'waiting' : 'ready'}
          meta={oldest && newest && oldest !== newest ? `Back to ${formatTimestamp(oldest)}` : undefined}
        />
      </section>

      {error && <p className="inline-error" role="alert">{error}</p>}

      <Panel
        title="Recorded readings"
        eyebrow="Stored history"
        description="Readings saved while a source was connected. Simulated readings are hidden unless you include them."
        action={(
          <label className="switch">
            <input
              type="checkbox"
              checked={includeSimulated}
              onChange={(event) => setIncludeSimulated(event.target.checked)}
            />
            <span className="switch__track" aria-hidden="true" />
            <span>Include simulated</span>
          </label>
        )}
      >
        {loading ? (
          <div className="skeleton-list" role="status" aria-label="Loading stored readings">
            <span className="skeleton skeleton--line" />
            <span className="skeleton skeleton--line" />
            <span className="skeleton skeleton--line" />
          </div>
        ) : shown.length === 0 ? (
          <EmptyState
            icon={<History size={20} />}
            title={includeSimulated ? 'Nothing recorded yet' : 'No vehicle readings recorded'}
            description={includeSimulated
              ? 'Connect a source and readings are saved here automatically.'
              : 'Readings from a connected OBD-II adapter are saved here automatically. Simulated data is currently hidden.'}
            action={!includeSimulated ? <button className="button button--secondary" onClick={() => setIncludeSimulated(true)}>Include simulated</button> : undefined}
          />
        ) : (
          <>
            {includeSimulated && <StatusBadge tone="info" dot>Simulated readings are mixed in</StatusBadge>}
            <TelemetryTable records={shown} />
          </>
        )}
      </Panel>
    </div>
  )
}
