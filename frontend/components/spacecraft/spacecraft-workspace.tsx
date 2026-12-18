'use client'

import Link from 'next/link'
import { ProvenanceBadge, SeverityBadge, StatusPill } from '@/components/shared/badges'
import { DataState } from '@/components/shared/data-state'
import { KeyValue, Panel } from '@/components/shared/page'
import { useChannels, useFleet, useHealth, useIncidents, useReasoning } from '@/lib/api/hooks'
import { SUBSYSTEMS } from '@/lib/api/types'
import { toGlobeSpacecraft } from '@/lib/orbit/geometry'
import { withSelection } from '@/lib/use-selected-spacecraft'

export function SpacecraftWorkspace({ spacecraftId }: { spacecraftId: string }) {
  const fleet = useFleet()
  const sc = fleet.data?.find((s) => s.id === spacecraftId) ?? null
  const health = useHealth(spacecraftId)
  const channels = useChannels(spacecraftId)
  const incidents = useIncidents(spacecraftId)
  const reasoning = useReasoning(spacecraftId)
  const orbit = sc ? toGlobeSpacecraft(sc) : null
  const link = (href: string, label: string) => (
    <Link href={withSelection(href, spacecraftId)} className="text-xs text-primary hover:underline">
      {label}
    </Link>
  )

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <Panel title="Identification">
        <DataState isLoading={fleet.isLoading} error={fleet.error} isEmpty={!sc} emptyLabel="Spacecraft not found in fleet." compact>
          {sc && orbit ? (
            <>
              <dl>
                <KeyValue label="Name" value={sc.name} mono={false} />
                <KeyValue label="ID" value={sc.id} />
                <KeyValue label="Mission" value={sc.mission} mono={false} />
                <KeyValue label="Description" value={sc.description} mono={false} />
                <KeyValue label="Altitude" value={`${orbit.elements.altitudeKm.toLocaleString()} km`} />
                <KeyValue label="Inclination" value={`${orbit.elements.inclinationDeg.toFixed(1)}°`} />
              </dl>
              <div className="mt-3 flex flex-wrap gap-1.5">
                <ProvenanceBadge subject="Telemetry" provenance={sc.provenance} />
                <ProvenanceBadge subject="Orbit" provenance={orbit.orbitProvenance} />
              </div>
              <div className="mt-3">{link('/fleet', 'View on 3D globe')}</div>
            </>
          ) : null}
        </DataState>
      </Panel>

      <Panel title="Subsystem health" meta={link('/health', 'Details')}>
        <DataState isLoading={health.isLoading} error={health.error} compact>
          {health.data ? (
            <dl>
              <KeyValue label="Overall" value={<StatusPill status={health.data.overall.status} />} />
              {SUBSYSTEMS.map((k) => (
                <KeyValue key={k} label={k} value={<StatusPill status={health.data!.subsystems[k].status} />} />
              ))}
            </dl>
          ) : null}
        </DataState>
      </Panel>

      <Panel title="Analysis summary">
        <dl>
          <KeyValue
            label="Telemetry channels"
            value={channels.data?.length ?? (channels.error ? 'unavailable' : '…')}
          />
          <KeyValue
            label="Incidents"
            value={incidents.data?.length ?? (incidents.error ? 'unavailable' : '…')}
          />
          <KeyValue
            label="Reasoning patterns"
            value={reasoning.data?.patterns.length ?? (reasoning.error ? 'unavailable' : '…')}
          />
          <KeyValue label="Evidence strength" value={reasoning.data?.evidenceStrength ?? null} />
        </dl>
        <div className="mt-3 flex flex-wrap gap-4">
          {link('/telemetry', 'Telemetry')}
          {link('/reasoning', 'Reasoning')}
          {link('/reports', 'Reports')}
        </div>
      </Panel>

      <Panel title="Recent incidents" className="lg:col-span-3" meta={link('/incidents', 'Explore all')}>
        <DataState
          isLoading={incidents.isLoading}
          error={incidents.error}
          isEmpty={incidents.data?.length === 0}
          emptyLabel="No incidents reported."
          compact
        >
          <ul className="flex flex-col divide-y">
            {incidents.data?.slice(0, 5).map((i) => (
              <li key={i.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <span className="text-sm">{i.title ?? i.id}</span>
                <span className="flex items-center gap-3">
                  <span className="font-mono text-[11px] text-muted-foreground">
                    [{i.startIndex} – {i.endIndex}] · {i.subsystems.join(', ') || 'subsystem n/a'}
                  </span>
                  <SeverityBadge severity={i.severity} />
                </span>
              </li>
            ))}
          </ul>
        </DataState>
      </Panel>
    </div>
  )
}
