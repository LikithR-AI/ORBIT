'use client'

import { useState } from 'react'
import { DataState } from '@/components/shared/data-state'
import { KeyValue, Panel } from '@/components/shared/page'
import { useReports } from '@/lib/api/hooks'
import { cn } from '@/lib/utils'

export function ReportsView({ spacecraftId }: { spacecraftId: string }) {
  const reports = useReports(spacecraftId)
  const [picked, setPicked] = useState<string | null>(null)
  const list = reports.data ?? []
  const active = list.find((r) => r.id === picked) ?? list[0] ?? null

  return (
    <DataState
      isLoading={reports.isLoading}
      error={reports.error}
      isEmpty={list.length === 0}
      emptyLabel="No engineering reports available for this spacecraft."
    >
      <div className="grid gap-6 lg:grid-cols-[300px_1fr]">
        <Panel title={`Reports (${list.length})`} bodyClassName="p-0">
          <ul className="flex flex-col">
            {list.map((r) => (
              <li key={r.id}>
                <button
                  type="button"
                  onClick={() => setPicked(r.id)}
                  aria-current={r.id === active?.id}
                  className={cn(
                    'flex w-full flex-col gap-0.5 border-b px-4 py-3 text-left',
                    r.id === active?.id ? 'bg-accent' : 'hover:bg-accent/60',
                  )}
                >
                  <span className="text-sm font-medium">{r.title}</span>
                  <span className="font-mono text-[11px] text-muted-foreground">{r.createdAt ?? 'date n/a'}</span>
                </button>
              </li>
            ))}
          </ul>
        </Panel>
        {active ? (
          <Panel
            title={active.title}
            meta={
              active.url ? (
                <a href={active.url} target="_blank" rel="noreferrer" className="text-xs text-primary hover:underline">
                  Open original
                </a>
              ) : null
            }
          >
            <dl className="mb-4">
              <KeyValue label="Report ID" value={active.id} />
              <KeyValue label="Created" value={active.createdAt} />
              <KeyValue label="Format" value={active.format} />
            </dl>
            {active.summary ? <p className="mb-4 text-sm leading-relaxed">{active.summary}</p> : null}
            {active.content ? (
              <pre className="max-h-[560px] overflow-auto whitespace-pre-wrap rounded-md border bg-background p-4 font-mono text-xs leading-relaxed">
                {active.content}
              </pre>
            ) : (
              <p className="text-sm text-muted-foreground">Report body not included in the API response.</p>
            )}
          </Panel>
        ) : null}
      </div>
    </DataState>
  )
}
