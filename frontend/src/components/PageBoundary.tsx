import { Component, type ReactNode } from 'react'
import { TriangleAlert } from 'lucide-react'

export class PageBoundary extends Component<{ children: ReactNode; resetKey: string }, { failed: boolean }> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  componentDidUpdate(previous: { resetKey: string }) {
    if (previous.resetKey !== this.props.resetKey && this.state.failed) {
      this.setState({ failed: false })
    }
  }

  render() {
    if (!this.state.failed) return this.props.children
    return (
      <section className="hero-state" role="alert">
        <span className="hero-state__icon hero-state__icon--red" aria-hidden="true">
          <TriangleAlert size={32} />
        </span>
        <h2>This page could not load</h2>
        <p>OBD-X was probably updated while this tab was open. Reload to continue; your saved data is unaffected.</p>
        <div className="hero-state__actions">
          <button className="button button--primary" onClick={() => window.location.reload()}>Reload page</button>
        </div>
      </section>
    )
  }
}
