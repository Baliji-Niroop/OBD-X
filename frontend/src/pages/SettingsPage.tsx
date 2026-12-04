import { ArrowRight, Car, Lock, RotateCcw, Unplug, Users } from 'lucide-react'
import { IconTile } from '../components/ui/IconTile'
import { StatusBadge } from '../components/ui/StatusBadge'
import { roleLabels, type Role } from '../data/roles'
import type { Powertrain, SourceState } from '../types'

export function SettingsPage({
  role,
  onRoleChange,
  powertrain,
  onPowertrainChange,
  source,
  sourceLabel,
  onOpenConnect,
  onResetPreferences,
}: {
  role: Role
  onRoleChange: (role: Role) => void
  powertrain: Powertrain
  onPowertrainChange: (powertrain: Powertrain) => void
  source: SourceState | null
  sourceLabel: string
  onOpenConnect: () => void
  onResetPreferences: () => void
}) {
  return (
    <div className="settings-layout">
      <section className="settings-card">
        <IconTile icon={Users} tone="violet" />
        <h2>Workspace role</h2>
        <p>{roleLabels[role].description}</p>
        <div className="segmented-control" role="group" aria-label="Workspace role">
          {(Object.keys(roleLabels) as Role[]).map((value) => (
            <button
              key={value}
              className={role === value ? 'is-selected' : ''}
              aria-pressed={role === value}
              onClick={() => onRoleChange(value)}
            >
              {roleLabels[value].label}
            </button>
          ))}
        </div>
      </section>

      <section className="settings-card">
        <IconTile icon={Car} tone="blue" />
        <h2>Vehicle type</h2>
        <p>Chooses which signals and trip metrics are shown.</p>
        <div className="segmented-control" role="group" aria-label="Vehicle type">
          {(['ICE', 'EV'] as const).map((value) => (
            <button
              key={value}
              className={powertrain === value ? 'is-selected' : ''}
              aria-pressed={powertrain === value}
              onClick={() => onPowertrainChange(value)}
            >
              {value === 'ICE' ? 'Combustion' : 'Electric'}
            </button>
          ))}
        </div>
      </section>

      <section className="settings-card">
        <IconTile icon={Unplug} tone="green" />
        <h2>Data source</h2>
        <p>{source?.detail || 'Reading source status.'}</p>
        <div className="settings-card__row">
          <StatusBadge tone={source && source.active !== 'none' ? 'positive' : 'muted'} dot>{sourceLabel}</StatusBadge>
          <button className="text-button" onClick={onOpenConnect}>
            Manage on Connect <ArrowRight size={14} aria-hidden="true" />
          </button>
        </div>
      </section>

      <section className="settings-card">
        <IconTile icon={RotateCcw} tone="amber" />
        <h2>Saved preferences</h2>
        <p>Clears the role, vehicle type and last-used source remembered by this browser, then reloads. Recorded readings are not touched.</p>
        <button className="button button--secondary" onClick={onResetPreferences}>Reset preferences</button>
      </section>

      <section className="settings-card settings-card--wide">
        <IconTile icon={Lock} tone="slate" />
        <h2>Storage and privacy</h2>
        <p>Readings, alerts, trips and reports stay on this computer. The app makes no internet requests.</p>
      </section>
    </div>
  )
}
