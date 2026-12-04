import { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { LoaderCircle } from 'lucide-react'
import './App.css'
import { AppShell } from './components/AppShell'
import { NoSource, ServiceOffline, ServiceStarting } from './components/NoSource'
import { ObdEvNotice } from './components/ObdEvNotice'
import { PageBoundary } from './components/PageBoundary'
import { useSource } from './hooks/useSource'
import {
  getAlerts,
  getHealthReport,
  getTrips,
  patchJson,
  postJson,
  telemetrySocketUrl,
} from './services/api'
import { isRole, rolePages, type Role } from './data/roles'
import type { HealthReport, PageId, Powertrain, SafetyAlert, TelemetryRecord, TelemetrySample, TripRecord } from './types'
import {
  hasSource,
  isSimulated,
  readLastSource,
  saveLastSource,
  sourceLabel as describeSource,
  type LastSource,
  type SocketStatus,
} from './utils/source'
import { mergeTelemetrySample } from './utils/telemetry'

const ConnectPage = lazy(() => import('./pages/ConnectPage').then((module) => ({ default: module.ConnectPage })))
const OverviewPage = lazy(() => import('./pages/OverviewPage').then((module) => ({ default: module.OverviewPage })))
const CockpitPage = lazy(() => import('./pages/CockpitPage').then((module) => ({ default: module.CockpitPage })))
const DiagnosticsPage = lazy(() => import('./pages/DiagnosticsPage').then((module) => ({ default: module.DiagnosticsPage })))
const AnalyticsPage = lazy(() => import('./pages/AnalyticsPage').then((module) => ({ default: module.AnalyticsPage })))
const SafetyPage = lazy(() => import('./pages/SafetyPage').then((module) => ({ default: module.SafetyPage })))
const TripAnalyticsPage = lazy(() => import('./pages/TripAnalyticsPage').then((module) => ({ default: module.TripAnalyticsPage })))
const VehicleHistoryPage = lazy(() => import('./pages/VehicleHistoryPage').then((module) => ({ default: module.VehicleHistoryPage })))
const ReportsPage = lazy(() => import('./pages/ReportsPage').then((module) => ({ default: module.ReportsPage })))
const SettingsPage = lazy(() => import('./pages/SettingsPage').then((module) => ({ default: module.SettingsPage })))
const MaintenancePage = lazy(() => import('./pages/UtilityPages').then((module) => ({ default: module.MaintenancePage })))

const RETRY_INTERVAL_MS = 5000
const REPORT_INTERVAL_MS = 15000
const ALERT_INTERVAL_MS = 8000
const MAX_RECONNECT_DELAY_MS = 10000
const LIVE_PAGES: PageId[] = ['Overview', 'Live Cockpit', 'Diagnostics', 'Fuel & Engine', 'Battery & Energy']
const OBD_COMBUSTION_PAGES: PageId[] = ['Overview', 'Live Cockpit', 'Diagnostics', 'Battery & Energy']
const OFFLINE_SAFE_PAGES: PageId[] = ['Maintenance', 'Settings']
const LIVE_CONTEXT: Partial<Record<PageId, string>> = {
  Overview: 'Vehicle status and live readings',
  'Live Cockpit': 'Live gauges',
  Diagnostics: 'Signal coverage',
  'Fuel & Engine': 'Engine analytics',
  'Battery & Energy': 'Battery analytics',
}

function getErrorMessage(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback
}

function readStoredRole(): Role {
  const stored = window.localStorage.getItem('obdx.role')
  return isRole(stored) ? stored : 'owner'
}

function PageFallback() {
  return (
    <div className="page-loading" role="status">
      <LoaderCircle className="spin" size={18} aria-hidden="true" /> Loading
    </div>
  )
}

function App() {
  const [page, setPage] = useState<PageId>('Connect')
  const [role, setRole] = useState<Role>(readStoredRole)
  const [powertrain, setPowertrain] = useState<Powertrain>(() => (
    window.localStorage.getItem('obdx.powertrain') === 'EV' ? 'EV' : 'ICE'
  ))
  const { source, unreachable, busy, scanning, switchError, faultError, epoch, select, changeFault, rescan } = useSource()
  const [report, setReport] = useState<HealthReport | null>(null)
  const [reportError, setReportError] = useState('')
  const [telemetry, setTelemetry] = useState<TelemetryRecord[]>([])
  const [history, setHistory] = useState<TelemetrySample[]>([])
  const [socketStatus, setSocketStatus] = useState<SocketStatus>('connecting')
  const [telemetryError, setTelemetryError] = useState('')
  const [alerts, setAlerts] = useState<SafetyAlert[]>([])
  const [alertsLoaded, setAlertsLoaded] = useState(false)
  const [alertError, setAlertError] = useState('')
  const [busyAlertId, setBusyAlertId] = useState<number | null>(null)
  const [trips, setTrips] = useState<TripRecord[]>([])
  const [tripsLoaded, setTripsLoaded] = useState(false)
  const [tripId, setTripId] = useState<string | null>(null)
  const [tripError, setTripError] = useState('')
  const [tripBusy, setTripBusy] = useState(false)
  const [lastSource, setLastSource] = useState(readLastSource)
  const acknowledgedAlertIds = useRef(new Set<number>())
  const landed = useRef(false)

  const connected = hasSource(source)
  const obdWithEv = source?.active === 'obd' && powertrain === 'EV'
  const label = describeSource(source, unreachable, socketStatus)
  const allowedPages = rolePages[role]
  const needsTrips = page === 'Overview' || page === 'Trip Analytics'
  const needsReport = page === 'Overview' || page === 'Reports'

  useEffect(() => {
    if (!source || landed.current) return
    landed.current = true
    if (source.active !== 'none') setPage('Overview')
  }, [source])

  useEffect(() => {
    acknowledgedAlertIds.current = new Set()
    setHistory([])
    setTelemetry([])
    setAlerts([])
    setAlertsLoaded(false)
    setAlertError('')
    setTrips([])
    setTripsLoaded(false)
    setTripId(null)
    setTripError('')
    setTelemetryError('')
    setReport(null)
    setReportError('')
  }, [epoch])

  const loadTrips = useCallback(async (signal?: AbortSignal): Promise<boolean> => {
    try {
      const savedTrips = await getTrips(signal)
      if (signal?.aborted) return false
      setTrips(savedTrips)
      setTripId(savedTrips.find((trip) => trip.status === 'ACTIVE')?.id ?? null)
      setTripsLoaded(true)
      setTripError('')
      return true
    } catch (error) {
      if (signal?.aborted) return false
      setTripsLoaded(false)
      setTripError(getErrorMessage(error, 'Could not load trip history'))
      return false
    }
  }, [])

  useEffect(() => {
    if (!needsTrips || unreachable) return
    const controller = new AbortController()
    let retryId: number | undefined
    const load = async () => {
      const loaded = await loadTrips(controller.signal)
      if (!loaded && !controller.signal.aborted) {
        retryId = window.setTimeout(() => void load(), RETRY_INTERVAL_MS)
      }
    }
    void load()
    return () => {
      controller.abort()
      window.clearTimeout(retryId)
    }
  }, [loadTrips, epoch, needsTrips, unreachable])

  useEffect(() => {
    if (unreachable) return
    const controller = new AbortController()
    const loadAlertState = () => {
      if (document.hidden) return
      getAlerts(controller.signal).then((items) => {
        setAlerts(items.map((alert) => (
          acknowledgedAlertIds.current.has(alert.id) ? { ...alert, acknowledged: true } : alert
        )))
        setAlertsLoaded(true)
        setAlertError('')
      }).catch((error: unknown) => {
        if (controller.signal.aborted) return
        setAlertsLoaded(false)
        setAlertError(getErrorMessage(error, 'Could not load alerts'))
      })
    }

    loadAlertState()
    const intervalId = window.setInterval(loadAlertState, ALERT_INTERVAL_MS)
    return () => {
      controller.abort()
      window.clearInterval(intervalId)
    }
  }, [epoch, unreachable])

  useEffect(() => {
    setTelemetry([])
    setHistory([])
    if (!connected || obdWithEv) {
      setSocketStatus('connecting')
      return
    }

    let active = true
    let socket: WebSocket | null = null
    let retryId: number | undefined
    let attempt = 0

    const connect = () => {
      setSocketStatus('connecting')
      const next = new WebSocket(telemetrySocketUrl(powertrain))
      socket = next
      next.onopen = () => {
        if (!active) return
        attempt = 0
        setSocketStatus('connected')
        setTelemetryError('')
      }
      next.onmessage = (event) => {
        if (!active) return
        try {
          const records = JSON.parse(event.data) as TelemetryRecord[]
          if (!Array.isArray(records)) throw new Error('Telemetry response was not a record list')
          setTelemetryError('')
          setTelemetry(records)
          setHistory((current) => mergeTelemetrySample(current, records, powertrain))
        } catch (error) {
          setTelemetryError(getErrorMessage(error, 'Could not read telemetry message'))
        }
      }
      next.onerror = () => {
        if (!active) return
        setTelemetryError('Live readings are not reaching the dashboard. Retrying.')
      }
      next.onclose = () => {
        if (!active) return
        setSocketStatus('disconnected')
        const delay = Math.min(1000 * 2 ** attempt, MAX_RECONNECT_DELAY_MS)
        attempt += 1
        retryId = window.setTimeout(connect, delay)
      }
    }

    connect()
    return () => {
      active = false
      window.clearTimeout(retryId)
      socket?.close()
    }
  }, [powertrain, epoch, obdWithEv, connected])

  useEffect(() => {
    if (!needsReport || unreachable) return
    const controller = new AbortController()
    const load = () => {
      if (document.hidden) return
      getHealthReport(powertrain, controller.signal).then((next) => {
        setReport(next)
        setReportError('')
      }).catch((error: unknown) => {
        if (controller.signal.aborted) return
        setReportError(getErrorMessage(error, 'Could not load the health report'))
      })
    }
    load()
    const intervalId = window.setInterval(load, REPORT_INTERVAL_MS)
    return () => {
      controller.abort()
      window.clearInterval(intervalId)
    }
  }, [powertrain, epoch, needsReport, unreachable])

  const changePowertrain = (next: Powertrain) => {
    setPowertrain(next)
    window.localStorage.setItem('obdx.powertrain', next)
  }

  const changeRole = (nextRole: Role) => {
    setRole(nextRole)
    window.localStorage.setItem('obdx.role', nextRole)
    if (!rolePages[nextRole].includes(page)) setPage('Overview')
  }

  const navigate = (nextPage: PageId) => {
    if (allowedPages.includes(nextPage)) setPage(nextPage)
  }

  const connect = async (
    request: LastSource['request'],
    sourceName: string,
    scenario?: string,
  ) => {
    if (!(await select(request))) return
    if (request.source === 'simulator' && scenario) await changeFault(scenario)
    const remembered = { request, label: sourceName }
    saveLastSource(remembered)
    setLastSource(remembered)
    setPage('Overview')
  }

  const resetPreferences = () => {
    Object.keys(window.localStorage)
      .filter((key) => key.startsWith('obdx.'))
      .forEach((key) => window.localStorage.removeItem(key))
    window.location.reload()
  }

  const acknowledgeAlert = async (alertId: number) => {
    setBusyAlertId(alertId)
    try {
      await patchJson(`/api/v1/alerts/${alertId}/acknowledge`)
      acknowledgedAlertIds.current.add(alertId)
      setAlerts((current) => current.map((alert) =>
        alert.id === alertId ? { ...alert, acknowledged: true } : alert,
      ))
      setAlertError('')
    } catch (error) {
      setAlertError(getErrorMessage(error, 'Could not acknowledge alert'))
    } finally {
      setBusyAlertId(null)
    }
  }

  const startTrip = async () => {
    setTripBusy(true)
    try {
      const trip = await postJson<TripRecord>('/api/v1/trips', {
        vehicle_id: 'demo-vehicle',
        powertrain,
      })
      setTripId(trip.id)
      setTrips((current) => [trip, ...current.filter((item) => item.id !== trip.id)])
      setTripsLoaded(true)
      setTripError('')
      await loadTrips()
    } catch (error) {
      setTripError(getErrorMessage(error, 'Could not start trip'))
    } finally {
      setTripBusy(false)
    }
  }

  const endTrip = async () => {
    if (!tripId) return
    setTripBusy(true)
    try {
      await postJson(`/api/v1/trips/${tripId}/end`)
      setTripId(null)
      setTripError('')
      await loadTrips()
    } catch (error) {
      setTripError(getErrorMessage(error, 'Could not end trip'))
    } finally {
      setTripBusy(false)
    }
  }

  const content = (() => {
    const needsService = !OFFLINE_SAFE_PAGES.includes(page)
    if (needsService && unreachable && !source) return <ServiceOffline onRetry={() => void rescan()} />
    if (needsService && !source) return <ServiceStarting />
    if (LIVE_PAGES.includes(page) && !connected) {
      return (
        <NoSource
          context={LIVE_CONTEXT[page] ?? 'Live readings'}
          busy={busy}
          onConnect={() => setPage('Connect')}
          onSimulator={() => void connect({ source: 'simulator' }, 'Simulator')}
        />
      )
    }
    if (obdWithEv && OBD_COMBUSTION_PAGES.includes(page)) {
      return <ObdEvNotice onUseCombustion={() => changePowertrain('ICE')} />
    }
    switch (page) {
      case 'Connect':
        return (
          <ConnectPage
            source={source}
            busy={busy}
            scanning={scanning}
            switchError={switchError}
            faultError={faultError}
            powertrain={powertrain}
            lastSource={lastSource}
            canOpenReports={allowedPages.includes('Reports')}
            onPowertrainChange={changePowertrain}
            onConnect={(request, name, scenario) => void connect(request, name, scenario)}
            onDisconnect={() => void select({ source: 'none' })}
            onFaultChange={(mode) => void changeFault(mode)}
            onRescan={() => void rescan()}
            onOpenReports={() => navigate('Reports')}
          />
        )
      case 'Overview':
        return (
          <OverviewPage
            powertrain={powertrain}
            sourceLabel={label}
            telemetry={telemetry}
            history={history}
            alerts={alerts}
            alertsLoaded={alertsLoaded}
            alertError={alertError}
            trips={trips}
            tripsLoaded={tripsLoaded}
            tripsError={tripError}
            canOpenTripAnalytics={allowedPages.includes('Trip Analytics')}
            report={report}
            onNavigate={navigate}
          />
        )
      case 'Live Cockpit':
        return <CockpitPage powertrain={powertrain} telemetry={telemetry} history={history} sourceLabel={label} />
      case 'Diagnostics':
        return <DiagnosticsPage powertrain={powertrain} telemetry={telemetry} />
      case 'Safety Centre':
        return (
          <SafetyPage
            alerts={alerts}
            loaded={alertsLoaded}
            error={alertError}
            busyAlertId={busyAlertId}
            onAcknowledge={(alertId) => void acknowledgeAlert(alertId)}
          />
        )
      case 'Trip Analytics':
        return (
          <TripAnalyticsPage
            trips={trips}
            tripsLoaded={tripsLoaded}
            tripId={tripId}
            powertrain={powertrain}
            simulated={isSimulated(source)}
            connected={connected}
            busy={tripBusy}
            error={tripError}
            onStart={() => void startTrip()}
            onEnd={() => void endTrip()}
          />
        )
      case 'Fuel & Engine':
        return <AnalyticsPage kind="engine" powertrain={powertrain} telemetry={telemetry} history={history} onPowertrainChange={changePowertrain} />
      case 'Battery & Energy':
        return <AnalyticsPage kind="battery" powertrain={powertrain} telemetry={telemetry} history={history} onPowertrainChange={changePowertrain} />
      case 'Maintenance':
        return <MaintenancePage />
      case 'Vehicle History':
        return <VehicleHistoryPage powertrain={powertrain} />
      case 'Reports':
        return <ReportsPage powertrain={powertrain} liveReport={report} liveError={reportError} />
      case 'Settings':
        return (
          <SettingsPage
            role={role}
            onRoleChange={changeRole}
            powertrain={powertrain}
            onPowertrainChange={changePowertrain}
            source={source}
            sourceLabel={label}
            onOpenConnect={() => navigate('Connect')}
            onResetPreferences={resetPreferences}
          />
        )
    }
  })()

  return (
    <AppShell
      page={page}
      allowedPages={allowedPages}
      powertrain={powertrain}
      sourceLabel={label}
      activeAlerts={alerts.filter((alert) => !alert.acknowledged).length}
      onNavigate={navigate}
      onPowertrainChange={changePowertrain}
    >
      {connected && telemetryError && (
        <p className="inline-error" role="status">{telemetryError}</p>
      )}
      {unreachable && source && (
        <p className="inline-error" role="status">Lost contact with the OBD-X service. Retrying automatically.</p>
      )}
      <PageBoundary resetKey={page}>
        <Suspense fallback={<PageFallback />}>{content}</Suspense>
      </PageBoundary>
    </AppShell>
  )
}

export default App
