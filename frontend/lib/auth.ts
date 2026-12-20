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

async function authRequest(path: 'login' | 'register', username: string, password: string): Promise<LocalSession> {
  const response = await fetch(`/api/orbit/auth/${path}`, {
    method: 'POST',
    headers: { Accept: 'application/json', 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: username.trim(), password }),
    cache: 'no-store',
  })
  const payload = await response.json().catch(() => null) as AuthResponse & { error?: { message?: string } } | null
  if (!response.ok || !payload?.token) {
    throw new Error(payload?.error?.message ?? 'Authentication failed.')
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
