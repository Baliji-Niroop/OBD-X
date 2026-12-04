import { BatteryCharging, ChartLine, Cog, Info, ListChecks } from 'lucide-react'
import { signalsFor } from '../data/signals'
import type { Powertrain, TelemetryRecord, TelemetrySample } from '../types'
import { findTelemetry, signalState } from '../utils/telemetry'
import { IconTile } from '../components/ui/IconTile'
import { Panel } from '../components/ui/Panel'
import { StatusBadge } from '../components/ui/StatusBadge'
import { SignalChecklist } from '../components/SignalChecklist'
import { TrendExplorer } from '../components/TrendExplorer'

type Kind = 'engine' | 'battery'

const COPY: Record<Kind, {
  powertrain: Powertrain
  wrongTitle: string
  wrongText: string
  switchLabel: string
  needsTitle: string
  needsText: string
  limitTitle: string
  limitText: string
}> = {
  engine: {
    powertrain: 'ICE',
    wrongTitle: 'Engine analytics apply to combustion vehicles',
    wrongText: 'Switch to the combustion view to see engine speed, coolant temperature and fuel trims.',
    switchLabel: 'Switch to combustion view',
    needsTitle: 'Signals required for engine analytics',
    needsText: 'OBD-X needs these readings from your source. Graphs are drawn only for the ones it is receiving.',
    limitTitle: 'Fuel consumption',
    limitText: 'Fuel use is only calculated when a source supplies a fuel-rate reading. The standard adapter readings above do not include one.',
  },
  battery: {
    powertrain: 'EV',
    wrongTitle: 'Battery analytics apply to electric vehicles',
    wrongText: 'Switch to the electric view to see state of charge, battery temperature and battery power.',
    switchLabel: 'Switch to electric view',
    needsTitle: 'Signals required for battery analytics',
    needsText: 'OBD-X needs these readings from your source. Graphs are drawn only for the ones it is receiving.',
    limitTitle: 'Battery management system',
    limitText: 'Cell-level data, state of health, charging sessions and motor temperatures need a CAN or BMS connection, which is not available in this version.',
  },
}

export function AnalyticsPage({
  kind,
  powertrain,
  telemetry,
  history,
  onPowertrainChange,
}: {
  kind: Kind
  powertrain: Powertrain
  telemetry: TelemetryRecord[]
  history: TelemetrySample[]
  onPowertrainChange: (powertrain: Powertrain) => void
}) {
  const copy = COPY[kind]

  if (powertrain !== copy.powertrain) {
    return (
      <div className="page-stack">
        <section className="hero-state">
          <span className="hero-state__icon" aria-hidden="true">
            {kind === 'engine' ? <Cog size={32} /> : <BatteryCharging size={32} />}
          </span>
          <h2>{copy.wrongTitle}</h2>
          <p>{copy.wrongText}</p>
          <div className="hero-state__actions">
            <button className="button button--primary" onClick={() => onPowertrainChange(copy.powertrain)}>{copy.switchLabel}</button>
          </div>
        </section>
      </div>
    )
  }

  const signals = signalsFor(copy.powertrain)
  const receiving = signals.filter((signal) => signalState(findTelemetry(telemetry, signal.id)) === 'live').length

  return (
    <div className="page-stack">
      <Panel
        title={copy.needsTitle}
        eyebrow="Step 1"
        description={copy.needsText}
        icon={<IconTile icon={ListChecks} tone="blue" />}
        action={<StatusBadge tone={receiving === signals.length ? 'positive' : receiving ? 'warning' : 'neutral'}>{receiving} of {signals.length} receiving</StatusBadge>}
      >
        <SignalChecklist signals={signals} telemetry={telemetry} />
      </Panel>

      <Panel
        title="Trends"
        eyebrow="Step 2"
        icon={<IconTile icon={ChartLine} tone="violet" />}
      >
        <TrendExplorer signals={signals} history={history} />
      </Panel>

      <section className="note-card" aria-label={copy.limitTitle}>
        <IconTile icon={Info} tone="slate" />
        <div>
          <h2>{copy.limitTitle}</h2>
          <p>{copy.limitText}</p>
        </div>
      </section>
    </div>
  )
}
