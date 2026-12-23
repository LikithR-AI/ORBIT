'use client'

// FleetEnvironment is already a Client Component. Importing the renderer directly
// avoids a production lazy-chunk failure leaving the page on an endless loader.
export { default as MissionGlobe } from './mission-globe'

export type { MissionGlobeProps } from './mission-globe'
export type { GlobeRenderStatus } from './mission-globe'
