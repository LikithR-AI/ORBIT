export const AUTH_STORAGE_KEY = 'orbit.session'

export type LocalSession = {
  username: string
  token: string
  createdAt: string
  expiresAt: string
}

function storage(): Storage | null {
  return typeof window === 'undefined' ? null : window.sessionStorage
}

export function getLocalSession(): LocalSession | null {
  const store = storage()
  if (!store) return null
  try {
    const value = store.getItem(AUTH_STORAGE_KEY)
    if (!value) return null
    const session = JSON.parse(value) as LocalSession
    if (!session.username || !session.token) return null
    if (session.expiresAt && Date.parse(session.expiresAt) <= Date.now()) {
      store.removeItem(AUTH_STORAGE_KEY)
      return null
    }
    return session
  } catch {
    return null
  }
}

export function getAuthToken(): string | null {
  return getLocalSession()?.token ?? null
}

type AuthResponse = { token: string; username: string; expires_at: string }
type AuthErrorResponse = {
  error?: string | { code?: string; message?: string }
}

function authErrorMessage(payload: AuthErrorResponse | null, status: number): string {
  const error = payload?.error
  if (error && typeof error === 'object' && error.message) return error.message

  const code = typeof error === 'string' ? error : error?.code
  if (code === 'not_configured') {
    return 'The ORBIT backend is not configured on this website. Set ORBIT_API_URL in Vercel and redeploy.'
  }
  if (code === 'unreachable' || status === 502 || status === 504) {
    return 'The ORBIT backend cannot be reached. Check that the Render service is running and that Vercel ORBIT_API_URL is correct.'
  }
  if (code === 'AUTH_FAILED') {
    return 'Invalid username or password. If this is your first login after deployment, create the account once using “Create a new operator account”.'
  }
  if (code === 'AUTH_REGISTRATION_FAILED') {
    return 'This account could not be created. The username may already be registered, or the password does not meet the requirements.'
  }
  return `Authentication failed (HTTP ${status}).`
}

async function authRequest(path: 'login' | 'register', username: string, password: string): Promise<LocalSession> {
  const response = await fetch(`/api/orbit/auth/${path}`, {
    method: 'POST',
    headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: username.trim(), password }),
    cache: 'no-store',
  })
  const payload = await response.json().catch(() => null) as (AuthResponse & AuthErrorResponse) | null
  if (!response.ok || !payload?.token) {
    throw new Error(authErrorMessage(payload, response.status))
  }
  const session: LocalSession = {
    username: payload.username,
    token: payload.token,
    createdAt: new Date().toISOString(),
    expiresAt: payload.expires_at,
  }
  storage()?.setItem(AUTH_STORAGE_KEY, JSON.stringify(session))
  return session
}

export function loginUser(username: string, password: string) {
  return authRequest('login', username, password)
}

export function registerUser(username: string, password: string) {
  return authRequest('register', username, password)
}

export async function clearLocalSession() {
  const token = getAuthToken()
  if (token) {
    await fetch('/api/orbit/auth/logout', {
      method: 'POST',
      headers: { Accept: 'application/json', 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: '{}',
      cache: 'no-store',
    }).catch(() => undefined)
  }
  storage()?.removeItem(AUTH_STORAGE_KEY)
}
