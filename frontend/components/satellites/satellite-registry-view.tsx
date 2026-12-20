'use client'

import { SatelliteRegistrationForm } from '@/components/fleet/satellite-registration-form'
import { ProvenanceBadge } from '@/components/shared/badges'
import { DataState } from '@/components/shared/data-state'
import { KeyValue, PageBody, PageHeader, Panel } from '@/components/shared/page'
import { useFleet } from '@/lib/api/hooks'

export function SatelliteRegistryView() {
  const fleet = useFleet()
  const profiles = (fleet.data ?? []).filter(spacecraft => spacecraft.provenance === 'operator_supplied')

  return (
    <PageBody>
      <PageHeader
        eyebrow="Satellite Registry"
        title="Register an operator satellite"
        description="Add spacecraft metadata and channel definitions. Telemetry remains disconnected until an approved ingestion adapter is configured."
      />
      <div className="grid gap-6 lg:grid-cols-[minmax(0,420px)_1fr]">
        <Panel title="New satellite profile">
          <SatelliteRegistrationForm onRegistered={() => void fleet.mutate()} />
        </Panel>
        <Panel title={`Registered profiles (${profiles.length})`}>
          <DataState
            isLoading={fleet.isLoading}
            error={fleet.error}
            isEmpty={profiles.length === 0}
            compact
            emptyLabel="No operator-supplied satellite profiles have been registered."
          >
            <ul className="flex flex-col divide-y">
              {profiles.map(profile => (
                <li key={profile.id} className="py-3 first:pt-0 last:pb-0">
                  <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-sm font-medium">{profile.name}</p>
                      <p className="font-mono text-[11px] text-muted-foreground">{profile.id}</p>
                    </div>
                    <ProvenanceBadge provenance={profile.provenance} />
                  </div>
                  <dl>
                    <KeyValue label="Operator" value={profile.operator} />
                    <KeyValue label="Mission" value={profile.mission} />
                    <KeyValue label="Type" value={profile.spacecraftType} />
                    <KeyValue label="Analysis" value={profile.analysisAvailable ? 'Available' : 'Telemetry not connected'} />
                  </dl>
                </li>
              ))}
            </ul>
          </DataState>
        </Panel>
      </div>
    </PageBody>
  )
}
