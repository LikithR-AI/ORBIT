import type { Metadata } from 'next'
import { SatelliteRegistryView } from '@/components/satellites/satellite-registry-view'

export const metadata: Metadata = { title: 'Satellite Registry · ORBIT' }

export default function SatelliteRegistryPage() {
  return <SatelliteRegistryView />
}
