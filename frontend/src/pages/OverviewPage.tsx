import { ArrowRight, Car, ChartLine, CircleGauge, Clock3, Radio, Route, ShieldAlert, ShieldCheck } from 'lucide-react'
import { signalLabel, signalsFor } from '../data/signals'
import type { HealthReport, Powertrain, SafetyAlert, TelemetryRecord, TelemetrySample, TripRecord } from '../types'
import { findTelemetry, formatAge, formatTimestamp, latestTimestamp, pointsFor } from '../utils/telemetry'
import { EmptyState } from '../components/ui/EmptyState'
import { IconTile } from '../components/ui/IconTile'
import { LiveChart } from '../components/ui/LiveChart'
import { MetricValue } from '../components/ui/MetricValue'
import { Panel } from '../components/ui/Panel'
import { SignalIcon } from '../components/ui/SignalIcon'
import { signalVisual } from '../data/signalVisuals'
import { StatusBadge } from '../components/ui/StatusBadge'

const TREND_SIGNALS: Record<Powertrain, string[]> = {
  ICE: ['speed_kph', 'rpm', 'coolant_c', 'voltage_v'],
  EV: ['speed_kph', 'battery_soc_pct', 'battery_temp_c', 'battery_power_kw'],
}

function scoreTone(score: number): 'green' | 'amber' | 'red' {
  return score >= 80 ? 'green' : score >= 60 ? 'amber' : 'red'
}

export function OverviewPage({
  powertrain,
  sourceLabel,
  telemetry,
  history,
  alerts,
  alertsLoaded,
  alertError,
  trips,
  tripsLoaded,
  tripsError,
  canOpenTripAnalytics,
  report,
  onNavigate,
}: {
  powertrain: Powertrain
  sourceLabel: string
  telemetry: TelemetryRecord[]
  history: TelemetrySample[]
  alerts: SafetyAlert[]
  alertsLoaded: boolean
  alertError: string
  trips: TripRecord[]
  tripsLoaded: boolean
  tripsError: string
  canOpenTripAnalytics: boolean
  report: HealthReport | null
  onNavigate: (page: 'Safety Centre' | 'Trip Analytics') => void
}) {
  const definitions = signalsFor(powertrain)
  const signals = definitions.slice(0, 4)
  const lastTimestamp = latestTimestamp(telemetry)
  const activeAlerts = alerts.filter((alert) => !alert.acknowledged)
  const waiting = telemetry.length === 0
  const trendSignals = TREND_SIGNALS[powertrain].filter((signalId) => pointsFor(history, signalId).length >= 2)
  const failing = sourceLabel === 'DISCONNECTED' || sourceLabel === 'ERROR'
  const score = report?.available ? report.overall.score : null

  return (
    <div className="page-stack">
      <section className="vehicle-summary" aria-label="Vehicle status">
        <div className="vehicle-summary__block">
          <IconTile icon={Car} tone="slate" size="lg" />
          <div>
            <span className="vehicle-summary__label">Vehicle</span>
            <strong>OBD-X EX1</strong>
            <span className="vehicle-summary__sub">{powertrain === 'ICE' ? 'Combustion' : 'Electric'} profile</span>
          </div>
        </div>
        <div className="vehicle-summary__block">
          <IconTile icon={score === null ? CircleGauge : ShieldCheck} tone={score === null ? 'slate' : scoreTone(score)} size="lg" />
          <div>
            <span className="vehicle-summary__label">Condition</span>
            {report?.available && score !== null ? (
              <>
                <strong>{score}<small>/100</small> <span className="vehicle-summary__verdict">{report.overall.label}</span></strong>
                <span className="vehicle-summary__sub">
                  Last {report.window.samples} samples{report.synthetic ? ' · simulated' : ''}
                </span>
              </>
            ) : (
              <>
                <strong className="vehicle-summary__pending">Collecting data</strong>
                <span className="vehicle-summary__sub">{report && !report.available ? report.reason : 'Building the first report.'}</span>
              </>
            )}
          </div>
        </div>
        <div className="vehicle-summary__block">
          <IconTile icon={Radio} tone={failing ? 'red' : 'green'} size="lg" />
          <div>
            <span className="vehicle-summary__label">Connection</span>
            <strong>{sourceLabel}</strong>
            <span className="vehicle-summary__sub">
              <Clock3 size={13} aria-hidden="true" />
              {lastTimestamp ? formatAge(lastTimestamp) : 'Waiting for first sample'}
            </span>
          </div>
        </div>
      </section>

      <section className="metric-grid metric-grid--4" aria-label="Current measurements">
        {signals.map((signal) => {
          const record = findTelemetry(telemetry, signal.id)
          return (
            <MetricValue
              key={signal.id}
              icon={<SignalIcon signalId={signal.id} size="sm" />}
              label={signal.label}
              value={record?.value}
              unit={record?.unit ?? signal.unit}
              quality={record?.validity}
              state={waiting ? 'waiting' : record ? 'ready' : 'missing'}
              meta={waiting ? undefined : record ? formatAge(record.timestamp) : 'Not reported by this source'}
            />
          )
        })}
      </section>

      <Panel
        title="Live trends"
        eyebrow="This session"
        icon={<IconTile icon={ChartLine} tone="blue" />}
        description={trendSignals.length ? 'Drawn from readings received since you connected.' : undefined}
      >
        {trendSignals.length === 0 ? (
          <p className="trend-hint">
            <ChartLine size={18} aria-hidden="true" />
            {waiting
              ? 'Waiting for the first readings. Graphs appear after two samples.'
              : 'Graphs appear once a signal has reported at least two readings.'}
          </p>
        ) : (
          <div className="chart-grid">
            {trendSignals.map((signalId) => {
              const definition = definitions.find((signal) => signal.id === signalId)
              return (
                <section className="chart-card" key={signalId} aria-label={`${signalLabel(signalId)} trend`}>
                  <header className="chart-card__header">
                    <h3>{signalLabel(signalId)}</h3>
                    {definition && <span>{definition.unit}</span>}
                  </header>
                  <LiveChart
                    points={pointsFor(history, signalId)}
                    label={signalLabel(signalId)}
                    unit={definition?.unit ?? null}
                    height={190}
                    tone={signalVisual(signalId).tone}
                  />
                </section>
              )
            })}
          </div>
        )}
      </Panel>

      <div className="overview-grid">
        <Panel
          title="Safety alerts"
          eyebrow="Rule-based"
          icon={<IconTile icon={activeAlerts.length ? ShieldAlert : ShieldCheck} tone={activeAlerts.length ? 'amber' : 'green'} />}
          action={(
            <button className="text-button" onClick={() => onNavigate('Safety Centre')}>
              View <ArrowRight size={14} aria-hidden="true" />
            </button>
          )}
        >
          {!alertsLoaded ? (
            <EmptyState title="Alerts unavailable" description={alertError || 'Reading stored alerts.'} />
          ) : activeAlerts.length === 0 ? (
            <EmptyState title="All clear" description="No unacknowledged alerts." />
          ) : (
            <div className="alert-summary">
              <StatusBadge tone="warning" dot>{activeAlerts.length} active</StatusBadge>
              <p>{activeAlerts[0].explanation}</p>
              <span>{signalLabel(activeAlerts[0].parameter_id)} · {formatTimestamp(activeAlerts[0].timestamp)}</span>
            </div>
          )}
        </Panel>

        <Panel
          title="Recent trips"
          eyebrow="Saved on this computer"
          icon={<IconTile icon={Route} tone="violet" />}
          action={canOpenTripAnalytics ? (
            <button className="text-button" onClick={() => onNavigate('Trip Analytics')}>
              Open <ArrowRight size={14} aria-hidden="true" />
            </button>
          ) : undefined}
        >
          {!tripsLoaded ? (
            <EmptyState title={tripsError ? 'Trip history unavailable' : 'Loading trips'} description={tripsError || 'Reading saved trips.'} />
          ) : trips.length === 0 ? (
            <EmptyState title="No trips yet" description="Start a trip from Trip Analytics to record one." />
          ) : (
            <ul className="record-list">
              {trips.slice(0, 3).map((trip) => (
                <li key={trip.id}>
                  <span>{formatTimestamp(trip.started_at)}</span>
                  <strong>{trip.summary?.distance_km == null
                    ? trip.status === 'ACTIVE' ? 'In progress' : '—'
                    : `${trip.summary.distance_km.toFixed(1)} km`}</strong>
                </li>
              ))}
            </ul>
          )}
        </Panel>

        <Panel
          title="Fault codes"
          eyebrow="Not read by this version"
          icon={<IconTile icon={CircleGauge} tone="slate" />}
        >
          <EmptyState
            title="Fault codes are not read"
            description="OBD-X shows live measurements only. Use a scan tool to read stored trouble codes."
          />
        </Panel>
      </div>
    </div>
  )
}
