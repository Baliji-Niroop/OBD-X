import { useEffect, useMemo, useRef, useState, type PointerEvent } from 'react'
import type { TelemetryPoint } from '../../types'
import { formatReading } from '../../utils/telemetry'
import type { Tone } from './IconTile'

const PAD = { top: 14, right: 16, bottom: 28, left: 48 }

function niceTicks(low: number, high: number, count: number): number[] {
  const span = high - low || 1
  const raw = span / count
  const magnitude = 10 ** Math.floor(Math.log10(raw))
  const norm = raw / magnitude
  const step = (norm < 1.5 ? 1 : norm < 3 ? 2 : norm < 7 ? 5 : 10) * magnitude
  const ticks: number[] = []
  // Start at or below the lowest value and end at or above the highest, so the line stays inside the plot.
  const first = Math.floor(low / step + 1e-9)
  const last = Math.max(first + 1, Math.ceil(high / step - 1e-9))
  for (let index = first; index <= last; index += 1) {
    ticks.push(Number((index * step).toFixed(10)))
  }
  return ticks
}

function clockLabel(timestamp: string): string {
  const date = new Date(timestamp)
  return Number.isNaN(date.getTime())
    ? ''
    : new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit', second: '2-digit' }).format(date)
}

export function LiveChart({
  points,
  label,
  unit,
  height = 220,
  tone = 'blue',
}: {
  points: TelemetryPoint[]
  label: string
  unit: string | null
  height?: number
  tone?: Tone
}) {
  const wrapRef = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(0)
  const [hover, setHover] = useState<number | null>(null)

  useEffect(() => {
    const element = wrapRef.current
    if (!element) return
    setWidth(Math.floor(element.clientWidth))
    const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry.contentRect.width)))
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  const chart = useMemo(() => {
    if (points.length < 2 || width < 120) return null
    const values = points.map((point) => point.value)
    const lowest = Math.min(...values)
    const highest = Math.max(...values)
    const flat = lowest === highest
    const ticks = niceTicks(flat ? lowest - 1 : lowest, flat ? highest + 1 : highest, 4)
    const step = ticks.length > 1 ? ticks[1] - ticks[0] : 1
    const decimals = Math.min(3, Math.max(0, Math.ceil(-Math.log10(step) - 1e-9)))
    const tickLabel = (value: number) => new Intl.NumberFormat(undefined, {
      minimumFractionDigits: decimals,
      maximumFractionDigits: decimals,
    }).format(value)
    const yMin = ticks[0]
    const yMax = ticks[ticks.length - 1]
    const times = points.map((point) => Date.parse(point.timestamp))
    const useTime = times.every(Number.isFinite) && times[times.length - 1] > times[0]
    const xMin = useTime ? times[0] : 0
    const xSpan = useTime ? times[times.length - 1] - times[0] : points.length - 1
    const plotWidth = width - PAD.left - PAD.right
    const plotHeight = height - PAD.top - PAD.bottom
    const x = (index: number) => PAD.left + (((useTime ? times[index] - xMin : index) / xSpan) * plotWidth)
    const y = (value: number) => PAD.top + (1 - (value - yMin) / (yMax - yMin || 1)) * plotHeight
    const coords = points.map((point, index) => [x(index), y(point.value)] as const)
    const line = coords.map(([cx, cy], index) => `${index ? 'L' : 'M'}${cx.toFixed(1)} ${cy.toFixed(1)}`).join(' ')
    const baseline = PAD.top + plotHeight
    const area = `${line} L${coords[coords.length - 1][0].toFixed(1)} ${baseline} L${coords[0][0].toFixed(1)} ${baseline} Z`
    const labelAt = (index: number) => points[index].label ?? clockLabel(points[index].timestamp)
    return { ticks, tickLabel, y, coords, line, area, baseline, plotWidth, labelAt }
  }, [points, width, height])

  const onMove = (event: PointerEvent<SVGSVGElement>) => {
    if (!chart) return
    const bounds = event.currentTarget.getBoundingClientRect()
    const pointerX = event.clientX - bounds.left
    let nearest = 0
    let distance = Infinity
    chart.coords.forEach(([cx], index) => {
      const gap = Math.abs(cx - pointerX)
      if (gap < distance) {
        distance = gap
        nearest = index
      }
    })
    setHover(nearest)
  }

  if (points.length < 2) {
    return <p className="trend-hint">Not enough readings to draw {label.toLowerCase()} yet.</p>
  }

  const latest = points[points.length - 1]
  const summary = latest
    ? `${label} trend, ${points.length} samples, latest ${formatReading(latest.value)}${unit ? ` ${unit}` : ''}`
    : `${label} trend`
  const active = hover !== null && chart ? hover : null
  const tooltipLeft = active !== null && chart ? chart.coords[active][0] : 0

  return (
    <div className="live-chart" ref={wrapRef} style={{ height }}>
      {chart && (
        <svg
          width={width}
          height={height}
          role="img"
          aria-label={summary}
          onPointerMove={onMove}
          onPointerLeave={() => setHover(null)}
        >
          {chart.ticks.map((tick) => (
            <g key={tick}>
              <line className="live-chart__grid" x1={PAD.left} x2={width - PAD.right} y1={chart.y(tick)} y2={chart.y(tick)} />
              <text className="live-chart__tick" x={PAD.left - 8} y={chart.y(tick)} textAnchor="end" dominantBaseline="middle">
                {chart.tickLabel(tick)}
              </text>
            </g>
          ))}
          <path className={`live-chart__area live-chart__area--${tone}`} d={chart.area} />
          <path className={`live-chart__line live-chart__line--${tone}`} d={chart.line} />
          {[0, Math.floor((points.length - 1) / 2), points.length - 1].map((index, slot) => (
            <text
              key={index}
              className="live-chart__tick"
              x={chart.coords[index][0]}
              y={chart.baseline + 18}
              textAnchor={slot === 0 ? 'start' : slot === 2 ? 'end' : 'middle'}
            >
              {chart.labelAt(index)}
            </text>
          ))}
          {active !== null && (
            <g>
              <line className="live-chart__cursor" x1={chart.coords[active][0]} x2={chart.coords[active][0]} y1={PAD.top} y2={chart.baseline} />
              <circle className={`live-chart__dot live-chart__dot--${tone}`} cx={chart.coords[active][0]} cy={chart.coords[active][1]} r={4.5} />
            </g>
          )}
        </svg>
      )}
      {active !== null && chart && (
        <div
          className="live-chart__tooltip"
          style={{ left: tooltipLeft, transform: `translateX(${tooltipLeft > width - 150 ? '-105%' : '12px'})` }}
        >
          <strong>{formatReading(points[active].value)}{unit ? ` ${unit}` : ''}</strong>
          <span>{chart.labelAt(active)}</span>
        </div>
      )}
    </div>
  )
}
