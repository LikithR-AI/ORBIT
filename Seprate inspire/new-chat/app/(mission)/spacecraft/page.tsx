import type { Metadata } from 'next'
import { PageBody, PageHeader } from '@/components/shared/page'
import { RequireSpacecraft } from '@/components/shared/require-spacecraft'

export const metadata: Metadata = { title: 'Spacecraft Workspace · ORBIT' }

export default function Page() {
  return (
    <PageBody>
      <PageHeader eyebrow="Spacecraft Workspace" title="Individual spacecraft" description="Identification, subsystem status and analysis summary for the selected spacecraft." />
      <RequireSpacecraft view="spacecraft" />
    </PageBody>
  )
}
