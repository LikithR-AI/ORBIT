'use client'

import { Suspense, useState, type FormEvent } from 'react'
import { useRouter, useSearchParams } from 'next/navigation'
import { loginUser, registerUser } from '@/lib/auth'

export default function LoginPage() {
  return (
    <Suspense fallback={<main className="login-background flex min-h-dvh items-center justify-center px-4 py-10"><p className="font-mono text-xs text-muted-foreground">Loading secure access…</p></main>}>
      <LoginForm />
    </Suspense>
  )
}

function LoginForm() {
  const router = useRouter()
  const params = useSearchParams()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!username.trim() || !password) {
      setError('Enter both username and password.')
      return
    }
    if (mode === 'register' && password.length < 10) {
      setError('Use a password with at least 10 characters, including a number.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      if (mode === 'register') await registerUser(username, password)
      else await loginUser(username, password)
      router.replace(params.get('next') || '/')
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Authentication failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="login-background flex min-h-dvh items-center justify-center px-4 py-10">
      <section className="glass-panel w-full max-w-md rounded-2xl p-6 sm:p-8" aria-labelledby="login-title">
        <div className="mb-8 flex items-center gap-3">
          <span className="flex size-9 items-center justify-center rounded-full border border-primary/35 bg-primary/10 text-primary"><span className="size-2 rounded-full bg-primary" /></span>
          <div><p className="font-mono text-sm font-semibold tracking-[0.3em]">ORBIT</p><p className="font-mono text-[10px] uppercase tracking-[0.16em] text-muted-foreground">Mission workspace</p></div>
        </div>
        <p className="section-kicker">Access</p>
        <h1 id="login-title" className="mt-2 text-3xl font-medium tracking-[-0.03em]">Sign in</h1>
        <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{mode === 'login' ? 'Sign in to open the ORBIT mission workspace.' : 'Create an operator account for this ORBIT installation.'}</p>
        <form onSubmit={submit} className="mt-6 flex flex-col gap-4">
          <label className="flex flex-col gap-1.5 text-sm">Username or email<input autoComplete="username" value={username} onChange={event => setUsername(event.target.value)} className="glass-control h-10 rounded-md border px-3 text-sm outline-none" required /></label>
          <label className="flex flex-col gap-1.5 text-sm">Password<input type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} minLength={mode === 'register' ? 10 : undefined} value={password} onChange={event => setPassword(event.target.value)} className="glass-control h-10 rounded-md border px-3 text-sm outline-none" required /><span className="text-xs text-muted-foreground">At least 10 characters and one number for new accounts.</span></label>
          <button type="submit" disabled={busy} className="mt-1 h-10 rounded-md bg-primary px-4 text-sm font-medium text-primary-foreground hover:bg-primary/80 disabled:cursor-not-allowed disabled:opacity-50">{busy ? 'Working…' : mode === 'login' ? 'Sign in securely' : 'Create account'}</button>
          {error ? <p role="alert" className="text-sm text-critical">{error}</p> : null}
        </form>
        <button type="button" onClick={() => { setMode(mode === 'login' ? 'register' : 'login'); setError(null) }} className="mt-4 text-sm text-primary hover:underline">{mode === 'login' ? 'Create a new operator account' : 'Already registered? Sign in'}</button>
        <p className="mt-6 border-t border-border/70 pt-4 text-xs leading-relaxed text-degraded">Passwords are hashed in the backend database. Session tokens are short-lived and kept in session storage for this local MVP; use an approved identity provider and HTTPS before operational deployment.</p>
      </section>
    </main>
  )
}
