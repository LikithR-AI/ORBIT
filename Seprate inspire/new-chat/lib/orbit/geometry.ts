import type { OrbitalElements, Provenance, Spacecraft } from '@/lib/api/types'

export const EARTH_RADIUS_KM = 6371
const MU_EARTH = 398_600.4418 // km^3 / s^2
const DEG = Math.PI / 180

export type Vec3 = [number, number, number]

/**
 * Scene frame is Earth-fixed with +Y = north pole, lon 0 on +X and lon +90E on -Z,
 * matching three.js SphereGeometry UVs for an equirectangular texture.
 */
export function latLonToVector(latDeg: number, lonDeg: number, radius = 1): Vec3 {
  const lat = latDeg * DEG
  const lon = lonDeg * DEG
  return [radius * Math.cos(lat) * Math.cos(lon), radius * Math.sin(lat), -radius * Math.cos(lat) * Math.sin(lon)]
}

/**
 * Approximate subsolar point (low-precision solar ephemeris, ~0.1 deg),
 * used only to light the day/night terminator.
 */
export function subsolarPoint(date: Date): { lat: number; lon: number } {
  const n = date.getTime() / 86_400_000 - 10_957.5
  const L = (280.46 + 0.9856474 * n) % 360
  const g = ((357.528 + 0.9856003 * n) % 360) * DEG
  const lambda = (L + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * DEG
  const eps = (23.439 - 0.0000004 * n) * DEG
  const dec = Math.asin(Math.sin(eps) * Math.sin(lambda))
  const ra = Math.atan2(Math.cos(eps) * Math.sin(lambda), Math.cos(lambda))
  const gmstDeg = (((18.697374558 + 24.06570982441908 * n) % 24) + 24) % 24 * 15
  let lon = ra / DEG - gmstDeg
  lon = ((((lon + 180) % 360) + 360) % 360) - 180
  return { lat: dec / DEG, lon }
}

export function orbitalPeriodSeconds(altitudeKm: number) {
  const a = EARTH_RADIUS_KM + altitudeKm
  return 2 * Math.PI * Math.sqrt((a * a * a) / MU_EARTH)
}

/** Circular-orbit position in scene units (Earth radius = 1). */
export function positionOnOrbit(el: OrbitalElements, simSeconds: number): Vec3 {
  const r = (EARTH_RADIUS_KM + el.altitudeKm) / EARTH_RADIUS_KM
  const u = el.phaseDeg * DEG + (2 * Math.PI * simSeconds) / orbitalPeriodSeconds(el.altitudeKm)
  return orbitPoint(el, r, u)
}

function orbitPoint(el: OrbitalElements, r: number, u: number): Vec3 {
  const O = el.raanDeg * DEG
  const i = el.inclinationDeg * DEG
  const cu = Math.cos(u)
  const su = Math.sin(u)
  const x = r * (Math.cos(O) * cu - Math.sin(O) * su * Math.cos(i))
  const y = r * (Math.sin(O) * cu + Math.cos(O) * su * Math.cos(i))
  const z = r * (su * Math.sin(i))
  // inertial-style (z north) -> scene (y north)
  return [x, z, -y]
}

export function orbitPathPoints(el: OrbitalElements, segments = 256): Vec3[] {
  const r = (EARTH_RADIUS_KM + el.altitudeKm) / EARTH_RADIUS_KM
  return Array.from({ length: segments + 1 }, (_, k) => orbitPoint(el, r, (k / segments) * Math.PI * 2))
}

function hash(str: string) {
  let h = 2166136261
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return () => {
    h = Math.imul(h ^ (h >>> 15), 2246822507)
    h = Math.imul(h ^ (h >>> 13), 3266489909)
    h ^= h >>> 16
    return (h >>> 0) / 4294967296
  }
}

/**
 * Deterministic placeholder geometry derived from the spacecraft ID only.
 * It conveys nothing about where any real vehicle is.
 */
export function illustrativeElements(id: string): OrbitalElements {
  const rnd = hash(id)
  return {
    altitudeKm: Math.round(480 + rnd() * 900),
    inclinationDeg: Math.round(rnd() * 98),
    raanDeg: Math.round(rnd() * 360),
    phaseDeg: Math.round(rnd() * 360),
  }
}

export interface GlobeSpacecraft {
  id: string
  name: string
  elements: OrbitalElements
  orbitProvenance: Provenance
}

export function toGlobeSpacecraft(sc: Spacecraft): GlobeSpacecraft {
  if (sc.orbit) {
    const { provenance, ...elements } = sc.orbit
    return { id: sc.id, name: sc.name, elements, orbitProvenance: provenance }
  }
  return { id: sc.id, name: sc.name, elements: illustrativeElements(sc.id), orbitProvenance: 'illustrative' }
}

export const REFERENCE_REGIMES: { label: string; altitudeKm: number; inclinationDeg: number }[] = [
  { label: 'LEO 550 km', altitudeKm: 550, inclinationDeg: 0 },
  { label: 'MEO 20,200 km', altitudeKm: 20_200, inclinationDeg: 0 },
  { label: 'GEO 35,786 km', altitudeKm: 35_786, inclinationDeg: 0 },
]
