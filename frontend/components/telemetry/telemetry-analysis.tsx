'use client'

import { useState } from 'react'
import { ProvenanceBadge } from '@/components/shared/badges'
import { DataState } from '@/components/shared/data-state'
import { KeyValue, Panel } from '@/components/shared/page'
import { useChannels, useTelemetry } from '@/lib/api/hooks'
import { cn } from '@/lib/utils'
import { TelemetryChart } from './telemetry-chart'

export function TelemetryAnalysis({ spacecraftId }: { spacecraftId: string }) {
  const channels = useChannels(spacecraftId)
  const [picked, setPicked] = useState<string | null>(null)
  const [filter, setFilter] = useState('')
  const channelId = picked ?? channels.data?.[0]?.id ?? null
  const channel = channels.data?.find((c) => c.id === channelId) ?? null
  const series = useTelemetry(spacecraftId, channelId)

  const visible = (channels.data ?? []).filter((c) =>
    `${c.id} ${c.name} ${c.subsystem ?? ''}`.toLowerCase().includes(filter.toLowerCase()),
  )

  return (
    <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
      <Panel title="Channels" bodyClassName="flex flex-col gap-2">
        <DataState
          isLoading={channels.isLoading}
          error={channels.error}
          isEmpty={channels.data?.length === 0}
          emptyLabel="No telemetry channels reported."
          compact
        >
          <label className="sr-only" htmlFor="channel-filter">Filter channels</label>
          <input
            id="channel-filter"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Filter channels"
            className="glass-control h-8 rounded-md border px-2 text-sm"
          />
          <ul role="listbox" aria-label="Telemetry channels" className="flex max-h-[480px] flex-col gap-0.5 overflow-y-auto">
            {visible.map((c) => (
              <li key={c.id} role="option" aria-selected={c.id === channelId}>
                <button
                  type="button"
                  onClick={() => setPicked(c.id)}
                  className={cn(
                    'flex w-full flex-col rounded-md px-2 py-1.5 text-left',
                    c.id === channelId ? 'bg-accent' : 'hover:bg-accent/60',
                  )}
                >
                  <span className="font-mono text-xs">{c.name}</span>
                  <span className="text-[11px] text-muted-foreground">
                    {c.subsystem ?? 'Subsystem n/a'} · {c.unit ?? 'unit n/a'}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </DataState>
      </Panel>

      <div className="flex min-w-0 flex-col gap-6">
        {channel ? (
          <Panel
            title={<span className="font-mono">{channel.name}</span>}
            meta={series.data ? <ProvenanceBadge provenance={series.data.provenance} subject="Telemetry" /> : null}
          >
            <DataState
              isLoading={series.isLoading}
              error={series.error}
              isEmpty={series.data?.samples.length === 0}
              emptyLabel="The API returned no samples for this channel."
              loadingLabel="Loading telemetry"
            >
              {series.data ? (
                <div className="flex flex-col gap-6">
                  <TelemetryChart
                    samples={series.data.samples}
                    valueKey="original"
                    label="Original"
                    unit={series.data.unit ?? channel.unit}
                    intervals={series.data.anomalyIntervals}
                    color="var(--chart-1)"
                  />
                  <TelemetryChart
                    samples={series.data.samples}
                    valueKey="normalized"
                    label={`Normalized${series.data.normalization ? ` · ${series.data.normalization.method}` : ''}`}
                    unit={null}
                    intervals={series.data.anomalyIntervals}
                    color="var(--chart-2)"
                  />
                  <p className="flex items-center gap-2 text-xs text-muted-foreground">
                    <span aria-hidden className="inline-block h-3 w-5 rounded-sm border border-critical/40 bg-critical/15" />
                    Shaded regions are anomaly intervals reported by the API detectors (sample indices).
                  </p>
                </div>
              ) : null}
            </DataState>
          </Panel>
        ) : null}

        {channel ? (
          <div className="grid gap-6 xl:grid-cols-2">
            <Panel title="Channel metadata & sampling">
              <dl>
                <KeyValue label="Channel ID" value={channel.id} />
                <KeyValue label="Subsystem" value={channel.subsystem} />
                <KeyValue label="Unit" value={channel.unit} />
                <KeyValue label="Sampling rate" value={channel.samplingRateHz !== null ? `${channel.samplingRateHz} Hz` : null} />
                <KeyValue label="Sampling interval" value={channel.samplingIntervalS !== null ? `${channel.samplingIntervalS} s` : null} />
                <KeyValue label="Samples (catalogue)" value={channel.sampleCount} />
                <KeyValue label="Samples (loaded)" value={series.data?.samples.length ?? null} />
                <KeyValue label="Description" value={channel.description} mono={false} />
              </dl>
              {series.data?.normalization ? (
                <div className="mt-4 flex flex-col gap-1">
                  <p className="font-mono text-[11px] uppercase tracking-wider text-muted-foreground">Normalization</p>
                  <dl>
                    <KeyValue label="Method" value={series.data.normalization.method} />
                    {Object.entries(series.data.normalization.parameters).map(([k, v]) => (
                      <KeyValue key={k} label={k} value={String(v)} />
                    ))}
                  </dl>
                </div>
              ) : null}
            </Panel>
            <Panel title="Anomaly intervals">
              {series.data && series.data.anomalyIntervals.length === 0 ? (
                <p className="text-sm text-muted-foreground">No anomaly intervals reported for this channel.</p>
              ) : (
                <ul className="flex flex-col divide-y">
                  {series.data?.anomalyIntervals.map((iv, i) => (
                    <li key={i} className="flex flex-col gap-0.5 py-2">
                      <span className="font-mono text-sm">
                        [{iv.startIndex} – {iv.endIndex}]
                        <span className="ml-2 text-muted-foreground">{iv.endIndex - iv.startIndex + 1} samples</span>
                      </span>
                      <span className="text-xs text-muted-foreground">
                        {iv.detector ? `Detector: ${iv.detector}` : 'Detector not specified'}
                        {iv.label ? ` · ${iv.label}` : ''}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </Panel>
          </div>
        ) : null}
      </div>
    </div>
  )
}
