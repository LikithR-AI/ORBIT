'use client'

import type { ComponentType } from 'react'
import { HealthView } from '@/components/health/health-view'
import { IncidentExplorer } from '@/components/incidents/incident-explorer'
import { ReasoningView } from '@/components/reasoning/reasoning-view'
import { ReportsView } from '@/components/reports/reports-view'
import { SpacecraftWorkspace } from '@/components/spacecraft/spacecraft-workspace'
import { TelemetryAnalysis } from '@/components/telemetry/telemetry-analysis'
import { useFleet } from '@/lib/api/hooks'
import { useSelectedSpacecraft } from '@/lib/use-selected-spacecraft'
import { DataState } from './data-state'

const views = {
  health: HealthView,
  incidents: IncidentExplorer,
  reasoning: ReasoningView,
  reports: ReportsView,
  spacecraft: SpacecraftWorkspace,
  telemetry: TelemetryAnalysis,
} satisfies Record<string, ComponentType<{ spacecraftId: string }>>

export type SpacecraftViewKey = keyof typeof views

/** Renders the requested view only once a spacecraft is selected; otherwise offers the fleet list. */
export function RequireSpacecraft({ view }: { view: SpacecraftViewKey }) {
  const { selectedId, setSelectedId } = useSelectedSpacecraft()
  const fleet = useFleet()

  if (selectedId) {
    const View = views[view]
    return <View spacecraftId={selectedId} />
  }

  return (
    <div className="flex flex-col gap-4 rounded-md border bg-card p-6">
      <div className="flex flex-col gap-1">
        <h2 className="text-base font-medium">Select a spacecraft</h2>
        <p className="text-sm leading-relaxed text-muted-foreground">
          This view is scoped to a single spacecraft. Choose one from the fleet reported by the ORBIT API.
        </p>
      </div>
      <DataState
        isLoading={fleet.isLoading}
        error={fleet.error}
        isEmpty={fleet.data?.length === 0}
        emptyLabel="The ORBIT API reported no spacecraft."
      >
        <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {fleet.data?.map((sc) => (
            <li key={sc.id}>
              <button
                type="button"
                onClick={() => setSelectedId(sc.id)}
                className="flex w-full flex-col items-start gap-0.5 rounded-md border px-3 py-2 text-left transition-colors hover:border-primary/60 hover:bg-accent"
              >
                <span className="text-sm font-medium">{sc.name}</span>
                <span className="font-mono text-xs text-muted-foreground">{sc.id}</span>
              </button>
            </li>
          ))}
        </ul>
      </DataState>
    </div>
  )
}
