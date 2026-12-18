import type { Metadata } from 'next'
import { PageBody, PageHeader } from '@/components/shared/page'
import { RequireSpacecraft } from '@/components/shared/require-spacecraft'

export const metadata: Metadata = { title: 'Spacecraft Health · ORBIT' }

export default function Page() {
  return (
    <PageBody>
      <PageHeader eyebrow="Spacecraft Health" title="Subsystem health" description="Overall and EPS, TCS, ADCS and COMMS status with the reasons behind every assessment. Missing information is reported as UNKNOWN." />
      <RequireSpacecraft view="health" />
    </PageBody>
  )
}
