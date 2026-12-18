'use client'

import { CartesianGrid, Line, LineChart, ReferenceArea, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useEffect, useState } from 'react'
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
  const [motionEnabled, setMotionEnabled] = useState(true)
  const hasValues = samples.some((s) => s[valueKey] !== null)

  useEffect(() => {
    const media = window.matchMedia('(prefers-reduced-motion: reduce)')
    const update = () => setMotionEnabled(!media.matches)
    update()
    media.addEventListener('change', update)
    return () => media.removeEventListener('change', update)
  }, [])

  if (!hasValues) {
    return (
      <p className="flex h-56 items-center justify-center rounded-md border border-dashed text-sm text-unknown">
        {label} values were not provided by the API.
      </p>
    )
  }
  return (
    <figure className="chart-shell flex flex-col gap-2">
      <figcaption className="flex items-baseline justify-between font-mono text-[11px] uppercase tracking-wider text-muted-foreground">
        <span>{label}</span>
        <span>{unit ?? 'unitless'}</span>
      </figcaption>
      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={samples} margin={{ top: 12, right: 16, bottom: 4, left: 0 }}>
            <CartesianGrid stroke="var(--border)" strokeDasharray="2 4" vertical={false} />
            <XAxis
              dataKey="index"
              type="number"
              domain={['dataMin', 'dataMax']}
              tick={{ fill: 'var(--muted-foreground)', fontSize: 10 }}
              tickLine={false}
              axisLine={{ stroke: 'var(--border)' }}
            />
            <YAxis
              width={56}
              tick={{ fill: 'var(--muted-foreground)', fontSize: 10 }}
              tickLine={false}
              axisLine={{ stroke: 'var(--border)' }}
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
                background: 'rgba(33, 26, 45, 0.88)',
                border: '1px solid rgba(216, 121, 255, 0.38)',
                borderRadius: 12,
                fontSize: 12,
                color: 'var(--popover-foreground)',
                boxShadow: '0 16px 42px rgba(0, 0, 0, 0.38), 0 0 24px rgba(216, 121, 255, 0.12)',
                backdropFilter: 'blur(14px)',
              }}
              cursor={{ stroke: 'var(--primary)', strokeOpacity: 0.42, strokeDasharray: '3 3' }}
              labelFormatter={(v) => `Sample ${v}`}
              formatter={(v) => [v as number, `${label}${unit ? ` (${unit})` : ''}`]}
            />
            <Line
              type="linear"
              dataKey={valueKey}
              stroke={color}
              dot={false}
              strokeWidth={2}
              strokeLinecap="round"
              isAnimationActive={motionEnabled}
              animationBegin={120}
              animationDuration={900}
              animationEasing="ease-out"
              activeDot={{ r: 4, fill: color, stroke: 'var(--background)', strokeWidth: 2 }}
              connectNulls={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </figure>
  )
}
