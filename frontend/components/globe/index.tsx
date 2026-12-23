'use client'

import { Component, type ErrorInfo, type ReactNode } from 'react'
import type { GlobeRenderStatus, MissionGlobeProps } from './mission-globe'
import MissionGlobeRenderer from './mission-globe'

function GlobeFallback({ message = 'Initialising Earth renderer' }: { message?: string }) {
  return (
    <div
      role="img"
      aria-label="Earth globe renderer unavailable"
      className="flex size-full min-h-[420px] items-center justify-center overflow-hidden bg-[#02040a]"
    >
      <div className="flex flex-col items-center gap-4 text-center">
        <div className="relative size-48 rounded-full border border-primary/50 bg-[radial-gradient(circle_at_35%_30%,#4a8ab8,#17334f_48%,#050b14_78%)] shadow-[0_0_80px_rgba(84,150,205,0.24)]">
          <div className="absolute inset-[12%] rounded-full border border-white/10" />
          <div className="absolute left-[16%] top-[28%] h-[18%] w-[28%] rounded-[60%_40%_50%_40%] bg-healthy/35 blur-[1px]" />
          <div className="absolute right-[14%] top-[48%] h-[22%] w-[34%] rounded-[40%_60%_45%_55%] bg-healthy/25 blur-[1px]" />
        </div>
        <p className="font-mono text-[11px] uppercase tracking-[0.14em] text-muted-foreground">{message}</p>
      </div>
    </div>
  )
}

class GlobeErrorBoundary extends Component<
  { children: ReactNode; onStatus?: (status: GlobeRenderStatus) => void },
  { failed: boolean }
> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  componentDidCatch(error: unknown, info: ErrorInfo) {
    console.error('[ORBIT] 3D Earth renderer failed; using the static fallback.', error, info)
    this.props.onStatus?.('degraded')
  }

  render() {
    return this.state.failed ? <GlobeFallback message="3D renderer unavailable · static Earth shown" /> : this.props.children
  }
}

export function MissionGlobe(props: MissionGlobeProps) {
  return (
    <GlobeErrorBoundary onStatus={props.onStatus}>
      <MissionGlobeRenderer {...props} />
    </GlobeErrorBoundary>
  )
}

export type { MissionGlobeProps, GlobeRenderStatus }
