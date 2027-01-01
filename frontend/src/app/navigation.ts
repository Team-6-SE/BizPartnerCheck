import {
  Building2Icon,
  HistoryIcon,
  KeyRoundIcon,
  LayoutDashboardIcon,
  type LucideIcon,
  ScrollTextIcon,
  SearchCheckIcon,
  Settings2Icon,
  ShieldIcon,
  UsersIcon,
} from 'lucide-react'

import { ORG_ADMIN_ROLE, PLATFORM_ADMIN_ROLE } from '@/auth/roles'
import type { en } from '@/i18n/en'

export type NavItem = {
  /** Key under nav.items (S9.2). */
  title: keyof typeof en.nav.items
  url: string
  icon: LucideIcon
  /** Only exact match marks the item active (for "/"). */
  end?: boolean
  /** Shown only to users with this Keycloak role (the backend checks it again). */
  role?: string
}

export type NavGroup = {
  /** Key under nav.groups. */
  title: keyof typeof en.nav.groups
  items: NavItem[]
}

/** All screens of the web app (SRS 3.1.1). */
export const navigation: NavGroup[] = [
  {
    title: 'checks',
    items: [
      { title: 'dashboard', url: '/', icon: LayoutDashboardIcon, end: true },
      { title: 'newCheck', url: '/checks/new', icon: SearchCheckIcon },
      { title: 'history', url: '/checks', icon: HistoryIcon, end: true },
    ],
  },
  {
    title: 'partners',
    items: [{ title: 'partners', url: '/partners', icon: Building2Icon }],
  },
  {
    title: 'organization',
    items: [
      { title: 'apiTokens', url: '/settings/api-tokens', icon: KeyRoundIcon, role: ORG_ADMIN_ROLE },
      { title: 'users', url: '/settings/users', icon: UsersIcon, role: ORG_ADMIN_ROLE },
      { title: 'settings', url: '/settings/organization', icon: Settings2Icon },
      { title: 'securityLog', url: '/settings/security-log', icon: ScrollTextIcon, role: ORG_ADMIN_ROLE },
    ],
  },
  {
    title: 'platform',
    items: [{ title: 'organizations', url: '/admin/organizations', icon: ShieldIcon, role: PLATFORM_ADMIN_ROLE }],
  },
]

/** The menu for a user with these roles (groups without visible items are left out). */
export function visibleNavigation(roles: ReadonlySet<string>): NavGroup[] {
  return navigation
    .map((group) => ({ ...group, items: group.items.filter((item) => !item.role || roles.has(item.role)) }))
    .filter((group) => group.items.length > 0)
}

export function isActive(item: NavItem, pathname: string): boolean {
  if (item.end) return pathname === item.url
  return pathname === item.url || pathname.startsWith(`${item.url}/`)
}

/** Group and item for the current URL, used for the breadcrumb. */
export function findNavItem(pathname: string): { group: NavGroup; item: NavItem } | null {
  // "/checks/123" (check result) belongs to History.
  const path = /^\/checks\/(?!new$)[^/]+$/.test(pathname) ? '/checks' : pathname
  for (const group of navigation) {
    for (const item of group.items) {
      if (isActive(item, path)) return { group, item }
    }
  }
  return null
}
