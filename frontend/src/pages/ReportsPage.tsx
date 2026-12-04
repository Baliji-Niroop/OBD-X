import { useRef, useState, type DragEvent } from 'react'
import { Activity, FileText, Upload, X } from 'lucide-react'
import { ReportView } from '../components/ReportView'
import { EmptyState } from '../components/ui/EmptyState'
import { Panel } from '../components/ui/Panel'
import { analyzeCsv, analyzeCsvPdf, getHealthReportPdf } from '../services/api'
import type { HealthReport, Powertrain } from '../types'
import { saveBlob, timestampSlug } from '../utils/download'
import { formatBytes } from '../utils/telemetry'

const MAX_UPLOAD_BYTES = 10 * 1024 * 1024

type Mode = 'live' | 'csv'

function messageOf(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback
}

export function ReportsPage({
  powertrain,
  liveReport,
  liveError,
}: {
  powertrain: Powertrain
  liveReport: HealthReport | null
  liveError: string
}) {
  const [mode, setMode] = useState<Mode>('live')
  const [file, setFile] = useState<File | null>(null)
  const [csvReport, setCsvReport] = useState<HealthReport | null>(null)
  const [csvBusy, setCsvBusy] = useState(false)
  const [csvError, setCsvError] = useState('')
  const [dragging, setDragging] = useState(false)
  const [pdfBusy, setPdfBusy] = useState(false)
  const [pdfError, setPdfError] = useState('')
  const inputRef = useRef<HTMLInputElement>(null)

  const chooseMode = (next: Mode) => {
    setMode(next)
    setPdfError('')
  }

  const analyze = async (next: File) => {
    setPdfError('')
    setCsvReport(null)
    if (!next.name.toLowerCase().endsWith('.csv')) {
      setFile(null)
      setCsvError('Choose a .csv file exported from your OBD-II logger.')
      return
    }
    if (next.size > MAX_UPLOAD_BYTES) {
      setFile(null)
      setCsvError(`${next.name} is ${formatBytes(next.size)}. The limit is ${formatBytes(MAX_UPLOAD_BYTES)}.`)
      return
    }
    setFile(next)
    setCsvError('')
    setCsvBusy(true)
    try {
      setCsvReport(await analyzeCsv(next))
    } catch (error) {
      setCsvError(messageOf(error, 'Could not analyze this file'))
    } finally {
      setCsvBusy(false)
    }
  }

  const clearUpload = () => {
    setFile(null)
    setCsvReport(null)
    setCsvError('')
    setPdfError('')
    if (inputRef.current) inputRef.current.value = ''
  }

  const onDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault()
    setDragging(false)
    const dropped = event.dataTransfer.files[0]
    if (dropped) void analyze(dropped)
  }

  const downloadPdf = async () => {
    setPdfBusy(true)
    setPdfError('')
    try {
      if (mode === 'live') {
        saveBlob(await getHealthReportPdf(powertrain), `obd-x-report-${timestampSlug()}.pdf`)
      } else if (file) {
        saveBlob(await analyzeCsvPdf(file), `${file.name.replace(/\.csv$/i, '')}-report.pdf`)
      }
    } catch (error) {
      setPdfError(messageOf(error, 'Could not create the PDF'))
    } finally {
      setPdfBusy(false)
    }
  }

  const reportView = (report: HealthReport, waitingTitle: string) => (
    report.available
      ? <ReportView report={report} pdfBusy={pdfBusy} pdfError={pdfError} onDownloadPdf={() => void downloadPdf()} />
      : (
        <Panel title="Health report" eyebrow={`${powertrain} profile`}>
          <EmptyState icon={<Activity size={20} />} title={waitingTitle} description={report.reason} />
        </Panel>
      )
  )

  return (
    <div className="page-stack">
      <div className="report-mode">
        <div className="segmented-control" role="group" aria-label="Report source">
          <button className={mode === 'live' ? 'is-selected' : ''} aria-pressed={mode === 'live'} onClick={() => chooseMode('live')}>
            Live telemetry
          </button>
          <button className={mode === 'csv' ? 'is-selected' : ''} aria-pressed={mode === 'csv'} onClick={() => chooseMode('csv')}>
            Upload CSV
          </button>
        </div>
        <span>
          {mode === 'live'
            ? 'Scores the last ten minutes recorded from the active source. Refreshes every 15 seconds.'
            : 'Scores an OBD-II CSV log with the same rules. The file is analyzed on this computer.'}
        </span>
      </div>

      {mode === 'live' && (
        liveError
          ? <p className="inline-error" role="alert">{liveError}</p>
          : liveReport
            ? reportView(liveReport, 'Waiting for samples')
            : <Panel title="Health report"><EmptyState icon={<Activity size={20} />} title="Building report" description="Waiting for the first samples." /></Panel>
      )}

      {mode === 'csv' && (
        <>
          <div
            className={`upload-zone${dragging ? ' upload-zone--active' : ''}`}
            onDragOver={(event) => { event.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            <Upload size={22} aria-hidden="true" />
            <strong>{file ? file.name : 'Drop an OBD-II CSV here'}</strong>
            <span>
              {file
                ? `${formatBytes(file.size)}${csvBusy ? ' · analyzing…' : ''}`
                : 'or choose a file. .csv up to 10 MB.'}
            </span>
            <div className="upload-zone__actions">
              <button className="button button--secondary" disabled={csvBusy} onClick={() => inputRef.current?.click()}>
                <FileText size={16} aria-hidden="true" /> {file ? 'Choose another file' : 'Choose file'}
              </button>
              {file && (
                <button className="button button--secondary" disabled={csvBusy} onClick={clearUpload} aria-label="Remove uploaded file">
                  <X size={16} aria-hidden="true" /> Clear
                </button>
              )}
            </div>
            <input
              ref={inputRef}
              className="visually-hidden"
              type="file"
              accept=".csv,text/csv"
              tabIndex={-1}
              aria-label="OBD-II CSV file"
              onChange={(event) => {
                const chosen = event.target.files?.[0]
                if (chosen) void analyze(chosen)
                event.target.value = ''
              }}
            />
          </div>
          <div role="status" aria-live="polite">
            {csvBusy && <p className="report-note">Analyzing {file?.name}…</p>}
          </div>
          {csvError && <p className="inline-error" role="alert">{csvError}</p>}
          {csvReport && reportView(csvReport, 'No report for this file')}
        </>
      )}
    </div>
  )
}
