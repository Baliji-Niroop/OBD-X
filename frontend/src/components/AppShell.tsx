import { useEffect, useRef, useState, type ReactNode } from 'react'
import {
  Activity,
  BatteryCharging,
  Bell,
  CircleGauge,
  ClipboardList,
  FileText,
  Gauge,
  History,
  LayoutDashboard,
  Menu,
  Settings,
  ShieldCheck,
  Unplug,
  Wrench,
  X,
  type LucideIcon,
} from 'lucide-react'
import type { PageId, Powertrain } from '../types'
import { StatusBadge, type StatusTone } from './ui/StatusBadge'

const navigationGroups: { label: string; items: { id: PageId; icon: LucideIcon }[] }[] = [
  { label: 'Start', items: [{ id: 'Connect', icon: Unplug }] },
  {
    label: 'Monitor',
    items: [
      { id: 'Overview', icon: LayoutDashboard },
      { id: 'Live Cockpit', icon: Gauge },
    ],
  },
  {
    label: 'Vehicle',
    items: [
      { id: 'Diagnostics', icon: CircleGauge },
      { id: 'Safety Centre', icon: ShieldCheck },
      { id: 'Trip Analytics', icon: Activity },
    ],
  },
  {
    label: 'Analytics',
    items: [
      { id: 'Fuel & Engine', icon: Wrench },
      { id: 'Battery & Energy', icon: BatteryCharging },
    ],
  },
  {
    label: 'Records',
    items: [
      { id: 'Maintenance', icon: ClipboardList },
      { id: 'Vehicle History', icon: History },
      { id: 'Reports', icon: FileText },
    ],
  },
  { label: 'System', items: [{ id: 'Settings', icon: Settings }] },
]

const pageCopy: Record<PageId, { title: string; description: string }> = {
  Connect: { title: 'Connect', description: 'Choose where vehicle readings come from' },
  Overview: { title: 'Overview', description: 'Vehicle condition and live readings at a glance' },
  'Live Cockpit': { title: 'Live cockpit', description: 'Real-time gauges from the connected source' },
  Diagnostics: { title: 'Diagnostics', description: 'Which signals the source is reporting' },
  'Safety Centre': { title: 'Safety centre', description: 'Rule-based alerts with evidence' },
  'Trip Analytics': { title: 'Trip analytics', description: 'Recorded journeys and trip metrics' },
  'Fuel & Engine': { title: 'Engine analytics', description: 'Engine signals and their trends' },
  'Battery & Energy': { title: 'Battery analytics', description: 'Battery signals and their trends' },
  Maintenance: { title: 'Maintenance', description: 'Generic service intervals and what signals can hint at' },
  'Vehicle History': { title: 'Vehicle history', description: 'Readings stored on this computer' },
  Reports: { title: 'Reports', description: 'Health reports and CSV analysis' },
  Settings: { title: 'Settings', description: 'Role, vehicle type and preferences' },
}

function sourceTone(sourceLabel: string): StatusTone {
  if (sourceLabel === 'SERVICE OFFLINE' || sourceLabel === 'DISCONNECTED' || sourceLabel === 'ERROR') return 'critical'
  if (sourceLabel === 'CONNECTING' || sourceLabel === 'STARTING') return 'warning'
  if (sourceLabel.startsWith('OBD-II')) return 'positive'
  if (sourceLabel === 'SIMULATOR') return 'info'
  return 'neutral'
}

function isLive(sourceLabel: string): boolean {
  return sourceLabel === 'SIMULATOR' || sourceLabel.startsWith('OBD-II')
}

export function AppShell({
  page,
  allowedPages,
  powertrain,
  sourceLabel,
  activeAlerts,
  children,
  onNavigate,
  onPowertrainChange,
}: {
  page: PageId
  allowedPages: PageId[]
  powertrain: Powertrain
  sourceLabel: string
  activeAlerts: number
  children: ReactNode
  onNavigate: (page: PageId) => void
  onPowertrainChange: (powertrain: Powertrain) => void
}) {
  const [mobileNavOpen, setMobileNavOpen] = useState(false)
  const menuButtonRef = useRef<HTMLButtonElement>(null)
  const closeButtonRef = useRef<HTMLButtonElement>(null)
  const sidebarRef = useRef<HTMLElement | null>(null)
  const copy = pageCopy[page]
  const visibleGroups = navigationGroups
    .map((group) => ({
      ...group,
      items: group.items.filter((item) => allowedPages.includes(item.id)),
    }))
    .filter((group) => group.items.length > 0)

  useEffect(() => {
    if (!mobileNavOpen) return
    closeButtonRef.current?.focus()
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setMobileNavOpen(false)
        menuButtonRef.current?.focus()
        return
      }

      if (event.key === 'Tab') {
        const focusable = sidebarRef.current?.querySelectorAll<HTMLElement>('a[href], button:not(:disabled)')
        if (!focusable?.length) return
        const first = focusable[0]
        const last = focusable[focusable.length - 1]
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault()
          last.focus()
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault()
          first.focus()
        }
      }
    }
    window.addEventListener('keydown', handleKeyDown)
    return () => window.removeEventListener('keydown', handleKeyDown)
  }, [mobileNavOpen])

  const selectPage = (nextPage: PageId) => {
    onNavigate(nextPage)
    if (mobileNavOpen) {
      menuButtonRef.current?.focus()
      setMobileNavOpen(false)
    }
  }

  return (
    <div className="app-shell">
      {mobileNavOpen && (
        <button
          className="nav-scrim"
          aria-label="Close navigation"
          onClick={() => {
            setMobileNavOpen(false)
            menuButtonRef.current?.focus()
          }}
        />
      )}
      <aside
        ref={sidebarRef}
        className={`sidebar${mobileNavOpen ? ' sidebar--open' : ''}`}
        role={mobileNavOpen ? 'dialog' : undefined}
        aria-modal={mobileNavOpen ? true : undefined}
        aria-label="OBD-X workspace"
      >
        <a
          className="brand"
          href="#overview"
          onClick={(event) => {
            event.preventDefault()
            selectPage('Overview')
          }}
        >
          <span className="brand__mark" aria-hidden="true"><Gauge size={18} /></span>
          <span className="brand__copy"><strong>OBD-X</strong><small>Local vehicle monitor</small></span>
        </a>
        <button
          ref={closeButtonRef}
          className="icon-button sidebar__close"
          aria-label="Close navigation"
          onClick={() => {
            setMobileNavOpen(false)
            menuButtonRef.current?.focus()
          }}
        >
          <X size={18} aria-hidden="true" />
        </button>
        <nav id="main-navigation" className="sidebar__nav" aria-label="Main navigation">
          {visibleGroups.map((group) => (
            <div className="nav-group" key={group.label}>
              <p className="nav-group__label">{group.label}</p>
              {group.items.map(({ id, icon: Icon }) => (
                <button
                  key={id}
                  className={`nav-item${page === id ? ' nav-item--active' : ''}`}
                  aria-current={page === id ? 'page' : undefined}
                  onClick={() => selectPage(id)}
                >
                  <Icon size={18} aria-hidden="true" />
                  <span>{id}</span>
                  {id === 'Connect' && isLive(sourceLabel) && <span className="nav-item__live" aria-label="Connected" />}
                </button>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar__source">
          <span className="sidebar__source-label">Data source</span>
          <StatusBadge tone={sourceTone(sourceLabel)} live={isLive(sourceLabel)} dot={!isLive(sourceLabel)}>{sourceLabel}</StatusBadge>
        </div>
      </aside>

      <main className="workspace">
        <header className="topbar">
          <button
            ref={menuButtonRef}
            className="icon-button topbar__menu"
            aria-label="Open navigation"
            aria-controls="main-navigation"
            aria-expanded={mobileNavOpen}
            onClick={() => setMobileNavOpen(true)}
          >
            <Menu size={19} aria-hidden="true" />
          </button>
          <div className="topbar__identity">
            <span className="topbar__product">Vehicle</span>
            <span className="topbar__vehicle">OBD-X EX1</span>
          </div>
          <div className="topbar__actions">
            <div className="segmented-control segmented-control--compact" role="group" aria-label="Vehicle type">
              {(['ICE', 'EV'] as const).map((value) => (
                <button
                  key={value}
                  className={powertrain === value ? 'is-selected' : ''}
                  aria-pressed={powertrain === value}
                  onClick={() => onPowertrainChange(value)}
                >
                  {value}
                </button>
              ))}
            </div>
            <button className="status-button" onClick={() => selectPage('Connect')} aria-label={`Data source: ${sourceLabel}. Open connection settings`}>
              <StatusBadge tone={sourceTone(sourceLabel)} live={isLive(sourceLabel)} dot={!isLive(sourceLabel)}>{sourceLabel}</StatusBadge>
            </button>
            {allowedPages.includes('Safety Centre') && (
              <button
                className="icon-button icon-button--badge"
                aria-label={activeAlerts ? `Open safety alerts, ${activeAlerts} active` : 'Open safety alerts'}
                onClick={() => selectPage('Safety Centre')}
              >
                <Bell size={18} aria-hidden="true" />
                {activeAlerts > 0 && <span className="icon-button__count">{activeAlerts > 9 ? '9+' : activeAlerts}</span>}
              </button>
            )}
          </div>
        </header>
        <div className="page-content">
          <div className="page-heading">
            <div>
              <h1>{copy.title}</h1>
              <p className="page-heading__description">{copy.description}</p>
            </div>
          </div>
          <div key={page} className="page-enter">{children}</div>
        </div>
      </main>
    </div>
  )
}
