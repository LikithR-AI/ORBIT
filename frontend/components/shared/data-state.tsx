import { AlertTriangle, CircleSlash, Loader2, PlugZap, Unplug } from 'lucide-react'
import type { ReactNode } from 'react'
import type { OrbitApiError } from '@/lib/api/client'
import { cn } from '@/lib/utils'

const errorCopy: Record<OrbitApiError['kind'], { title: string; icon: typeof PlugZap }> = {
  not_configured: { title: 'ORBIT API not configured', icon: PlugZap },
  unreachable: { title: 'ORBIT API unreachable', icon: Unplug },
  not_found: { title: 'Endpoint unavailable', icon: CircleSlash },
  http: { title: 'API error', icon: AlertTriangle },
  contract: { title: 'Unexpected response format', icon: AlertTriangle },
}

export function DataState({
  isLoading,
  error,
  isEmpty,
  emptyLabel = 'The API returned no records.',
  loadingLabel = 'Requesting data from the ORBIT API',
  compact,
  children,
}: {
  isLoading: boolean
  error?: OrbitApiError
  isEmpty?: boolean
  emptyLabel?: string
  loadingLabel?: string
  compact?: boolean
  children?: ReactNode
}) {
  if (error) {
    const { title, icon: Icon } = errorCopy[error.kind] ?? errorCopy.http
    return (
      <div role="status" className={cn('flex flex-col gap-2 rounded-md border border-dashed p-4', compact && 'p-3')}>
        <div className="flex items-center gap-2 text-sm font-medium">
          <Icon className="size-4 text-unknown" aria-hidden />
          {title}
        </div>
        <p className="text-pretty text-sm leading-relaxed text-muted-foreground">{error.message}</p>
        {error.kind === 'not_configured' ? (
          <p className="text-pretty text-xs leading-relaxed text-muted-foreground">
            Set <code className="font-mono text-foreground">ORBIT_API_URL</code> to the base URL of the Python ORBIT
            service. No substitute data is displayed.
          </p>
        ) : (
          <p className="text-xs text-muted-foreground">No substitute data is displayed.</p>
        )}
      </div>
    )
  }
  if (isLoading) {
    return (
      <div role="status" className="flex items-center gap-2 p-4 text-sm text-muted-foreground">
        <Loader2 className="size-4 animate-spin" aria-hidden />
        {loadingLabel}
      </div>
    )
  }
  if (isEmpty) {
    return (
      <div role="status" className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">
        {emptyLabel}
      </div>
    )
  }
  return <>{children}</>
}
