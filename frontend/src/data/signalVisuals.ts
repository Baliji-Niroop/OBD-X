import {
  Activity,
  BatteryCharging,
  CircleGauge,
  Cog,
  Fuel,
  Gauge,
  Thermometer,
  Timer,
  Waves,
  Wind,
  Zap,
  type LucideIcon,
} from 'lucide-react'
import type { Tone } from '../components/ui/IconTile'

const SIGNAL_ICONS: Record<string, { icon: LucideIcon; tone: Tone }> = {
  speed_kph: { icon: Gauge, tone: 'blue' },
  rpm: { icon: Cog, tone: 'violet' },
  coolant_c: { icon: Thermometer, tone: 'red' },
  voltage_v: { icon: Zap, tone: 'amber' },
  stft_pct: { icon: Fuel, tone: 'green' },
  ltft_pct: { icon: Fuel, tone: 'green' },
  load_pct: { icon: Activity, tone: 'violet' },
  throttle_pct: { icon: Timer, tone: 'blue' },
  intake_air_temp_c: { icon: Wind, tone: 'teal' },
  intake_pressure_kpa: { icon: CircleGauge, tone: 'teal' },
  maf_gps: { icon: Waves, tone: 'blue' },
  battery_soc_pct: { icon: BatteryCharging, tone: 'green' },
  battery_temp_c: { icon: Thermometer, tone: 'red' },
  battery_power_kw: { icon: Zap, tone: 'amber' },
}

export function signalVisual(signalId: string): { icon: LucideIcon; tone: Tone } {
  return SIGNAL_ICONS[signalId] ?? { icon: Activity, tone: 'slate' }
}
