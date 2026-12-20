'use client'

import { useEffect, useState, type ReactNode } from 'react'
import { usePathname, useRouter } from 'next/navigation'
import { getLocalSession } from '@/lib/auth'

export function AuthGate({ children }: { children: ReactNode }) {
  const router = useRouter()
  const pathname = usePathname()
  const [ready, setReady] = useState(false)

  useEffect(() => {
    if (getLocalSession()?.token) {
      setReady(true)
      return
    }
    router.replace(`/login?next=${encodeURIComponent(pathname)}`)
  }, [pathname, router])

  if (!ready) {
    return <div className="flex min-h-dvh items-center justify-center font-mono text-xs text-muted-foreground">Checking local session…</div>
  }
  return children
}
