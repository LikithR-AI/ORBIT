import type { Metadata } from 'next'
import { PageBody, PageHeader } from '@/components/shared/page'
import { RequireSpacecraft } from '@/components/shared/require-spacecraft'

export const metadata: Metadata = { title: 'Incident Explorer · ORBIT' }

export default function Page() {
  return (
    <PageBody>
      <PageHeader eyebrow="Incident Explorer" title="Incident intelligence" description="Correlated anomaly groups with severity, affected channels and subsystems, sample ranges and supporting evidence." />
      <RequireSpacecraft view="incidents" />
    </PageBody>
  )
}
