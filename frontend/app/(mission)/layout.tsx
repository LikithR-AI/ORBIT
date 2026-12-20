import { Suspense, type ReactNode } from 'react'
import { AppShell } from '@/components/shell/app-shell'
import { AuthGate } from '@/components/auth/auth-gate'

export default function MissionLayout({ children }: { children: ReactNode }) {
  return (
    <Suspense>
      <AuthGate><AppShell>{children}</AppShell></AuthGate>
    </Suspense>
  )
}
