import type { LucideIcon } from 'lucide-react'

export type Tone = 'blue' | 'green' | 'amber' | 'red' | 'violet' | 'teal' | 'slate'

export function IconTile({
  icon: Icon,
  tone = 'slate',
  size = 'md',
}: {
  icon: LucideIcon
  tone?: Tone
  size?: 'sm' | 'md' | 'lg'
}) {
  const iconSize = size === 'lg' ? 26 : size === 'sm' ? 15 : 18
  return (
    <span className={`icon-tile icon-tile--${size} icon-tile--${tone}`} aria-hidden="true">
      <Icon size={iconSize} />
    </span>
  )
}
