'use client'

import dynamic from 'next/dynamic'

export const MissionGlobe = dynamic(() => import('./mission-globe'), {
  ssr: false,
  loading: () => (
    <div role="status" className="flex size-full items-center justify-center font-mono text-xs text-muted-foreground">
      Initialising WebGL Earth renderer
    </div>
  ),
})

export type { MissionGlobeProps } from './mission-globe'
export type { GlobeRenderStatus } from './mission-globe'
