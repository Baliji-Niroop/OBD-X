import { ClipboardList } from 'lucide-react'
import { IconTile } from '../components/ui/IconTile'
import { Panel } from '../components/ui/Panel'
import { StatusBadge } from '../components/ui/StatusBadge'

type ServiceItem = {
  item: string
  typicalInterval: string
  notes: string
}

const ICE_INTERVALS: ServiceItem[] = [
  { item: 'Engine oil & filter', typicalInterval: '5 000 – 10 000 km or 6 months', notes: "Varies with oil type (mineral / synthetic) and driving conditions. Check owner's manual." },
  { item: 'Air filter', typicalInterval: '15 000 – 30 000 km', notes: 'Replace sooner in dusty environments.' },
  { item: 'Spark plugs', typicalInterval: '30 000 – 100 000 km', notes: 'Standard vs iridium/platinum plugs have very different service lives.' },
  { item: 'Coolant flush', typicalInterval: '50 000 – 100 000 km or 2 – 5 years', notes: 'Check coolant concentration and pH annually.' },
  { item: 'Transmission fluid', typicalInterval: '60 000 – 100 000 km', notes: 'Manual and automatic gearboxes differ. Some auto boxes are marketed as "lifetime fill" — this is contested.' },
  { item: 'Brake fluid', typicalInterval: '2 years or as tested', notes: 'Absorbs moisture over time. Test boiling point before trusting it in heavy-braking use.' },
  { item: 'Timing belt / chain', typicalInterval: '60 000 – 160 000 km (belt only)', notes: 'Timing chains are generally replace-on-failure. Belts have a hard interval — missing it can cause engine damage.' },
  { item: 'Fuel filter', typicalInterval: '30 000 – 60 000 km', notes: 'Many modern vehicles use a filter inside the fuel tank; replacement requires tank removal.' },
  { item: 'Cabin air filter', typicalInterval: '15 000 – 25 000 km or 1 year', notes: 'Pollen and activated-carbon types degrade differently.' },
  { item: 'Tyre rotation', typicalInterval: 'Every 8 000 – 12 000 km', notes: 'Promotes even wear across all four tyres.' },
]

export function MaintenancePage() {
  return (
    <div className="page-stack">
      <section className="capability-banner">
        <IconTile icon={ClipboardList} tone="amber" />
        <div>
          <h2>Vehicle-specific schedule not connected</h2>
          <p>
            No service history, parts log or OEM maintenance schedule is linked to this workspace.
            The reference intervals below are generic industry guidelines only — always follow your
            vehicle's owner manual and applicable service bulletins.
          </p>
        </div>
        <StatusBadge tone="muted">Generic reference</StatusBadge>
      </section>

      <Panel
        title="ICE service reference"
        eyebrow="Generic maintenance intervals"
        description="Approximate intervals from industry sources. These are not vehicle-specific recommendations. Consult your owner's manual."
      >
        <div className="table-scroll">
          <table className="data-table" aria-label="Generic ICE service intervals">
            <thead>
              <tr>
                <th scope="col">Service item</th>
                <th scope="col">Typical interval</th>
                <th scope="col">Notes</th>
              </tr>
            </thead>
            <tbody>
              {ICE_INTERVALS.map((row) => (
                <tr key={row.item}>
                  <th scope="row">{row.item}</th>
                  <td className="data-table__value">{row.typicalInterval}</td>
                  <td>{row.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <Panel
        title="Diagnostic signals as indirect indicators"
        eyebrow="What telemetry can suggest — not confirm"
        description="OBD-II parameters cannot directly predict component lifetimes. They can, however, raise questions worth investigating."
      >
        <div className="table-scroll">
          <table className="data-table" aria-label="Signal interpretation for maintenance context">
            <thead>
              <tr>
                <th scope="col">Signal</th>
                <th scope="col">Elevated / anomalous reading may suggest</th>
                <th scope="col">Limitation</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <th scope="row">Coolant temperature</th>
                <td className="data-table__value">Thermostat failure, low coolant, blocked radiator</td>
                <td>Many causes. Requires physical inspection to confirm.</td>
              </tr>
              <tr>
                <th scope="row">Long-term fuel trim (LTFT)</th>
                <td className="data-table__value">Air leak, dirty injectors, failing O₂ sensor, clogged air filter</td>
                <td>LTFT drifts with altitude and fuel quality. &gt; ±10 % warrants investigation.</td>
              </tr>
              <tr>
                <th scope="row">Engine load %</th>
                <td className="data-table__value">Sustained 100 % load may accelerate oil degradation</td>
                <td>Load % alone is not an oil-condition sensor. Use it as context, not evidence.</td>
              </tr>
              <tr>
                <th scope="row">Battery voltage (&lt;11.5 V at idle)</th>
                <td className="data-table__value">Weak 12 V battery, failing alternator</td>
                <td>Voltage drops are transient. Test the battery under load with a dedicated tester.</td>
              </tr>
              <tr>
                <th scope="row">MAF g/s (vs. expected for RPM/load)</th>
                <td className="data-table__value">Dirty or failing MAF sensor, intake restriction</td>
                <td>Expected values are engine-specific. No baseline is built into this application.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  )
}
