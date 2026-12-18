'use client'

import { Html, Line } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { type MutableRefObject, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { type GlobeSpacecraft, orbitPathPoints, positionOnOrbit } from '@/lib/orbit/geometry'

const COLOR_IDLE = '#c9d3de'
const COLOR_SELECTED = '#8fc3e6'

/** Small procedural bus + solar array model. Not a representation of any specific vehicle. */
function SpacecraftModel({ highlighted }: { highlighted: boolean }) {
  const body = highlighted ? COLOR_SELECTED : COLOR_IDLE
  return (
    <group>
      <mesh>
        <boxGeometry args={[0.012, 0.012, 0.016]} />
        <meshStandardMaterial color={body} metalness={0.6} roughness={0.35} />
      </mesh>
      {[-1, 1].map((s) => (
        <group key={s} position={[s * 0.022, 0, 0]}>
          <mesh>
            <boxGeometry args={[0.026, 0.0008, 0.011]} />
            <meshStandardMaterial color="#1d3550" metalness={0.3} roughness={0.5} emissive="#0b1a2a" />
          </mesh>
        </group>
      ))}
      <mesh position={[0, 0.009, 0]} rotation={[Math.PI, 0, 0]}>
        <coneGeometry args={[0.005, 0.004, 16, 1, true]} />
        <meshStandardMaterial color="#e6eaef" side={THREE.DoubleSide} />
      </mesh>
    </group>
  )
}

export function OrbitingSpacecraft({
  craft,
  simRef,
  selected,
  dimmed,
  showOrbit,
  onSelect,
}: {
  craft: GlobeSpacecraft
  simRef: MutableRefObject<number>
  selected: boolean
  dimmed: boolean
  showOrbit: boolean
  onSelect: (id: string) => void
}) {
  const group = useRef<THREE.Group>(null)
  const [hovered, setHovered] = useState(false)
  const path = useMemo(() => orbitPathPoints(craft.elements), [craft.elements])
  const tmp = useMemo(() => new THREE.Vector3(), [])

  useFrame(({ camera }) => {
    if (!group.current) return
    const p = positionOnOrbit(craft.elements, simRef.current)
    group.current.position.set(p[0], p[1], p[2])
    group.current.lookAt(tmp.set(0, 0, 0))
    // Keep the model legible regardless of zoom.
    const dist = camera.position.distanceTo(group.current.position)
    group.current.scale.setScalar(THREE.MathUtils.clamp(dist * 0.55, 0.35, 3))
  })

  const highlighted = selected || hovered

  return (
    <>
      {showOrbit ? (
        <Line
          points={path}
          color={selected ? COLOR_SELECTED : '#5d7186'}
          lineWidth={selected ? 1.6 : 0.8}
          transparent
          opacity={dimmed ? 0.18 : selected ? 0.95 : 0.5}
          dashed={craft.orbitProvenance !== 'verified'}
          dashSize={0.03}
          gapSize={0.02}
        />
      ) : null}
      <group
        ref={group}
        onClick={(e) => {
          e.stopPropagation()
          onSelect(craft.id)
        }}
        onPointerOver={(e) => {
          e.stopPropagation()
          setHovered(true)
          document.body.style.cursor = 'pointer'
        }}
        onPointerOut={() => {
          setHovered(false)
          document.body.style.cursor = ''
        }}
      >
        <SpacecraftModel highlighted={highlighted} />
        {/* Invisible, larger hit target for easier selection. */}
        <mesh visible={false}>
          <sphereGeometry args={[0.04, 8, 8]} />
        </mesh>
        {highlighted || !dimmed ? (
          <Html center distanceFactor={undefined} zIndexRange={[20, 0]} position={[0, 0.045, 0]} pointerEvents="none">
            <div
              className={`pointer-events-none flex flex-col items-center whitespace-nowrap font-mono text-[10px] leading-tight ${
                highlighted ? 'text-primary' : 'text-muted-foreground'
              }`}
            >
              <span>{craft.name}</span>
              {highlighted ? (
                <span className="uppercase tracking-wider text-degraded">
                  {craft.orbitProvenance === 'verified' ? 'verified orbit' : `${craft.orbitProvenance} orbit`}
                </span>
              ) : null}
            </div>
          </Html>
        ) : null}
      </group>
    </>
  )
}
