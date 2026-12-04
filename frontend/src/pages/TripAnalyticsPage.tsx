import { formatDuration, formatTimestamp } from '../utils/telemetry'
import type { Powertrain, TripRecord } from '../types'
import { Panel } from '../components/ui/Panel'
import { MetricValue } from '../components/ui/MetricValue'
import { StatusBadge } from '../components/ui/StatusBadge'
import { EmptyState } from '../components/ui/EmptyState'

function formatMetric(value: number | null | undefined, unit: string, digits = 1): string {
  return value == null ? '—' : `${value.toFixed(digits)} ${unit}`
}

export function TripAnalyticsPage({
  trips,
  tripsLoaded,
  tripId,
  powertrain,
  simulated,
  connected,
  busy,
  error,
  onStart,
  onEnd,
}: {
  trips: TripRecord[]
  tripsLoaded: boolean
  tripId: string | null
  powertrain: Powertrain
  simulated: boolean
  connected: boolean
  busy: boolean
  error: string
  onStart: () => void
  onEnd: () => void
}) {
  const activeTrip = trips.find((trip) => trip.id === tripId)
  const tripProfileMismatch = activeTrip !== undefined && activeTrip.powertrain !== powertrain
  const latestTrip = trips.find((trip) => trip.powertrain === powertrain && trip.status === 'COMPLETE')
  const summary = latestTrip?.summary
  const efficiency = powertrain === 'ICE'
    ? formatMetric(summary?.fuel_economy_km_per_l, 'km/L')
    : formatMetric(summary?.energy_consumption_wh_per_km, 'Wh/km', 0)
  const usage = powertrain === 'ICE'
    ? formatMetric(summary?.fuel_consumed_l, 'L', 2)
    : formatMetric(summary?.energy_consumed_kwh, 'kWh', 2)

  return (
    <div className="page-stack">
      <section className="trip-control">
        <div>
          <span className="eyebrow">Trip recorder</span>
          <h2>{activeTrip ? 'Trip in progress' : 'No active trip'}</h2>
          <p>{tripProfileMismatch
            ? `The active trip uses ${activeTrip.powertrain} signals. Switch the powertrain view to match before adding samples.`
            : simulated
              ? 'Trip records use timestamped telemetry from the built-in simulator; this is not physical vehicle data.'
              : 'Trip records use timestamped telemetry from the connected OBD-II adapter.'}</p>
        </div>
        {activeTrip
          ? (
            <button className="button button--primary" disabled={busy} onClick={onEnd}>
              {busy ? 'Saving…' : 'End trip'}
            </button>
          )
          : (
            <button className="button button--primary" disabled={busy || !tripsLoaded || !connected} onClick={onStart}>
              {busy ? 'Starting…' : connected ? 'Start trip' : 'Connect a source first'}
            </button>
          )}
      </section>
      {error && <p className="inline-error" role="alert">{error}</p>}

      <section className="trip-summary" aria-label="Latest completed trip metrics">
        <MetricValue compact label="Latest distance" value={summary?.distance_km ?? null} unit="km" meta="Latest completed trip" />
        <MetricValue compact label="Duration" value={summary?.duration_s == null ? null : formatDuration(summary.duration_s)} meta="Latest completed trip" />
        <MetricValue compact label={powertrain === 'ICE' ? 'Fuel used' : 'Energy used'} value={usage} meta="Latest completed trip" />
        <MetricValue compact label={powertrain === 'ICE' ? 'Fuel economy' : 'Energy per distance'} value={efficiency} meta="Latest completed trip" />
      </section>

      <Panel
        title="Saved trips"
        eyebrow="Local history"
        description="Metrics are calculated from valid samples; unavailable fields remain unreported."
        action={<StatusBadge tone="info">{tripsLoaded ? `${trips.length} records` : 'Loading'}</StatusBadge>}
      >
        {!tripsLoaded ? (
          <EmptyState
            title={error ? 'Trip history unavailable' : 'Loading trip history'}
            description={error ? 'See the error above for details.' : 'Reading saved trips.'}
          />
        ) : trips.length === 0 ? (
          <EmptyState title="No saved trips" description="Start a trip to record telemetry locally." />
        ) : (
          <div className="table-scroll" role="region" aria-label="Saved trips" tabIndex={0}>
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">Started</th>
                  <th scope="col">Powertrain</th>
                  <th scope="col">Source</th>
                  <th scope="col">Duration</th>
                  <th scope="col">Distance</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                {trips.map((trip) => (
                  <tr key={trip.id}>
                    <td>{formatTimestamp(trip.started_at)}</td>
                    <td>{trip.powertrain}</td>
                    <td>{trip.source ?? 'Not recorded'}</td>
                    <td>{formatDuration(trip.summary?.duration_s)}</td>
                    <td>{formatMetric(trip.summary?.distance_km, 'km')}</td>
                    <td>
                      <StatusBadge tone={trip.status === 'ACTIVE' ? 'warning' : 'muted'} dot>
                        {trip.status === 'ACTIVE' ? 'In progress' : 'Complete'}
                      </StatusBadge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      {summary?.limitations && summary.limitations.length > 0 && (
        <Panel title="Latest trip limitations" eyebrow="Data quality">
          <ul className="limitation-list">
            {summary.limitations.map((limitation) => <li key={limitation}>{limitation}</li>)}
          </ul>
        </Panel>
      )}
    </div>
  )
}
