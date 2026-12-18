'use client'

import { DataState } from '@/components/shared/data-state'
import { KeyValue, Panel } from '@/components/shared/page'
import { useReasoning } from '@/lib/api/hooks'

function Empty({ children }: { children: string }) {
  return <p className="text-sm text-muted-foreground">{children}</p>
}

export function ReasoningView({ spacecraftId }: { spacecraftId: string }) {
  const r = useReasoning(spacecraftId)
  const d = r.data
  return (
    <DataState isLoading={r.isLoading} error={r.error} loadingLabel="Loading reasoning output">
      {d ? (
        <div className="flex flex-col gap-6">
          <div className="grid gap-6 lg:grid-cols-3">
            <Panel title="Engine">
              <dl>
                <KeyValue label="Name" value={d.engine.name} />
                <KeyValue label="Type" value={d.engine.type ?? 'deterministic, rule-based'} />
                <KeyValue label="Version" value={d.engine.version} />
                <KeyValue label="Overall evidence strength" value={d.evidenceStrength} />
              </dl>
              <p className="mt-3 text-xs leading-relaxed text-muted-foreground">
                Outputs are produced by fixed rules applied to detector results. Evidence strength is the engine&apos;s
                qualitative label, not a probability.
              </p>
            </Panel>
            <Panel title="Uncertainty & limitations" className="lg:col-span-2">
              {d.limitations.length ? (
                <ul className="flex flex-col gap-1.5">
                  {d.limitations.map((l, i) => (
                    <li key={i} className="text-sm leading-relaxed">{l}</li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-degraded">
                  The engine did not state limitations. Treat conclusions as unreviewed until an engineer assesses them.
                </p>
              )}
            </Panel>
          </div>

          <Panel title={`Identified anomaly patterns (${d.patterns.length})`}>
            {d.patterns.length ? (
              <ul className="flex flex-col divide-y">
                {d.patterns.map((p, i) => (
                  <li key={i} className="flex flex-col gap-1 py-3 first:pt-0 last:pb-0">
                    <div className="flex flex-wrap items-baseline justify-between gap-2">
                      <span className="font-medium">{p.name}</span>
                      <span className="font-mono text-[11px] text-muted-foreground">
                        evidence: {p.evidenceStrength ?? 'not stated'}
                      </span>
                    </div>
                    {p.description ? <p className="text-sm leading-relaxed text-muted-foreground">{p.description}</p> : null}
                    {p.channels.length ? (
                      <p className="font-mono text-xs text-muted-foreground">channels: {p.channels.join(', ')}</p>
                    ) : null}
                  </li>
                ))}
              </ul>
            ) : (
              <Empty>No anomaly patterns identified.</Empty>
            )}
          </Panel>

          <div className="grid gap-6 lg:grid-cols-2">
            <Panel title="Per-channel patterns">
              {d.channelPatterns.length ? (
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b text-left font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
                      <th scope="col" className="py-2 pr-3 font-normal">Channel</th>
                      <th scope="col" className="py-2 font-normal">Pattern</th>
                    </tr>
                  </thead>
                  <tbody>
                    {d.channelPatterns.map((c, i) => (
                      <tr key={i} className="border-b align-top last:border-0">
                        <td className="py-2 pr-3 font-mono text-xs">{c.channel}</td>
                        <td className="py-2">
                          <span>{c.pattern}</span>
                          {c.description ? <p className="text-xs text-muted-foreground">{c.description}</p> : null}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              ) : (
                <Empty>No per-channel patterns reported.</Empty>
              )}
            </Panel>
            <Panel title="Supporting detections">
              {d.supportingDetections.length ? (
                <ul className="flex flex-col divide-y">
                  {d.supportingDetections.map((det, i) => (
                    <li key={i} className="flex flex-col gap-0.5 py-2 first:pt-0">
                      <span className="font-mono text-xs">
                        {det.detector}
                        {det.channel ? ` · ${det.channel}` : ''}
                        {det.startIndex !== null ? ` · [${det.startIndex} – ${det.endIndex ?? '?'}]` : ''}
                      </span>
                      {det.description ? <span className="text-sm text-muted-foreground">{det.description}</span> : null}
                    </li>
                  ))}
                </ul>
              ) : (
                <Empty>No supporting detections listed.</Empty>
              )}
            </Panel>
          </div>

          <Panel title="Suggested engineering investigations">
            <p className="mb-3 text-xs text-muted-foreground">
              Suggestions only. Engineers decide whether and how to investigate; ORBIT issues no commands.
            </p>
            {d.suggestedInvestigations.length ? (
              <ol className="flex list-decimal flex-col gap-3 pl-5">
                {d.suggestedInvestigations.map((s, i) => (
                  <li key={i} className="text-sm leading-relaxed">
                    <span className="font-medium">{s.title}</span>
                    {s.subsystem ? <span className="ml-2 font-mono text-xs text-muted-foreground">{s.subsystem}</span> : null}
                    {s.rationale ? <p className="text-muted-foreground">{s.rationale}</p> : null}
                  </li>
                ))}
              </ol>
            ) : (
              <Empty>No investigations suggested.</Empty>
            )}
          </Panel>
        </div>
      ) : null}
    </DataState>
  )
}
