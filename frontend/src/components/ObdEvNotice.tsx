import { Cable } from 'lucide-react'
import { EmptyState } from './ui/EmptyState'
import { Panel } from './ui/Panel'

export function ObdEvNotice({ onUseCombustion }: { onUseCombustion: () => void }) {
  return (
    <div className="page-stack">
      <Panel title="Electric view with an OBD-II adapter" eyebrow="Powertrain">
        <EmptyState
          icon={<Cable size={20} />}
          title="OBD-II adapters report combustion data here"
          description="Battery state of charge, battery temperature and battery power need a CAN or battery-management connection, which is planned. Switch to the combustion view to see the adapter's readings."
          action={<button className="button button--primary" onClick={onUseCombustion}>Use combustion view</button>}
        />
      </Panel>
    </div>
  )
}
