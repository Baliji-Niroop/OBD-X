import type { ReactNode } from 'react'

export type StatusTone = 'neutral' | 'positive' | 'warning' | 'critical' | 'info' | 'muted'

export function StatusBadge({
  children,
  tone = 'neutral',
  dot = false,
  live = false,
}: {
  children: ReactNode
  tone?: StatusTone
  dot?: boolean
  live?: boolean
}) {
  return (
    <span className={`status-badge tone-${tone}`}>
      {(dot || live) && <span className={`status-badge__dot${live ? ' status-badge__dot--live' : ''}`} aria-hidden="true" />}
      {children}
    </span>
  )
}
