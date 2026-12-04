import { signalsFor } from '../data/signals'
import type { Powertrain, TelemetryRecord, TelemetrySample } from '../types'
import { findTelemetry, formatAge } from '../utils/telemetry'
import { Gauge } from '../components/ui/Gauge'
import { MetricValue } from '../components/ui/MetricValue'
import { Panel } from '../components/ui/Panel'
import { SignalIcon } from '../components/ui/SignalIcon'
import { StatusBadge } from '../components/ui/StatusBadge'
import { TelemetryTable } from '../components/TelemetryTable'
import { TrendExplorer } from '../components/TrendExplorer'
import type { Tone } from '../components/ui/IconTile'

type GaugeSpec = { id: string; label: string; unit: string; max: number; min?: number; tone: Tone; decimals?: number }

const GAUGES: Record<Powertrain, GaugeSpec[]> = {
  ICE: [
    { id: 'speed_kph', label: 'Speed', unit: 'km/h', max: 240, tone: 'blue' },
    { id: 'rpm', label: 'Engine speed', unit: 'rpm', max: 8000, tone: 'violet' },
    { id: 'coolant_c', label: 'Coolant', unit: '°C', min: 40, max: 130, tone: 'red' },
  ],
  EV: [
    { id: 'speed_kph', label: 'Speed', unit: 'km/h', max: 240, tone: 'blue' },
    { id: 'battery_soc_pct', label: 'Charge', unit: '%', max: 100, tone: 'green' },
    { id: 'battery_temp_c', label: 'Battery temperature', unit: '°C', min: 0, max: 80, tone: 'red' },
  ],
}

export function CockpitPage({
  powertrain,
  telemetry,
  history,
  sourceLabel,
}: {
  powertrain: Powertrain
  telemetry: TelemetryRecord[]
  history: TelemetrySample[]
  sourceLabel: string
}) {
  const signals = signalsFor(powertrain)
  const gauges = GAUGES[powertrain]
  const gaugeIds = new Set(gauges.map((gauge) => gauge.id))
  const secondary = signals.filter((signal) => !gaugeIds.has(signal.id))
  const waiting = telemetry.length === 0

  return (
    <div className="page-stack">
      <section className="gauge-board" aria-label="Primary gauges">
        <header className="gauge-board__header">
          <StatusBadge tone={waiting ? 'neutral' : 'positive'} live={!waiting}>
            {waiting ? 'Waiting for first reading' : `Live · ${sourceLabel}`}
          </StatusBadge>
        </header>
        <div className="gauge-board__dials">
          {gauges.map((gauge) => (
            <Gauge
              key={gauge.id}
              label={gauge.label}
              unit={gauge.unit}
              min={gauge.min}
              max={gauge.max}
              tone={gauge.tone}
              decimals={gauge.decimals}
              value={findTelemetry(telemetry, gauge.id)?.value}
            />
          ))}
        </div>
      </section>

      {secondary.length > 0 && (
        <section className="metric-grid metric-grid--3" aria-label="Other readings">
          {secondary.map((signal) => {
            const record = findTelemetry(telemetry, signal.id)
            return (
              <MetricValue
                key={signal.id}
                compact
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
      )}

      <Panel title="Trend" eyebrow="This session" description="Pick a signal to graph. Only readings received since you connected are used.">
        <TrendExplorer signals={signals} history={history} />
      </Panel>

      {!waiting && (
        <Panel title="Raw records" eyebrow="Latest sample">
          <details className="disclosure">
            <summary>Show {telemetry.length} records</summary>
            <TelemetryTable records={telemetry} />
          </details>
        </Panel>
      )}
    </div>
  )
}
