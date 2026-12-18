import type { Metadata } from 'next'
import { PageBody, PageHeader } from '@/components/shared/page'
import { RequireSpacecraft } from '@/components/shared/require-spacecraft'

export const metadata: Metadata = { title: 'Reasoning & Investigation · ORBIT' }

export default function Page() {
  return (
    <PageBody>
      <PageHeader eyebrow="Reasoning & Investigation" title="Transparent investigation workspace" description="Output of ORBIT's deterministic, rule-based reasoning engine: patterns, detections, evidence strength, limitations and suggested investigations. It is not a language model." />
      <RequireSpacecraft view="reasoning" />
    </PageBody>
  )
}
