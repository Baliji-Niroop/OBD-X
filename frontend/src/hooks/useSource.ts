import { useCallback, useEffect, useRef, useState } from 'react'
import { getSource, setFaultMode, setSource } from '../services/api'
import type { SourceKind, SourceRequest, SourceState } from '../types'

const POLL_INTERVAL_MS = 3000

function messageOf(error: unknown, fallback: string): string {
  return error instanceof Error ? error.message : fallback
}

export type SourceController = {
  source: SourceState | null
  unreachable: boolean
  busy: boolean
  scanning: boolean
  switchError: string
  faultError: string
  epoch: number
  select: (request: SourceRequest) => Promise<boolean>
  changeFault: (mode: string) => Promise<void>
  rescan: () => Promise<void>
}

export function useSource(): SourceController {
  const [source, setSourceState] = useState<SourceState | null>(null)
  const [unreachable, setUnreachable] = useState(false)
  const [busy, setBusy] = useState(false)
  const [scanning, setScanning] = useState(false)
  const [switchError, setSwitchError] = useState('')
  const [faultError, setFaultError] = useState('')
  const [epoch, setEpoch] = useState(0)
  const activeRef = useRef<SourceKind | null>(null)
  const generation = useRef(0)

  const apply = useCallback((next: SourceState) => {
    if (activeRef.current !== null && activeRef.current !== next.active) {
      setEpoch((value) => value + 1)
    }
    activeRef.current = next.active
    setSourceState(next)
    setUnreachable(false)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    const poll = () => {
      if (document.hidden) return
      const started = generation.current
      getSource(controller.signal).then((next) => {
        if (controller.signal.aborted || started !== generation.current) return
        apply(next)
      }).catch(() => {
        if (controller.signal.aborted || started !== generation.current) return
        setUnreachable(true)
      })
    }
    poll()
    const intervalId = window.setInterval(poll, POLL_INTERVAL_MS)
    document.addEventListener('visibilitychange', poll)
    return () => {
      controller.abort()
      window.clearInterval(intervalId)
      document.removeEventListener('visibilitychange', poll)
    }
  }, [apply])

  const select = useCallback(async (request: SourceRequest): Promise<boolean> => {
    generation.current += 1
    setBusy(true)
    setSwitchError('')
    try {
      apply(await setSource(request))
      return true
    } catch (error) {
      setSwitchError(messageOf(error, 'Could not change the data source'))
      return false
    } finally {
      generation.current += 1
      setBusy(false)
    }
  }, [apply])

  const changeFault = useCallback(async (mode: string) => {
    generation.current += 1
    try {
      await setFaultMode(mode)
      apply(await getSource())
      setFaultError('')
    } catch (error) {
      setFaultError(messageOf(error, 'Could not change the simulator scenario'))
    } finally {
      generation.current += 1
    }
  }, [apply])

  const rescan = useCallback(async () => {
    setScanning(true)
    try {
      apply(await getSource(undefined, true))
    } catch {
      setUnreachable(true)
    } finally {
      setScanning(false)
    }
  }, [apply])

  return { source, unreachable, busy, scanning, switchError, faultError, epoch, select, changeFault, rescan }
}
