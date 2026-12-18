'use client'

import { StatusPill } from '@/components/shared/badges'
import { DataState } from '@/components/shared/data-state'
import { Panel } from '@/components/shared/page'
import { useHealth } from '@/lib/api/hooks'
import { type StatusWithReasons, SUBSYSTEMS } from '@/lib/api/types'

const SUBSYSTEM_NAMES = {
  EPS: 'Electrical Power',
  TCS: 'Thermal Control',
  ADCS: 'Attitude Determination & Control',
  COMMS: 'Communications',
} as const

export function HealthView({ spacecraftId }: { spacecraftId: string }) {
  const health = useHealth(spacecraftId)
  return (
    <DataState isLoading={health.isLoading} error={health.error} loadingLabel="Loading health assessment">
      {health.data ? (
        <div className="flex flex-col gap-6">
          <Panel
            title="Overall spacecraft health"
            meta={
              health.data.evaluatedAt ? (
                <span className="font-mono text-[11px] text-muted-foreground">evaluated {health.data.evaluatedAt}</span>
              ) : null
            }
          >
            <StatusBlock item={health.data.overall} large />
          </Panel>
          <div className="grid gap-6 md:grid-cols-2">
            {SUBSYSTEMS.map((k) => (
              <Panel key={k} title={<span><span className="font-mono">{k}</span> <span className="text-muted-foreground">· {SUBSYSTEM_NAMES[k]}</span></span>}>
                <StatusBlock item={health.data!.subsystems[k]} />
              </Panel>
            ))}
          </div>
        </div>
      ) : null}
    </DataState>
  )
}

function StatusBlock({ item, large }: { item: StatusWithReasons; large?: boolean }) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-3">
        <StatusPill status={item.status} className={large ? 'text-sm' : undefined} />
        {item.missing ? (
          <span className="text-xs text-unknown">Not reported by the API — shown as UNKNOWN.</span>
        ) : null}
      </div>
      {item.reasons.length ? (
        <ul className="flex flex-col gap-1.5">
          {item.reasons.map((r, i) => (
            <li key={i} className="flex gap-2 text-sm leading-relaxed">
              <span aria-hidden className="mt-2 size-1 shrink-0 rounded-full bg-muted-foreground" />
              {r}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-sm text-muted-foreground">No reasons were supplied for this status.</p>
      )}
    </div>
  )
}
