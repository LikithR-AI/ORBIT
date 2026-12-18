'use client'

import {
  Activity,
  BrainCircuit,
  FileText,
  Globe2,
  HeartPulse,
  LayoutDashboard,
  Satellite,
  Siren,
} from 'lucide-react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import type { ReactNode } from 'react'
import { useApiStatus, useFleet } from '@/lib/api/hooks'
import { useSelectedSpacecraft, withSelection } from '@/lib/use-selected-spacecraft'
import { cn } from '@/lib/utils'

export const NAV = [
  { href: '/', label: 'Mission Overview', icon: LayoutDashboard },
  { href: '/fleet', label: 'Earth & Fleet', icon: Globe2 },
  { href: '/spacecraft', label: 'Spacecraft Workspace', icon: Satellite },
  { href: '/telemetry', label: 'Telemetry Analysis', icon: Activity },
  { href: '/incidents', label: 'Incident Explorer', icon: Siren },
  { href: '/health', label: 'Spacecraft Health', icon: HeartPulse },
  { href: '/reasoning', label: 'Reasoning & Investigation', icon: BrainCircuit },
  { href: '/reports', label: 'Engineering Reports', icon: FileText },
] as const

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="flex h-dvh flex-col overflow-hidden bg-background">
      <TopBar />
      <div className="flex min-h-0 flex-1">
        <SideNav />
        <main id="main" className="relative min-h-0 min-w-0 flex-1 overflow-y-auto">
          {children}
        </main>
      </div>
    </div>
  )
}

function SideNav() {
  const pathname = usePathname()
  const { selectedId } = useSelectedSpacecraft()
  return (
    <nav aria-label="Primary" className="hidden w-60 shrink-0 flex-col border-r bg-sidebar lg:flex">
      <ul className="flex flex-col gap-0.5 p-3">
        {NAV.map(({ href, label, icon: Icon }) => {
          const active = href === '/' ? pathname === '/' : pathname.startsWith(href)
          return (
            <li key={href}>
              <Link
                href={withSelection(href, selectedId)}
                aria-current={active ? 'page' : undefined}
                className={cn(
                  'flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors',
                  active
                    ? 'bg-sidebar-accent text-foreground'
                    : 'text-muted-foreground hover:bg-sidebar-accent/60 hover:text-foreground',
                )}
              >
                <Icon className={cn('size-4', active && 'text-primary')} aria-hidden />
                {label}
              </Link>
            </li>
          )
        })}
      </ul>
      <div className="mt-auto flex flex-col gap-2 border-t p-4 text-xs leading-relaxed text-muted-foreground">
        <p className="font-mono uppercase tracking-[0.16em] text-degraded">Synthetic telemetry</p>
        <p>
          ORBIT analyses synthetic data. Orbits shown are illustrative. Analysis proposes; engineers retain authority.
          No commands are issued to any spacecraft.
        </p>
      </div>
    </nav>
  )
}

function TopBar() {
  const pathname = usePathname()
  const { selectedId, setSelectedId } = useSelectedSpacecraft()
  const fleet = useFleet()
  const status = useApiStatus()

  const apiState = status.data ? 'online' : status.error ? status.error.kind : 'checking'
  const apiLabel =
    apiState === 'online'
      ? `API online${status.data?.version ? ` · v${status.data.version}` : ''}`
      : apiState === 'not_configured'
        ? 'API not configured'
        : apiState === 'checking'
          ? 'Checking API'
          : 'API unavailable'

  return (
    <header className="flex shrink-0 flex-col border-b bg-sidebar">
      <div className="flex h-14 items-center gap-4 px-4">
        <a href="#main" className="sr-only focus:not-sr-only">
          Skip to content
        </a>
        <Link href={withSelection('/', selectedId)} className="flex items-baseline gap-2">
          <span className="font-mono text-sm font-semibold tracking-[0.3em]">ORBIT</span>
          <span className="font-mono text-[11px] text-muted-foreground">V2</span>
        </Link>
        <span className="hidden text-xs text-muted-foreground xl:inline">
          Operational Reasoning and Behaviour Intelligence for Spacecraft Telemetry
        </span>

        <div className="ml-auto flex items-center gap-3">
          <label className="flex items-center gap-2 text-xs text-muted-foreground">
            <span className="hidden sm:inline">Spacecraft</span>
            <select
              value={selectedId ?? ''}
              onChange={(e) => setSelectedId(e.target.value || null)}
              disabled={!fleet.data?.length}
              className="h-8 max-w-44 rounded-md border bg-background px-2 font-mono text-xs text-foreground disabled:opacity-60"
            >
              <option value="">{fleet.data?.length ? 'Fleet (none selected)' : 'No fleet data'}</option>
              {fleet.data?.map((sc) => (
                <option key={sc.id} value={sc.id}>
                  {sc.name}
                </option>
              ))}
            </select>
          </label>
          <span
            role="status"
            className="flex items-center gap-2 rounded-md border px-2 py-1 font-mono text-[11px] text-muted-foreground"
          >
            <span
              aria-hidden
              className={cn(
                'size-1.5 rounded-full',
                apiState === 'online' ? 'bg-healthy' : apiState === 'checking' ? 'bg-unknown' : 'bg-critical',
              )}
            />
            {apiLabel}
          </span>
        </div>
      </div>
      <nav aria-label="Sections" className="flex gap-1 overflow-x-auto border-t px-2 py-1.5 lg:hidden">
        {NAV.map(({ href, label }) => {
          const active = href === '/' ? pathname === '/' : pathname.startsWith(href)
          return (
            <Link
              key={href}
              href={withSelection(href, selectedId)}
              aria-current={active ? 'page' : undefined}
              className={cn(
                'whitespace-nowrap rounded-md px-2.5 py-1 text-xs',
                active ? 'bg-sidebar-accent text-foreground' : 'text-muted-foreground',
              )}
            >
              {label}
            </Link>
          )
        })}
      </nav>
    </header>
  )
}
