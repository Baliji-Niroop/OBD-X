import { useState } from 'react'
import { ChartLine } from 'lucide-react'
import type { SignalDefinition } from '../data/signals'
import type { TelemetrySample } from '../types'
import { formatReading, pointsFor } from '../utils/telemetry'
import { LiveChart } from './ui/LiveChart'
import { signalVisual } from '../data/signalVisuals'

export function TrendExplorer({
  signals,
  history,
}: {
  signals: SignalDefinition[]
  history: TelemetrySample[]
}) {
  const [selectedId, setSelectedId] = useState('')
  const available = signals.filter((signal) => pointsFor(history, signal.id).length >= 2)

  if (available.length === 0) {
    return (
      <p className="trend-hint">
        <ChartLine size={18} aria-hidden="true" />
        Graphs appear once the source has reported at least two readings of a signal. Nothing is drawn from earlier sessions.
      </p>
    )
  }

  const selected = available.find((signal) => signal.id === selectedId) ?? available[0]
  const points = pointsFor(history, selected.id)
  const values = points.map((point) => point.value)
  const average = values.reduce((sum, value) => sum + value, 0) / values.length
  const stats = [
    ['Latest', values[values.length - 1]],
    ['Minimum', Math.min(...values)],
    ['Maximum', Math.max(...values)],
    ['Average', average],
  ] as const

  return (
    <div className="trend-explorer">
      <div className="chip-row" role="group" aria-label="Signal to graph">
        {available.map((signal) => (
          <button
            key={signal.id}
            className="chip"
            aria-pressed={signal.id === selected.id}
            onClick={() => setSelectedId(signal.id)}
          >
            {signal.label}
          </button>
        ))}
      </div>
      <LiveChart
        points={points}
        label={selected.label}
        unit={selected.unit}
        tone={signalVisual(selected.id).tone}
      />
      <dl className="stat-row">
        {stats.map(([name, value]) => (
          <div key={name}>
            <dt>{name}</dt>
            <dd>{formatReading(value)}<small>{selected.unit}</small></dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
