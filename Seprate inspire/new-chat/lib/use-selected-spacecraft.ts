'use client'

import { usePathname, useRouter, useSearchParams } from 'next/navigation'
import { useCallback } from 'react'

/** The selected spacecraft lives in the URL (?sc=) so every view is shareable. */
export function useSelectedSpacecraft() {
  const params = useSearchParams()
  const router = useRouter()
  const pathname = usePathname()
  const selectedId = params.get('sc')

  const setSelectedId = useCallback(
    (id: string | null) => {
      const next = new URLSearchParams(params.toString())
      if (id) next.set('sc', id)
      else next.delete('sc')
      const qs = next.toString()
      router.replace(qs ? `${pathname}?${qs}` : pathname, { scroll: false })
    },
    [params, pathname, router],
  )

  return { selectedId, setSelectedId }
}

export function withSelection(href: string, selectedId: string | null) {
  return selectedId ? `${href}?sc=${encodeURIComponent(selectedId)}` : href
}
