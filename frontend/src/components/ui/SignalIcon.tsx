import { signalVisual } from '../../data/signalVisuals'
import { IconTile } from './IconTile'

export function SignalIcon({ signalId, size = 'md' }: { signalId: string; size?: 'sm' | 'md' | 'lg' }) {
  const { icon, tone } = signalVisual(signalId)
  return <IconTile icon={icon} tone={tone} size={size} />
}
