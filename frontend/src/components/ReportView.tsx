import { Download, FileDown } from 'lucide-react'
import { signalLabel } from '../data/signals'
import type { AvailableReport } from '../types'
import { formatElapsed, formatTimestamp } from '../utils/telemetry'
import { saveBlob, timestampSlug } from '../utils/download'
import { LiveChart } from './ui/LiveChart'
import { EmptyState } from './ui/EmptyState'
import { Panel } from './ui/Panel'
import { StatusBadge } from './ui/StatusBadge'

function severityTone(severity: string): 'critical' | 'warning' | 'info' {
  return severity === 'critical' ? 'critical' : severity === 'warning' ? 'warning' : 'info'
}

function windowSummary(report: AvailableReport): string {
  const { start, end, samples } = report.window
  if (start && end) return `${samples} samples · ${formatTimestamp(start)} to ${formatTimestamp(end)}`
  return `${samples} rows${report.source_name ? ` · ${report.source_name}` : ''}`
}

export function ReportView({
  report,
  pdfBusy,
  pdfError,
  onDownloadPdf,
}: {
  report: AvailableReport
  pdfBusy: boolean
  pdfError: string
  onDownloadPdf: () => void
}) {
  const systems = Object.entries(report.scores)
  const charts = Object.entries(report.series).filter(([, series]) => series.points.length > 0)

  return (
    <>
      <section className="report-summary">
        <div>
          <span className="eyebrow">Overall condition</span>
          <strong className="report-summary__score">{report.overall.score ?? '–'}<small>/100</small></strong>
          <span>{report.overall.label}</span>
        </div>
        <div className="report-summary__meta">
          <span>{windowSummary(report)}</span>
          {report.synthetic && <StatusBadge tone="info" dot>Simulated or demonstration data, not a real vehicle</StatusBadge>}
        </div>
        <div className="report-summary__actions">
          <button className="button button--primary" disabled={pdfBusy} onClick={onDownloadPdf}>
            <FileDown size={16} aria-hidden="true" /> {pdfBusy ? 'Preparing PDF…' : 'Download PDF'}
          </button>
          <button
            className="button button--secondary"
            onClick={() => saveBlob(new Blob([report.report_text], { type: 'text/plain' }), `obd-x-report-${timestampSlug()}.txt`)}
          >
            <Download size={16} aria-hidden="true" /> Download text
          </button>
        </div>
      </section>
      {pdfError && <p className="inline-error" role="alert">{pdfError}</p>}

      <div className="content-grid">
        <Panel title="System scores" eyebrow="Rule-based screening">
          {systems.length === 0 ? (
            <EmptyState title="No system could be scored" description="The readings do not cover any scored system." />
          ) : (
            <ul className="score-list">
              {systems.map(([system, score]) => (
                <li key={system}>
                  <span>{system}</span>
                  <div className="score-list__bar" role="img" aria-label={`${system} ${score} out of 100`}>
                    <div style={{ width: `${score}%` }} />
                  </div>
                  <strong>{score}</strong>
                </li>
              ))}
            </ul>
          )}
        </Panel>
        <Panel
          title="Findings"
          eyebrow={`${report.findings.length} from the rules`}
          description={report.anomaly_note || undefined}
        >
          {report.findings.length === 0 ? (
            <EmptyState title="No rules triggered" description="This does not prove the vehicle has no faults." />
          ) : (
            <ul className="finding-list">
              {report.findings.map((finding, index) => (
                <li key={`${finding.system}-${index}`}>
                  <div>
                    <StatusBadge tone={severityTone(finding.severity)} dot>{finding.severity}</StatusBadge>
                    <strong>{finding.title}</strong>
                  </div>
                  <span>{finding.system} · {finding.evidence}</span>
                  <p>{finding.explanation}</p>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>

      <Panel title="Sensor charts" eyebrow="Time since start of the log">
        {charts.length === 0 ? (
          <EmptyState title="No readings to chart" description="The report did not include any numeric sensor readings." />
        ) : (
          <div className="chart-grid">
            {charts.map(([id, series]) => (
              <section className="chart-card" key={id} aria-label={`${signalLabel(id)} chart`}>
                <header className="chart-card__header">
                  <h3>{signalLabel(id)}</h3>
                  {series.unit && <span>{series.unit}</span>}
                </header>
                <LiveChart
                  points={series.points.map(([seconds, value]) => ({
                    timestamp: new Date(seconds * 1000).toISOString(),
                    value,
                    label: formatElapsed(seconds),
                  }))}
                  label={signalLabel(id)}
                  unit={series.unit}
                  height={190}
                />
              </section>
            ))}
          </div>
        )}
      </Panel>

      {report.warnings.length > 0 && (
        <Panel title="Data notes" eyebrow="Input quality">
          <ul className="limitation-list">
            {report.warnings.map((warning) => <li key={warning}>{warning}</li>)}
          </ul>
        </Panel>
      )}

      <Panel title="Full report" eyebrow="Plain text">
        <pre className="report-text">{report.report_text}</pre>
      </Panel>
    </>
  )
}
