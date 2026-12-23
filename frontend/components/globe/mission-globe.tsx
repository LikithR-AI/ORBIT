'use client'

import { Line, Stars } from '@react-three/drei'
import { Canvas, useFrame } from '@react-three/fiber'
import { Component, type ErrorInfo, type MutableRefObject, Suspense, useEffect, useMemo } from 'react'
import * as THREE from 'three'
import {
  type GlobeSpacecraft,
  latLonToVector,
  orbitPathPoints,
  REFERENCE_REGIMES,
  subsolarPoint,
} from '@/lib/orbit/geometry'
import { CameraRig } from './camera-rig'
import { Earth } from './earth'
import { OrbitingSpacecraft } from './spacecraft'

export interface MissionGlobeProps {
  craft: GlobeSpacecraft[]
  selectedId: string | null
  onSelect: (id: string | null) => void
  simRef: MutableRefObject<number>
  /** Seconds of simulated time per real second; 0 pauses. */
  timeScale: number
  showOrbits: boolean
  showClouds: boolean
  showReferenceRings: boolean
  resetSignal: number
  onStatus?: (status: GlobeRenderStatus) => void
}

export type GlobeRenderStatus = 'loading' | 'ready' | 'degraded' | 'webgl-unavailable'

function FallbackEarth() {
  return (
    <mesh>
      <sphereGeometry args={[1, 64, 64]} />
      <meshStandardMaterial
        color="#2874a6"
        emissive="#061522"
        emissiveIntensity={0.7}
        metalness={0.05}
        roughness={0.82}
      />
    </mesh>
  )
}

class EarthErrorBoundary extends Component<
  { sunDir: THREE.Vector3; showClouds: boolean; onStatus?: (status: GlobeRenderStatus) => void },
  { failed: boolean }
> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  componentDidCatch(error: unknown, info: ErrorInfo) {
    console.error('[ORBIT] Earth texture or shader rendering failed.', error, info)
    this.props.onStatus?.('degraded')
  }

  render() {
    if (this.state.failed) return <FallbackEarth />
    return <Earth sunDir={this.props.sunDir} showClouds={this.props.showClouds} onReady={() => this.props.onStatus?.('ready')} />
  }
}

function WebGLUnavailable({ onStatus }: { onStatus?: (status: GlobeRenderStatus) => void }) {
  useEffect(() => {
    onStatus?.('webgl-unavailable')
  }, [onStatus])
  return (
    <div role="status" className="flex size-full items-center justify-center bg-[#02040a] p-6 text-center text-sm text-muted-foreground">
      <div className="max-w-sm rounded-lg border border-critical/40 bg-background/90 p-4">
        <p className="font-medium text-critical">3D Earth unavailable</p>
        <p className="mt-2 text-xs leading-relaxed">WebGL could not initialize in this browser or device. Enable hardware acceleration or use a current Chrome, Edge, or Firefox browser.</p>
      </div>
    </div>
  )
}

function SimClock({ simRef, timeScale }: { simRef: MutableRefObject<number>; timeScale: number }) {
  useFrame((_, delta) => {
    simRef.current += Math.min(delta, 0.1) * timeScale
  })
  return null
}

function ReferenceRings() {
  const rings = useMemo(
    () =>
      REFERENCE_REGIMES.map((r) => ({
        ...r,
        points: orbitPathPoints({ altitudeKm: r.altitudeKm, inclinationDeg: 0, raanDeg: 0, phaseDeg: 0 }, 192),
      })),
    [],
  )
  return (
    <>
      {rings.map((r) => (
        <Line key={r.label} points={r.points} color="#3a4654" lineWidth={0.6} transparent opacity={0.45} />
      ))}
    </>
  )
}

export default function MissionGlobe({
  craft,
  selectedId,
  onSelect,
  simRef,
  timeScale,
  showOrbits,
  showClouds,
  showReferenceRings,
  resetSignal,
  onStatus,
}: MissionGlobeProps) {
  // Lighting uses the real current subsolar point so the terminator is physically plausible.
  const sunDir = useMemo(() => {
    const s = subsolarPoint(new Date())
    return new THREE.Vector3(...latLonToVector(s.lat, s.lon)).normalize()
  }, [])
  const sunPos = useMemo(() => sunDir.clone().multiplyScalar(50), [sunDir])
  const focus = craft.find((c) => c.id === selectedId) ?? null

  return (
    <Canvas
      camera={{ position: [2.2, 1.2, 2.6], fov: 40, near: 0.005, far: 500 }}
      dpr={[1, 2]}
      gl={{ antialias: true }}
      fallback={<WebGLUnavailable onStatus={onStatus} />}
      onPointerMissed={() => undefined}
      aria-label={`3D Earth with ${craft.length} spacecraft on simulated orbits`}
    >
      <color attach="background" args={['#02040a']} />
      <Stars radius={120} depth={40} count={4000} factor={3} saturation={0} fade speed={0} />
      <ambientLight intensity={0.08} />
      <directionalLight position={sunPos} intensity={2.2} />
      <SimClock simRef={simRef} timeScale={timeScale} />
      <Suspense fallback={<FallbackEarth />}>
        <EarthErrorBoundary sunDir={sunDir} showClouds={showClouds} onStatus={onStatus} />
      </Suspense>
      {showReferenceRings ? <ReferenceRings /> : null}
      {craft.map((c) => (
        <OrbitingSpacecraft
          key={c.id}
          craft={c}
          simRef={simRef}
          selected={c.id === selectedId}
          dimmed={selectedId !== null && c.id !== selectedId}
          showOrbit={showOrbits}
          onSelect={(id) => onSelect(id)}
        />
      ))}
      <CameraRig focus={focus} simRef={simRef} resetSignal={resetSignal} />
    </Canvas>
  )
}
