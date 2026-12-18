import type { Metadata } from 'next'
import { FleetEnvironment } from '@/components/fleet/fleet-environment'

export const metadata: Metadata = { title: 'Earth & Fleet Environment · ORBIT' }

export default function FleetPage() {
  return (
    <div className="h-full">
      <h1 className="sr-only">Earth and fleet environment</h1>
      <FleetEnvironment />
    </div>
  )
}
