import { useState } from 'react'
import { Panel } from '../components/ui/Panel'
import { AlertList } from '../components/AlertList'
import { StatusBadge } from '../components/ui/StatusBadge'
import type { SafetyAlert } from '../types'

export function SafetyPage({
  alerts,
  loaded,
  error,
  busyAlertId,
  onAcknowledge,
}: {
  alerts: SafetyAlert[]
  loaded: boolean
  error: string
  busyAlertId: number | null
  onAcknowledge: (alertId: number) => void
}) {
  const [view, setView] = useState<'active' | 'history'>('active')
  const shownAlerts = view === 'active'
    ? alerts.filter((alert) => !alert.acknowledged)
    : alerts.filter((alert) => alert.acknowledged)
  const activeCount = alerts.filter((alert) => !alert.acknowledged).length

  return (
    <div className="page-stack">
      <section className="safety-summary">
        <div>
          <span className="eyebrow">Alert state</span>
          <h2>{loaded ? `${activeCount} active` : 'Unavailable'}</h2>
          <p>Rule-based screening is not a confirmed diagnosis. Review the signal, threshold, source and recommended action.</p>
        </div>
        <StatusBadge tone={loaded ? activeCount ? 'warning' : 'positive' : error ? 'critical' : 'muted'} dot>
          {loaded ? 'Local alert data' : error ? 'Unavailable' : 'Loading'}
        </StatusBadge>
      </section>
      {error && <p className="inline-error" role="alert">{error}</p>}
      <Panel
        title={view === 'active' ? 'Active alerts' : 'Alert history'}
        eyebrow="Safety centre"
        action={(
          <div className="segmented-control" role="group" aria-label="Alert view">
            <button
              className={view === 'active' ? 'is-selected' : ''}
              aria-pressed={view === 'active'}
              disabled={!loaded}
              onClick={() => setView('active')}
            >
              Active
            </button>
            <button
              className={view === 'history' ? 'is-selected' : ''}
              aria-pressed={view === 'history'}
              disabled={!loaded}
              onClick={() => setView('history')}
            >
              History
            </button>
          </div>
        )}
      >
        {!loaded ? (
          <div className="empty-state">
            <h3>{error ? 'Alert data unavailable' : 'Loading alert state'}</h3>
            <p>{error ? 'See the error above for details.' : 'Reading stored alerts.'}</p>
          </div>
        ) : (
          <AlertList
            alerts={shownAlerts}
            history={view === 'history'}
            busyAlertId={busyAlertId}
            onAcknowledge={onAcknowledge}
          />
        )}
      </Panel>
    </div>
  )
}
