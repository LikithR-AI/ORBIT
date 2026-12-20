import type { HealthState, Provenance } from '@/lib/api/types'
import { cn } from '@/lib/utils'

const provenanceLabel: Record<Provenance, string> = {
  synthetic: 'Synthetic',
  simulated: 'Simulated',
  illustrative: 'Illustrative',
  verified: 'Verified',
  operator_supplied: 'Operator supplied',
  unknown: 'Provenance unknown',
}

export function ProvenanceBadge({
  provenance,
  subject,
  className,
}: {
  provenance: Provenance | 'unavailable'
  subject?: string
  className?: string
}) {
  const label = provenance === 'unavailable' ? 'Unavailable' : provenanceLabel[provenance]
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wider',
        provenance === 'verified'
          ? 'border-healthy/40 text-healthy'
          : provenance === 'unavailable' || provenance === 'unknown'
            ? 'border-unknown/40 text-unknown'
            : 'border-degraded/40 text-degraded',
        className,
      )}
    >
      {subject ? <span className="text-muted-foreground">{subject}</span> : null}
      {label}
    </span>
  )
}

const statusStyle: Record<HealthState, string> = {
  HEALTHY: 'text-healthy border-healthy/40 bg-healthy/10',
  DEGRADED: 'text-degraded border-degraded/40 bg-degraded/10',
  CRITICAL: 'text-critical border-critical/40 bg-critical/10',
  UNKNOWN: 'text-unknown border-unknown/40 bg-unknown/10',
}

const statusDot: Record<HealthState, string> = {
  HEALTHY: 'bg-healthy',
  DEGRADED: 'bg-degraded',
  CRITICAL: 'bg-critical',
  UNKNOWN: 'border border-unknown',
}

export function StatusPill({ status, className }: { status: HealthState; className?: string }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 font-mono text-[11px] font-medium tracking-wider',
        statusStyle[status],
        className,
      )}
    >
      <span aria-hidden className={cn('size-1.5 rounded-full', statusDot[status])} />
      {status}
    </span>
  )
}

const severityStyle: Record<string, string> = {
  CRITICAL: 'text-critical border-critical/40',
  HIGH: 'text-critical border-critical/40',
  MEDIUM: 'text-degraded border-degraded/40',
  MODERATE: 'text-degraded border-degraded/40',
  LOW: 'text-primary border-primary/40',
}

export function SeverityBadge({ severity }: { severity: string }) {
  return (
    <span
      className={cn(
        'inline-flex rounded-full border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wider',
        severityStyle[severity] ?? 'text-unknown border-unknown/40',
      )}
    >
      {severity}
    </span>
  )
}
