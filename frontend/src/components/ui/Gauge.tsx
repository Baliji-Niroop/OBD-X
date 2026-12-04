import type { Tone } from './IconTile'

const SIZE = 188
const STROKE = 14
const RADIUS = (SIZE - STROKE) / 2
const CENTER = SIZE / 2

function pointAt(angleDegrees: number): string {
  const radians = (angleDegrees * Math.PI) / 180
  return `${(CENTER + RADIUS * Math.cos(radians)).toFixed(2)} ${(CENTER + RADIUS * Math.sin(radians)).toFixed(2)}`
}

const ARC = `M${pointAt(135)} A${RADIUS} ${RADIUS} 0 1 1 ${pointAt(45)}`

export function Gauge({
  label,
  value,
  min = 0,
  max,
  unit,
  tone = 'blue',
  decimals = 0,
}: {
  label: string
  value: number | null | undefined
  min?: number
  max: number
  unit: string
  tone?: Tone
  decimals?: number
}) {
  const hasValue = typeof value === 'number' && Number.isFinite(value)
  const percent = hasValue ? Math.max(0, Math.min(100, ((value - min) / (max - min)) * 100)) : 0
  const text = hasValue
    ? new Intl.NumberFormat(undefined, { maximumFractionDigits: decimals, minimumFractionDigits: decimals }).format(value)
    : '—'

  return (
    <figure className="gauge" aria-label={`${label}: ${hasValue ? `${text} ${unit}` : 'no reading'}`}>
      <div className="gauge__dial">
        <svg viewBox={`0 0 ${SIZE} ${SIZE}`} aria-hidden="true">
          <path className="gauge__track" d={ARC} pathLength={100} strokeWidth={STROKE} />
          {hasValue && percent > 0 && (
            <path
              className={`gauge__value gauge__value--${tone}`}
              d={ARC}
              pathLength={100}
              strokeWidth={STROKE}
              strokeDasharray={`${percent} 100`}
            />
          )}
        </svg>
        <div className="gauge__readout">
          <span className={`gauge__number${hasValue ? '' : ' gauge__number--empty'}`}>{text}</span>
          <span className="gauge__unit">{unit}</span>
        </div>
      </div>
      <figcaption>{label}</figcaption>
    </figure>
  )
}
