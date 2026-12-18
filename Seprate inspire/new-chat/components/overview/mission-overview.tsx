'use client'

import { ArrowUpRight } from 'lucide-react'
import Link from 'next/link'
import { ProvenanceBadge, StatusPill } from '@/components/shared/badges'
import { DataState } from '@/components/shared/data-state'
import { KeyValue, PageBody, PageHeader, Panel } from '@/components/shared/page'
import { NAV } from '@/components/shell/app-shell'
import { useApiStatus, useFleet, useHealth, useIncidents } from '@/lib/api/hooks'
import type { Spacecraft } from '@/lib/api/types'
import { SUBSYSTEMS } from '@/lib/api/types'
import { useSelectedSpacecraft, withSelection } from '@/lib/use-selected-spacecraft'

const PRINCIPLES = [
  'Analysis proposes; engineers retain authority.',
  'No commands are issued to any spacecraft.',
  'Telemetry is synthetic and labelled as such.',
  'Orbits are simulated or illustrative unless verified.',
  'No confidence probabilities are invented.',
  'Missing information is UNKNOWN, never HEALTHY.',
]

export function MissionOverview() {
  const status = useApiStatus()
  const fleet = useFleet()
  const { selectedId } = useSelectedSpacecraft()

  return (
    <PageBody>
      <PageHeader
        eyebrow="Mission overview"
        title="Fleet intelligence at a glance"
        description="Status of the ORBIT analysis service and every spacecraft it reports. All values come directly from the ORBIT REST API; unavailable data is shown as unavailable."
        actions={
          <Link
            href={withSelection('/fleet', selectedId)}
            className="flex items-center gap-1.5 rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            Open 3D Earth environment
            <ArrowUpRight className="size-4" aria-hidden />
          </Link>
        }
      />

      <div className="grid gap-6 lg:grid-cols-3">
        <Panel title="ORBIT API" className="lg:col-span-1">
          <DataState isLoading={status.isLoading} error={status.error} compact>
            <dl>
              <KeyValue label="Connection" value={<span className="text-healthy">Reachable</span>} />
              <KeyValue label="Service" value={status.data?.service} />
              <KeyValue label="Version" value={status.data?.version} />
              <KeyValue label="Spacecraft reported" value={fleet.data ? fleet.data.length : null} />
            </dl>
          </DataState>
        </Panel>

        <Panel title="Operating principles" className="lg:col-span-2">
          <ul className="grid gap-x-6 gap-y-2 sm:grid-cols-2">
            {PRINCIPLES.map((p) => (
              <li key={p} className="flex gap-2 text-sm leading-relaxed">
                <span aria-hidden className="mt-2 size-1 shrink-0 rounded-full bg-primary" />
                {p}
              </li>
            ))}
          </ul>
        </Panel>
      </div>

      <Panel title="Fleet status" meta={<ProvenanceBadge provenance="synthetic" subject="Telemetry" />}>
        <DataState
          isLoading={fleet.isLoading}
          error={fleet.error}
          isEmpty={fleet.data?.length === 0}
          emptyLabel="The ORBIT API reported no spacecraft."
        >
          <div className="overflow-x-auto">
            <table className="w-full min-w-[720px] text-sm">
              <caption className="sr-only">Spacecraft health and incident counts</caption>
              <thead>
                <tr className="border-b text-left font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
                  <th scope="col" className="py-2 pr-4 font-normal">Spacecraft</th>
                  <th scope="col" className="py-2 pr-4 font-normal">Overall</th>
                  {SUBSYSTEMS.map((s) => (
                    <th key={s} scope="col" className="py-2 pr-4 font-normal">{s}</th>
                  ))}
                  <th scope="col" className="py-2 pr-4 font-normal">Incidents</th>
                  <th scope="col" className="py-2 font-normal"><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                {fleet.data?.map((sc) => <FleetRow key={sc.id} sc={sc} />)}
              </tbody>
            </table>
          </div>
        </DataState>
      </Panel>

      <nav aria-label="Sections" className="grid gap-px overflow-hidden rounded-md border bg-border sm:grid-cols-2 lg:grid-cols-4">
        {NAV.slice(1).map(({ href, label, icon: Icon }) => (
          <Link
            key={href}
            href={withSelection(href, selectedId)}
            className="flex items-center gap-3 bg-card px-4 py-4 text-sm transition-colors hover:bg-accent"
          >
            <Icon className="size-4 text-primary" aria-hidden />
            {label}
          </Link>
        ))}
      </nav>
    </PageBody>
  )
}

function FleetRow({ sc }: { sc: Spacecraft }) {
  const health = useHealth(sc.id)
  const incidents = useIncidents(sc.id)
  const unavailable = <span className="font-mono text-xs text-unknown">n/a</span>
  return (
    <tr className="border-b last:border-0">
      <th scope="row" className="py-2.5 pr-4 text-left font-normal">
        <div className="flex flex-col">
          <span className="font-medium">{sc.name}</span>
          <span className="font-mono text-[11px] text-muted-foreground">{sc.id}</span>
        </div>
      </th>
      <td className="py-2.5 pr-4">
        {health.data ? <StatusPill status={health.data.overall.status} /> : health.error ? unavailable : '…'}
      </td>
      {SUBSYSTEMS.map((k) => (
        <td key={k} className="py-2.5 pr-4">
          {health.data ? <StatusPill status={health.data.subsystems[k].status} /> : health.error ? unavailable : '…'}
        </td>
      ))}
      <td className="py-2.5 pr-4 font-mono">
        {incidents.data ? incidents.data.length : incidents.error ? unavailable : '…'}
      </td>
      <td className="py-2.5 text-right">
        <Link href={withSelection('/spacecraft', sc.id)} className="text-xs text-primary hover:underline">
          Workspace
        </Link>
      </td>
    </tr>
  )
}
