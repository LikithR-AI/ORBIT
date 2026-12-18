import type { NextRequest } from 'next/server'

/**
 * Same-origin pass-through to the existing Python ORBIT REST API.
 * It forwards GET requests only and never generates or substitutes data.
 * ORBIT_API_URL may override the local development default.
 */
const SEGMENT = /^[A-Za-z0-9._~-]+$/

export async function GET(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const configuredBase = process.env.ORBIT_API_URL ?? 'http://127.0.0.1:8000'
  const normalizedBase = configuredBase.replace(/\/+$/, '')
  const base = normalizedBase.endsWith('/api/v1') ? normalizedBase : `${normalizedBase}/api/v1`

  const { path } = await params
  if (!path.every((s) => SEGMENT.test(s) && s !== '.' && s !== '..')) {
    return Response.json({ error: 'invalid_path' }, { status: 400 })
  }

  const target = new URL(`${base.replace(/\/+$/, '')}/${path.join('/')}`)
  req.nextUrl.searchParams.forEach((v, k) => target.searchParams.append(k, v))

  try {
    const upstream = await fetch(target, {
      headers: { Accept: 'application/json' },
      cache: 'no-store',
      signal: AbortSignal.timeout(15_000),
    })
    return new Response(await upstream.text(), {
      status: upstream.status,
      headers: { 'Content-Type': upstream.headers.get('Content-Type') ?? 'application/json' },
    })
  } catch {
    return Response.json({ error: 'unreachable' }, { status: 502 })
  }
}
