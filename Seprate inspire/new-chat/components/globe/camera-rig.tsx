'use client'

import { CameraControls } from '@react-three/drei'
import { useFrame } from '@react-three/fiber'
import { type MutableRefObject, useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import { type GlobeSpacecraft, positionOnOrbit } from '@/lib/orbit/geometry'

export const HOME_POSITION: [number, number, number] = [2.2, 1.2, 2.6]

export function CameraRig({
  focus,
  simRef,
  resetSignal,
}: {
  focus: GlobeSpacecraft | null
  simRef: MutableRefObject<number>
  resetSignal: number
}) {
  const controls = useRef<CameraControls>(null)
  const offset = useMemo(() => new THREE.Vector3(), [])
  const cam = useMemo(() => new THREE.Vector3(), [])
  const tgt = useMemo(() => new THREE.Vector3(), [])
  const transitioning = useRef(false)

  // Fly to the focused spacecraft, or back to the fleet view.
  useEffect(() => {
    const c = controls.current
    if (!c) return
    if (focus) {
      const p = new THREE.Vector3(...positionOnOrbit(focus.elements, simRef.current))
      const out = p.clone().normalize().multiplyScalar(0.35)
      const side = new THREE.Vector3(0, 1, 0).cross(p).normalize().multiplyScalar(0.18)
      const camPos = p.clone().add(out).add(side)
      transitioning.current = true
      c.minDistance = 0.08
      c.setLookAt(camPos.x, camPos.y, camPos.z, p.x, p.y, p.z, true).then(() => {
        transitioning.current = false
      })
    } else {
      transitioning.current = false
      c.minDistance = 1.25
      c.setLookAt(...HOME_POSITION, 0, 0, 0, true)
    }
  }, [focus, simRef])

  useEffect(() => {
    if (resetSignal === 0) return
    const c = controls.current
    if (!c) return
    c.minDistance = 1.25
    c.setLookAt(...HOME_POSITION, 0, 0, 0, true)
  }, [resetSignal])

  // Follow the focused spacecraft while preserving the user's relative viewpoint.
  useFrame(() => {
    const c = controls.current
    if (!c || !focus || transitioning.current) return
    c.getPosition(cam)
    c.getTarget(tgt)
    offset.copy(cam).sub(tgt)
    const p = positionOnOrbit(focus.elements, simRef.current)
    c.setLookAt(p[0] + offset.x, p[1] + offset.y, p[2] + offset.z, p[0], p[1], p[2], false)
  })

  return (
    <CameraControls
      ref={controls}
      makeDefault
      minDistance={1.25}
      maxDistance={14}
      smoothTime={0.6}
      draggingSmoothTime={0.15}
    />
  )
}
