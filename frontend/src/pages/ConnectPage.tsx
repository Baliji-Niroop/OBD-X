import { useId, useState } from 'react'
import {
  ArrowRight,
  Cable,
  FileUp,
  History,
  LoaderCircle,
  Network,
  Play,
  PlugZap,
  RefreshCw,
  Unplug,
} from 'lucide-react'
import { IconTile } from '../components/ui/IconTile'
import { StatusBadge, type StatusTone } from '../components/ui/StatusBadge'
import type { SourceConnectionState, SourceRequest, SourceState, Powertrain } from '../types'
import type { LastSource } from '../utils/source'

const SCENARIOS: Record<string, { label: string; description: string }> = {
  normal: { label: 'Normal operation', description: 'All signals in typical ranges.' },
  overheat: { label: 'Overheating', description: 'Coolant or battery temperature climbs over time.' },
  low_voltage: { label: 'Low voltage', description: 'Charging voltage falls to about 11.2 V over half a minute.' },
  rough_idle: { label: 'Rough idle', description: 'Unstable RPM with large fuel-trim swings.' },
  ev_degradation: { label: 'Battery degradation', description: 'Hotter battery and weaker power response.' },
}

const STATE_TONE: Record<SourceConnectionState, StatusTone> = {
  connected: 'positive',
  connecting: 'warning',
  disconnected: 'critical',
  error: 'critical',
  idle: 'neutral',
}

const STATE_TEXT: Record<SourceConnectionState, string> = {
  connected: 'Connected',
  connecting: 'Connecting',
  disconnected: 'Disconnected',
  error: 'Error',
  idle: 'Not connected',
}

type ConnectRequest = Exclude<SourceRequest, { source: 'none' }>

export function ConnectPage({
  source,
  busy,
  scanning,
  switchError,
  faultError,
  powertrain,
  lastSource,
  canOpenReports,
  onPowertrainChange,
  onConnect,
  onDisconnect,
  onFaultChange,
  onRescan,
  onOpenReports,
}: {
  source: SourceState | null
  busy: boolean
  scanning: boolean
  switchError: string
  faultError: string
  powertrain: Powertrain
  lastSource: LastSource | null
  canOpenReports: boolean
  onPowertrainChange: (powertrain: Powertrain) => void
  onConnect: (request: ConnectRequest, label: string, scenario?: string) => void
  onDisconnect: () => void
  onFaultChange: (mode: string) => void
  onRescan: () => void
  onOpenReports: () => void
}) {
  const portGroup = useId()
  const [portChoice, setPortChoice] = useState('')
  const [host, setHost] = useState('')
  const [networkPort, setNetworkPort] = useState('35000')
  const [scenario, setScenario] = useState('normal')
  const [networkError, setNetworkError] = useState('')

  const active = source !== null && source.active !== 'none'
  const obdAvailable = source?.obd.available ?? false
  const ports = source?.obd.ports ?? []
  const scenarios = source?.fault_modes ?? Object.keys(SCENARIOS)
  const simulatorActive = source?.active === 'simulator'

  const connectNetwork = () => {
    const trimmed = host.trim()
    const portNumber = Number(networkPort)
    if (!/^[A-Za-z0-9.-]+$/.test(trimmed)) {
      setNetworkError('Enter the adapter address, for example 192.168.0.10.')
      return
    }
    if (!Number.isInteger(portNumber) || portNumber < 1 || portNumber > 65535) {
      setNetworkError('The port must be a number between 1 and 65535.')
      return
    }
    setNetworkError('')
    onConnect({ source: 'obd', port: `socket://${trimmed}:${portNumber}` }, `OBD-II · ${trimmed}`)
  }

  return (
    <div className="page-stack">
      {switchError && <p className="inline-error" role="alert">{switchError}</p>}

      {active && source && (
        <section className="connection-banner" aria-label="Current connection">
          <IconTile icon={source.active === 'simulator' ? Play : PlugZap} tone={source.state === 'connected' ? 'green' : 'amber'} size="lg" />
          <div className="connection-banner__text">
            <span className="eyebrow">Connected source</span>
            <h2>{source.active === 'simulator' ? 'Built-in simulator' : `OBD-II ${source.obd.selected_port ?? 'adapter'}`}</h2>
            <p>{source.detail}</p>
          </div>
          <StatusBadge tone={STATE_TONE[source.state]} live={source.state === 'connected'} dot={source.state !== 'connected'}>
            {STATE_TEXT[source.state]}
          </StatusBadge>
          <button className="button button--secondary" disabled={busy} onClick={onDisconnect}>
            <Unplug size={16} aria-hidden="true" /> Disconnect
          </button>
        </section>
      )}

      {simulatorActive && source && (
        <section className="panel" aria-label="Simulator scenario">
          <div className="panel__header">
            <div className="panel__heading">
              <p className="eyebrow">Simulator</p>
              <h2>Scenario</h2>
              <p className="panel__description">Applies from the next sample.</p>
            </div>
          </div>
          <div className="panel__body">
            {faultError && <p className="inline-error" role="alert">{faultError}</p>}
            <div className="option-grid">
              {source.fault_modes.map((mode) => (
                <button
                  key={mode}
                  className="option"
                  aria-pressed={source.fault_mode === mode}
                  onClick={() => onFaultChange(mode)}
                >
                  <strong>{SCENARIOS[mode]?.label ?? mode}</strong>
                  <span>{SCENARIOS[mode]?.description ?? 'Simulator scenario'}</span>
                </button>
              ))}
            </div>
          </div>
        </section>
      )}

      <div className="connect-toolbar">
        <div>
          <h2 className="connect-toolbar__title">{active ? 'Switch source' : 'How should OBD-X get readings?'}</h2>
          <p className="connect-toolbar__hint">Nothing is shown on the other pages until a source is connected.</p>
        </div>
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
      </div>

      {lastSource && !active && (
        <button
          className="resume-card"
          disabled={busy || (lastSource.request.source === 'obd' && !obdAvailable)}
          onClick={() => onConnect(lastSource.request, lastSource.label)}
        >
          <IconTile icon={History} tone="blue" />
          <span className="resume-card__text">
            <strong>Reconnect to {lastSource.label}</strong>
            <small>Last source you used on this computer</small>
          </span>
          <ArrowRight size={18} aria-hidden="true" />
        </button>
      )}

      <div className="source-grid">
        <section className="source-card" aria-labelledby="src-port">
          <header>
            <IconTile icon={Cable} tone="blue" size="lg" />
            <div>
              <h3 id="src-port">OBD-II port</h3>
              <p>USB or Bluetooth adapter plugged into the car.</p>
            </div>
            <StatusBadge tone={obdAvailable ? 'positive' : 'muted'}>{obdAvailable ? 'Ready' : 'Unavailable'}</StatusBadge>
          </header>

          {!obdAvailable ? (
            <p className="source-card__note">{source?.obd.reason ?? 'Checking adapter support.'}</p>
          ) : (
            <fieldset className="port-list">
              <legend className="visually-hidden">Adapter port</legend>
              <label className="port-row">
                <input type="radio" name={portGroup} checked={portChoice === ''} onChange={() => setPortChoice('')} />
                <span><strong>Detect automatically</strong><small>Let OBD-X find the adapter.</small></span>
              </label>
              {ports.map((item) => (
                <label className="port-row" key={item.device}>
                  <input type="radio" name={portGroup} checked={portChoice === item.device} onChange={() => setPortChoice(item.device)} />
                  <span><strong>{item.device}</strong><small>{item.description}</small></span>
                </label>
              ))}
              {ports.length === 0 && <p className="source-card__note">No serial adapters found yet. Plug one in and rescan.</p>}
            </fieldset>
          )}

          <div className="source-card__actions">
            <button
              className="button button--primary"
              disabled={busy || !obdAvailable}
              onClick={() => onConnect({ source: 'obd', port: portChoice || null }, portChoice ? `OBD-II · ${portChoice}` : 'OBD-II adapter')}
            >
              {busy ? <LoaderCircle className="spin" size={16} aria-hidden="true" /> : <PlugZap size={16} aria-hidden="true" />}
              {busy ? 'Connecting…' : 'Connect'}
            </button>
            <button className="button button--secondary" disabled={!obdAvailable || scanning} onClick={onRescan}>
              <RefreshCw className={scanning ? 'spin' : ''} size={16} aria-hidden="true" /> Rescan
            </button>
          </div>
          <p className="source-card__fine">Adapter support is implemented but has not been verified on a physical vehicle.</p>
        </section>

        <section className="source-card" aria-labelledby="src-network">
          <header>
            <IconTile icon={Network} tone="violet" size="lg" />
            <div>
              <h3 id="src-network">Network adapter or Raspberry Pi</h3>
              <p>Wi-Fi adapter, or a Pi that forwards the adapter over TCP.</p>
            </div>
            <StatusBadge tone={obdAvailable ? 'positive' : 'muted'}>{obdAvailable ? 'Ready' : 'Unavailable'}</StatusBadge>
          </header>
          <div className="field-row">
            <label className="field">
              <span>Address</span>
              <input
                value={host}
                placeholder="192.168.0.10"
                inputMode="decimal"
                autoComplete="off"
                disabled={!obdAvailable}
                onChange={(event) => setHost(event.target.value)}
              />
            </label>
            <label className="field field--narrow">
              <span>Port</span>
              <input
                value={networkPort}
                inputMode="numeric"
                autoComplete="off"
                disabled={!obdAvailable}
                onChange={(event) => setNetworkPort(event.target.value)}
              />
            </label>
          </div>
          {networkError && <p className="inline-error" role="alert">{networkError}</p>}
          <p className="source-card__note">
            Most Wi-Fi ELM327 adapters use 192.168.0.10 on port 35000. For a Raspberry Pi, forward the adapter with ser2net or socat and enter the Pi&apos;s address.
          </p>
          <div className="source-card__actions">
            <button className="button button--primary" disabled={busy || !obdAvailable || host.trim() === ''} onClick={connectNetwork}>
              {busy ? <LoaderCircle className="spin" size={16} aria-hidden="true" /> : <PlugZap size={16} aria-hidden="true" />}
              {busy ? 'Connecting…' : 'Connect'}
            </button>
          </div>
        </section>

        <section className="source-card" aria-labelledby="src-sim">
          <header>
            <IconTile icon={Play} tone="green" size="lg" />
            <div>
              <h3 id="src-sim">Built-in simulator</h3>
              <p>Synthetic readings with fault scenarios. No hardware needed.</p>
            </div>
            <StatusBadge tone="info">Synthetic</StatusBadge>
          </header>
          <label className="field">
            <span>Scenario</span>
            <select value={scenario} onChange={(event) => setScenario(event.target.value)}>
              {scenarios.map((mode) => (
                <option key={mode} value={mode}>{SCENARIOS[mode]?.label ?? mode}</option>
              ))}
            </select>
          </label>
          <p className="source-card__note">{SCENARIOS[scenario]?.description ?? 'Simulator scenario.'}</p>
          <div className="source-card__actions">
            <button
              className="button button--primary"
              disabled={busy || !source || simulatorActive}
              onClick={() => onConnect({ source: 'simulator' }, 'Simulator', scenario)}
            >
              {busy ? <LoaderCircle className="spin" size={16} aria-hidden="true" /> : <Play size={16} aria-hidden="true" />}
              {simulatorActive ? 'Running' : busy ? 'Starting…' : 'Start simulator'}
            </button>
          </div>
        </section>

        <section className="source-card" aria-labelledby="src-file">
          <header>
            <IconTile icon={FileUp} tone="amber" size="lg" />
            <div>
              <h3 id="src-file">Log file</h3>
              <p>Analyze a saved CSV from Torque, CarScanner or any OBD logger.</p>
            </div>
            <StatusBadge tone="muted">Offline</StatusBadge>
          </header>
          <p className="source-card__note">Runs on this computer. It produces a health report and does not need a live connection.</p>
          <div className="source-card__actions">
            <button className="button button--secondary" disabled={!canOpenReports} onClick={onOpenReports}>
              Open reports <ArrowRight size={16} aria-hidden="true" />
            </button>
          </div>
        </section>
      </div>
    </div>
  )
}
