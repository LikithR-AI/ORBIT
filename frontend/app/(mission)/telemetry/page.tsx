import type { Metadata } from 'next'
import { PageBody, PageHeader } from '@/components/shared/page'
import { RequireSpacecraft } from '@/components/shared/require-spacecraft'

export const metadata: Metadata = { title: 'Telemetry Analysis · ORBIT' }

export default function Page() {
  return (
    <PageBody>
      <PageHeader eyebrow="Telemetry Analysis" title="Channel telemetry" description="Original and normalized values are plotted separately, by sample index, with detector anomaly intervals shaded." />
      <RequireSpacecraft view="telemetry" />
    </PageBody>
  )
}
