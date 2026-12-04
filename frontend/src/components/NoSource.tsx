import { LoaderCircle, Play, ServerOff, Unplug } from 'lucide-react'

export function NoSource({
  context,
  busy,
  onConnect,
  onSimulator,
}: {
  context: string
  busy: boolean
  onConnect: () => void
  onSimulator: () => void
}) {
  return (
    <section className="hero-state" aria-labelledby="no-source-title">
      <span className="hero-state__icon hero-state__icon--float" aria-hidden="true">
        <Unplug size={34} />
      </span>
      <h2 id="no-source-title">No data source connected</h2>
      <p>{context} appear here once a vehicle or the simulator is connected.</p>
      <ol className="hero-state__steps">
        <li><span>1</span>Plug the OBD-II adapter into the port under the dashboard.</li>
        <li><span>2</span>Turn the ignition on.</li>
        <li><span>3</span>Pick the adapter on the Connect page.</li>
      </ol>
      <div className="hero-state__actions">
        <button className="button button--primary" onClick={onConnect}>
          <Unplug size={16} aria-hidden="true" /> Connect a source
        </button>
        <button className="button button--secondary" disabled={busy} onClick={onSimulator}>
          {busy ? <LoaderCircle className="spin" size={16} aria-hidden="true" /> : <Play size={16} aria-hidden="true" />}
          Try the simulator
        </button>
      </div>
    </section>
  )
}

export function ServiceOffline({ onRetry }: { onRetry: () => void }) {
  return (
    <section className="hero-state" aria-labelledby="offline-title">
      <span className="hero-state__icon hero-state__icon--red" aria-hidden="true">
        <ServerOff size={34} />
      </span>
      <h2 id="offline-title">OBD-X service is not running</h2>
      <p>The dashboard cannot reach the local service. Start it with Run_Dashboard.bat; this page reconnects on its own.</p>
      <div className="hero-state__actions">
        <button className="button button--secondary" onClick={onRetry}>Retry now</button>
      </div>
    </section>
  )
}

export function ServiceStarting() {
  return (
    <section className="hero-state" aria-live="polite">
      <span className="hero-state__icon" aria-hidden="true">
        <LoaderCircle className="spin" size={32} />
      </span>
      <h2>Starting OBD-X</h2>
      <p>Reaching the local service.</p>
    </section>
  )
}
