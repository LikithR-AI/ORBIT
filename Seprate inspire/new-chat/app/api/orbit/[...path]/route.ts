import type { NextRequest } from 'next/server'

/**
 * Same-origin pass-through to the existing Python ORBIT REST API.
 * It forwards GET requests only and never generates or substitutes data.
 */
const SEGMENT = /^[A-Za-z0-9._~-]+$/

export async function GET(req: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const base = process.env.ORBIT_API_URL
  if (!base) {
    return Response.json({ error: 'not_configured' }, { status: 503 })
  }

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
