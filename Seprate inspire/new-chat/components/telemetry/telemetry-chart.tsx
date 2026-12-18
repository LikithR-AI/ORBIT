'use client'

import { CartesianGrid, Line, LineChart, ReferenceArea, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { AnomalyInterval, TelemetrySample } from '@/lib/api/types'

/** Reusable time-series chart keyed by sample index, with anomaly intervals shaded. */
export function TelemetryChart({
  samples,
  valueKey,
  label,
  unit,
  intervals,
  color,
}: {
  samples: TelemetrySample[]
  valueKey: 'original' | 'normalized'
  label: string
  unit: string | null
  intervals: AnomalyInterval[]
  color: string
}) {
  const hasValues = samples.some((s) => s[valueKey] !== null)
  if (!hasValues) {
    return (
      <p className="flex h-56 items-center justify-center rounded-md border border-dashed text-sm text-unknown">
        {label} values were not provided by the API.
      </p>
    )
  }
  return (
    <figure className="flex flex-col gap-2">
      <figcaption className="flex items-baseline justify-between font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
        <span>{label}</span>
        <span>{unit ?? 'unitless'}</span>
      </figcaption>
      <div className="h-56 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={samples} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid stroke="var(--border)" strokeDasharray="2 4" vertical={false} />
            <XAxis
              dataKey="index"
              type="number"
              domain={['dataMin', 'dataMax']}
              tick={{ fill: 'var(--muted-foreground)', fontSize: 11 }}
              stroke="var(--border)"
            />
            <YAxis
              width={56}
              tick={{ fill: 'var(--muted-foreground)', fontSize: 11 }}
              stroke="var(--border)"
              domain={['auto', 'auto']}
            />
            {intervals.map((iv, i) => (
              <ReferenceArea
                key={`${iv.startIndex}-${iv.endIndex}-${i}`}
                x1={iv.startIndex}
                x2={iv.endIndex}
                fill="var(--critical)"
                fillOpacity={0.14}
                stroke="var(--critical)"
                strokeOpacity={0.4}
                ifOverflow="extendDomain"
              />
            ))}
            <Tooltip
              contentStyle={{
                background: 'var(--popover)',
                border: '1px solid var(--border)',
                borderRadius: 6,
                fontSize: 12,
                color: 'var(--popover-foreground)',
              }}
              labelFormatter={(v) => `Sample ${v}`}
              formatter={(v) => [v as number, `${label}${unit ? ` (${unit})` : ''}`]}
            />
            <Line
              type="linear"
              dataKey={valueKey}
              stroke={color}
              dot={false}
              strokeWidth={1.25}
              isAnimationActive={false}
              connectNulls={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </figure>
  )
}
