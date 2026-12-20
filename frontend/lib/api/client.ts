import { PROXY_PREFIX } from './endpoints'
import { ContractError } from './parse'
import { getAuthToken } from '@/lib/auth'

export type ApiErrorKind = 'not_configured' | 'unreachable' | 'not_found' | 'http' | 'contract'

export class OrbitApiError extends Error {
  constructor(
    public kind: ApiErrorKind,
    message: string,
    public status?: number,
  ) {
    super(message)
    this.name = 'OrbitApiError'
  }
}

export async function orbitFetch<T>(path: string, parse: (data: unknown) => T): Promise<T> {
  let res: Response
  try {
    const headers: Record<string, string> = { Accept: 'application/json' }
    const token = getAuthToken()
    if (token) headers.Authorization = `Bearer ${token}`
    res = await fetch(`${PROXY_PREFIX}${path}`, { headers })
  } catch {
    throw new OrbitApiError('unreachable', 'The ORBIT API proxy could not be reached.')
  }

  let body: unknown = null
  const text = await res.text()
  if (text) {
    try {
      body = JSON.parse(text)
    } catch {
      if (res.ok) throw new OrbitApiError('contract', 'The API returned a non-JSON response.', res.status)
    }
  }

  if (!res.ok) {
    const code = typeof body === 'object' && body !== null ? (body as Record<string, unknown>).error : null
    if (code === 'not_configured') {
      throw new OrbitApiError('not_configured', 'ORBIT_API_URL is not configured for this deployment.', res.status)
    }
    if (code === 'unreachable' || res.status === 502 || res.status === 504) {
      throw new OrbitApiError('unreachable', 'The ORBIT API did not respond.', res.status)
    }
    if (res.status === 404) {
      throw new OrbitApiError('not_found', `Endpoint ${path} is not available on the ORBIT API.`, 404)
    }
    throw new OrbitApiError('http', `The ORBIT API responded with HTTP ${res.status}.`, res.status)
  }

  try {
    return parse(body)
  } catch (err) {
    if (err instanceof ContractError) {
      throw new OrbitApiError('contract', `Response from ${path} did not match the expected contract: ${err.message}`)
    }
    throw err
  }
}
