import type { PageId } from '../types'

export type Role = 'owner' | 'mechanic' | 'fleet'

export const roleLabels: Record<Role, { label: string; description: string }> = {
  owner: {
    label: 'Car owner',
    description: 'Daily condition, safety warnings and journeys. Engineering-only screens are hidden.',
  },
  mechanic: {
    label: 'Mechanic',
    description: 'Diagnostics, engine and battery analytics, live signals and raw history for inspection.',
  },
  fleet: {
    label: 'Fleet operator',
    description: 'Trip records, safety alerts, history and reports across vehicles.',
  },
}

export const rolePages: Record<Role, PageId[]> = {
  owner: ['Connect', 'Overview', 'Live Cockpit', 'Safety Centre', 'Trip Analytics', 'Maintenance', 'Reports', 'Settings'],
  mechanic: [
    'Connect',
    'Overview',
    'Live Cockpit',
    'Diagnostics',
    'Safety Centre',
    'Fuel & Engine',
    'Battery & Energy',
    'Vehicle History',
    'Settings',
  ],
  fleet: [
    'Connect',
    'Overview',
    'Trip Analytics',
    'Safety Centre',
    'Vehicle History',
    'Reports',
    'Maintenance',
    'Settings',
  ],
}

export function isRole(value: string | null): value is Role {
  return value === 'owner' || value === 'mechanic' || value === 'fleet'
}
