import type { ReactNode } from 'react'
import { cn } from '@/lib/utils'

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
}: {
  eyebrow: string
  title: string
  description: ReactNode
  actions?: ReactNode
}) {
  return (
    <header className="flex flex-col gap-5 pb-2 md:flex-row md:items-end md:justify-between">
      <div className="flex max-w-3xl flex-col gap-2">
        <p className="section-kicker">{eyebrow}</p>
        <h1 className="text-balance text-3xl font-medium tracking-[-0.03em] md:text-4xl">{title}</h1>
        <p className="max-w-2xl text-pretty text-sm leading-relaxed text-muted-foreground">{description}</p>
      </div>
      {actions ? <div className="flex flex-wrap items-center gap-2">{actions}</div> : null}
    </header>
  )
}

export function PageBody({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cn('mx-auto flex w-full max-w-[1440px] flex-col gap-7 p-4 md:p-8 xl:p-10', className)}>{children}</div>
}

export function Panel({
  title,
  meta,
  children,
  className,
  bodyClassName,
}: {
  title?: ReactNode
  meta?: ReactNode
  children: ReactNode
  className?: string
  bodyClassName?: string
}) {
  return (
    <section className={cn('glass-panel flex flex-col rounded-xl', className)}>
      {title ? (
        <div className="flex items-center justify-between gap-3 border-b border-border/70 px-5 py-4">
          <h2 className="font-mono text-xs uppercase tracking-[0.16em] text-muted-foreground">{title}</h2>
          {meta}
        </div>
      ) : null}
      <div className={cn('flex flex-col gap-3 p-5', bodyClassName)}>{children}</div>
    </section>
  )
}

export function KeyValue({ label, value, mono = true }: { label: string; value: ReactNode; mono?: boolean }) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-border/60 py-1.5 last:border-0">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className={cn('text-right text-sm', mono && 'font-mono')}>
        {value ?? <span className="text-unknown">Not reported</span>}
      </dd>
    </div>
  )
}
