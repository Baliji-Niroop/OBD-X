import { CircleAlert, CircleCheck, Database, Info, ScanLine } from 'lucide-react'
import { signalsFor } from '../data/signals'
import type { Powertrain, TelemetryRecord } from '../types'
import { findTelemetry, formatReading, signalState } from '../utils/telemetry'
import { IconTile } from '../components/ui/IconTile'
import { MetricValue } from '../components/ui/MetricValue'
import { Panel } from '../components/ui/Panel'
import { SignalChecklist } from '../components/SignalChecklist'
import { TelemetryTable } from '../components/TelemetryTable'

export function DiagnosticsPage({
  powertrain,
  telemetry,
}: {
  powertrain: Powertrain
  telemetry: TelemetryRecord[]
}) {
  const signals = signalsFor(powertrain)
  const states = signals.map((signal) => signalState(findTelemetry(telemetry, signal.id)))
  const receiving = states.filter((state) => state === 'live').length
  const problems = states.filter((state) => state === 'stale' || state === 'invalid').length
  const waiting = telemetry.length === 0
  const validShare = telemetry.length
    ? (telemetry.filter((record) => record.validity === 'VALID').length / telemetry.length) * 100
    : null

  return (
    <div className="page-stack">
      <section className="metric-grid metric-grid--3" aria-label="Diagnostic summary">
        <MetricValue
          icon={<IconTile icon={CircleCheck} tone="green" size="sm" />}
          label="Signals receiving"
          value={waiting ? null : `${receiving} of ${signals.length}`}
          state={waiting ? 'waiting' : 'ready'}
          meta="Supported signals reporting a valid value"
        />
        <MetricValue
          icon={<IconTile icon={Database} tone="blue" size="sm" />}
          label="Reading quality"
          value={validShare === null ? null : formatReading(validShare)}
          unit="% valid"
          state={waiting ? 'waiting' : 'ready'}
          meta={problems ? `${problems} signal${problems === 1 ? '' : 's'} stale or invalid` : 'No stale or invalid signals'}
        />
        <MetricValue
          icon={<IconTile icon={ScanLine} tone="slate" size="sm" />}
          label="Fault codes"
          value="Not read"
          meta="Stored trouble codes need a scan tool"
        />
      </section>

      <Panel
        title="Signal coverage"
        eyebrow="What the source is reporting"
        description="Each signal OBD-X understands, and whether the connected source is supplying it."
        icon={<IconTile icon={CircleCheck} tone="green" />}
      >
        <SignalChecklist signals={signals} telemetry={telemetry} />
      </Panel>

      <section className="note-card" aria-label="Diagnostic scope">
        <IconTile icon={Info} tone="blue" />
        <div>
          <h2>Readings are not a diagnosis</h2>
          <p>
            A stale or missing signal means the source did not supply it, not that a part has failed. OBD-X does not read or decode
            diagnostic trouble codes or freeze-frame data, and it never infers fault codes from measurements.
          </p>
        </div>
      </section>

      {!waiting && (
        <Panel
          title="All records"
          eyebrow="Latest sample"
          icon={<IconTile icon={CircleAlert} tone="slate" />}
        >
          <details className="disclosure">
            <summary>Show {telemetry.length} records</summary>
            <TelemetryTable records={telemetry} />
          </details>
        </Panel>
      )}
    </div>
  )
}
