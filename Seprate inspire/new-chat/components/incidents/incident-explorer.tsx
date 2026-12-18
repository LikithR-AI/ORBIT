'use client'

import { useState } from 'react'
import { SeverityBadge } from '@/components/shared/badges'
import { DataState } from '@/components/shared/data-state'
import { KeyValue, Panel } from '@/components/shared/page'
import { useIncidents } from '@/lib/api/hooks'
import type { Incident } from '@/lib/api/types'
import { cn } from '@/lib/utils'

const SEVERITY_BAR: Record<string, string> = {
  CRITICAL: 'bg-critical',
  HIGH: 'bg-critical',
  MEDIUM: 'bg-degraded',
  MODERATE: 'bg-degraded',
  LOW: 'bg-primary',
}

export function IncidentExplorer({ spacecraftId }: { spacecraftId: string }) {
  const incidents = useIncidents(spacecraftId)
  const [picked, setPicked] = useState<string | null>(null)
  const list = [...(incidents.data ?? [])].sort((a, b) => a.startIndex - b.startIndex)
  const active = list.find((i) => i.id === picked) ?? list[0] ?? null

  return (
    <div className="flex flex-col gap-6">
      <p className="rounded-md border border-degraded/40 px-3 py-2 text-sm leading-relaxed text-muted-foreground">
        <span className="font-medium text-degraded">Correlation is not causation.</span> Incidents group anomalies
        that co-occur across channels. Correlation reasons explain the grouping; they do not establish a physical cause.
      </p>
      <DataState
        isLoading={incidents.isLoading}
        error={incidents.error}
        isEmpty={list.length === 0}
        emptyLabel="No incidents reported for this spacecraft."
      >
        <Panel title="Incident timeline" meta={<span className="font-mono text-[11px] text-muted-foreground">sample index</span>}>
          <Timeline incidents={list} activeId={active?.id ?? null} onPick={setPicked} />
        </Panel>
        <div className="grid gap-6 lg:grid-cols-[320px_1fr]">
          <Panel title={`Incidents (${list.length})`} bodyClassName="p-0">
            <ul className="flex max-h-[560px] flex-col overflow-y-auto">
              {list.map((inc) => (
                <li key={inc.id}>
                  <button
                    type="button"
                    onClick={() => setPicked(inc.id)}
                    aria-current={inc.id === active?.id}
                    className={cn(
                      'flex w-full flex-col gap-1 border-b px-4 py-3 text-left',
                      inc.id === active?.id ? 'bg-accent' : 'hover:bg-accent/60',
                    )}
                  >
                    <span className="flex items-center justify-between gap-2">
                      <span className="text-sm font-medium">{inc.title ?? inc.id}</span>
                      <SeverityBadge severity={inc.severity} />
                    </span>
                    <span className="font-mono text-[11px] text-muted-foreground">
                      [{inc.startIndex} – {inc.endIndex}] · {inc.channels.length} channels
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          </Panel>
          {active ? <IncidentDetail incident={active} /> : null}
        </div>
      </DataState>
    </div>
  )
}

function Timeline({
  incidents,
  activeId,
  onPick,
}: {
  incidents: Incident[]
  activeId: string | null
  onPick: (id: string) => void
}) {
  const min = Math.min(...incidents.map((i) => i.startIndex))
  const max = Math.max(...incidents.map((i) => i.endIndex))
  const span = Math.max(max - min, 1)
  return (
    <div className="flex flex-col gap-1.5">
      {incidents.map((inc) => {
        const left = ((inc.startIndex - min) / span) * 100
        const width = Math.max(((inc.endIndex - inc.startIndex) / span) * 100, 0.6)
        return (
          <button
            key={inc.id}
            type="button"
            onClick={() => onPick(inc.id)}
            aria-label={`${inc.title ?? inc.id}, ${inc.severity}, samples ${inc.startIndex} to ${inc.endIndex}`}
            className="relative h-4 w-full rounded-sm bg-muted/40"
          >
            <span
              className={cn(
                'absolute inset-y-0 rounded-sm',
                SEVERITY_BAR[inc.severity.toUpperCase()] ?? 'bg-unknown',
                inc.id === activeId ? 'opacity-100 ring-1 ring-foreground' : 'opacity-70',
              )}
              style={{ left: `${left}%`, width: `${width}%` }}
            />
          </button>
        )
      })}
      <div className="flex justify-between font-mono text-[11px] text-muted-foreground">
        <span>{min}</span>
        <span>{max}</span>
      </div>
    </div>
  )
}

function IncidentDetail({ incident }: { incident: Incident }) {
  return (
    <Panel title={incident.title ?? incident.id} meta={<SeverityBadge severity={incident.severity} />}>
      <div className="flex flex-col gap-6">
        <dl>
          <KeyValue label="Incident ID" value={incident.id} />
          <KeyValue label="Start sample index" value={incident.startIndex} />
          <KeyValue label="End sample index" value={incident.endIndex} />
          <KeyValue label="Affected subsystems" value={incident.subsystems.join(', ') || null} />
        </dl>
        <section className="flex flex-col gap-2">
          <h3 className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground">Affected channels</h3>
          {incident.channels.length ? (
            <ul className="flex flex-wrap gap-1.5">
              {incident.channels.map((c) => (
                <li key={c} className="rounded border px-1.5 py-0.5 font-mono text-xs">{c}</li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-unknown">Not reported.</p>
          )}
        </section>
        <section className="flex flex-col gap-2">
          <h3 className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground">Correlation reasons</h3>
          {incident.correlationReasons.length ? (
            <ul className="flex flex-col gap-1.5">
              {incident.correlationReasons.map((r, i) => (
                <li key={i} className="text-sm leading-relaxed">{r}</li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-unknown">Not reported.</p>
          )}
        </section>
        <section className="flex flex-col gap-2">
          <h3 className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground">Supporting evidence</h3>
          {incident.evidence.length ? (
            <ol className="flex flex-col divide-y rounded-md border">
              {incident.evidence.map((e, i) => (
                <li key={i} className="flex flex-col gap-1 px-3 py-2">
                  <span className="text-sm leading-relaxed">{e.description}</span>
                  <span className="font-mono text-[11px] text-muted-foreground">
                    {[
                      e.channel && `channel ${e.channel}`,
                      e.detector && `detector ${e.detector}`,
                      e.startIndex !== null && `[${e.startIndex} – ${e.endIndex ?? '?'}]`,
                    ]
                      .filter(Boolean)
                      .join(' · ') || 'no trace metadata'}
                  </span>
                </li>
              ))}
            </ol>
          ) : (
            <p className="text-sm text-unknown">No evidence was supplied with this incident.</p>
          )}
        </section>
      </div>
    </Panel>
  )
}
