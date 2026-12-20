'use client'

import { FormEvent, useState } from 'react'
import { getAuthToken } from '@/lib/auth'

type Props = { onRegistered: () => void }

const initial = {
  spacecraftId: '',
  name: '',
  operator: '',
  mission: '',
  spacecraftType: '',
  description: '',
  altitudeKm: '',
  inclinationDeg: '',
  channels: '',
}

const EXAMPLES = [
  {
    label: 'ISRO demonstration · Earth observation',
    values: {
      spacecraftId: 'ISRO-DEMO-EOS-01', name: 'ISRO Earth Observer Demo', operator: 'ISRO (demonstration)',
      mission: 'Synthetic Earth-observation registration example', spacecraftType: 'Earth observation',
      description: 'Clearly labelled demonstration profile for testing the registry. Not an operational spacecraft record.',
      altitudeKm: '600', inclinationDeg: '97.8', channels: 'EPS-BUS-V, TCS-PANEL-T, ADCS-GYRO-X',
    },
  },
  {
    label: 'Communications demonstration',
    values: {
      spacecraftId: 'ISRO-DEMO-COMMS-01', name: 'ORBIT Communications Demo', operator: 'ORBIT (demonstration)',
      mission: 'Synthetic communications registration example', spacecraftType: 'Communications',
      description: 'Clearly labelled demonstration profile for testing a second satellite registration.',
      altitudeKm: '36000', inclinationDeg: '0', channels: 'EPS-BUS-V, COMMS-RF-PWR, TCS-PANEL-T',
    },
  },
]

export function SatelliteRegistrationForm({ onRegistered }: Props) {
  const [form, setForm] = useState(initial)
  const [status, setStatus] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  const update = (key: keyof typeof initial, value: string) => setForm(current => ({ ...current, [key]: value }))

  const loadExample = (index: string) => {
    if (!index) return
    const example = EXAMPLES[Number(index)]
    if (example) setForm(example.values)
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitting(true)
    setStatus(null)
    setError(null)
    const channels = form.channels
      .split(',')
      .map(value => value.trim())
      .filter(Boolean)
      .map(channelId => ({ channel_id: channelId, name: channelId }))
    const orbit = form.altitudeKm && form.inclinationDeg
      ? {
          altitude_km: Number(form.altitudeKm),
          inclination_deg: Number(form.inclinationDeg),
          provenance: 'operator_supplied',
        }
      : undefined
    try {
      const response = await fetch('/api/orbit/spacecraft', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
          ...(getAuthToken() ? { Authorization: `Bearer ${getAuthToken()}` } : {}),
        },
        body: JSON.stringify({
          spacecraft_id: form.spacecraftId,
          name: form.name,
          operator: form.operator,
          mission: form.mission || undefined,
          spacecraft_type: form.spacecraftType || undefined,
          description: form.description || undefined,
          orbit,
          channels,
        }),
      })
      const payload = await response.json().catch(() => null)
      if (!response.ok) {
        throw new Error(payload?.error?.message ?? 'Satellite registration failed.')
      }
      setForm(initial)
      setStatus('Satellite metadata registered. Telemetry is not connected yet.')
      onRegistered()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Satellite registration failed.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section aria-labelledby="register-satellite-title" className="rounded-md border border-border/70 bg-background/30 p-3">
      <div className="mb-3 flex flex-col gap-1">
        <h2 id="register-satellite-title" className="font-mono text-[11px] uppercase tracking-[0.14em] text-muted-foreground">
          Add satellite profile
        </h2>
        <label className="flex flex-col gap-1 text-[11px] text-muted-foreground">
          Start from a safe demo example
          <select defaultValue="" onChange={event => loadExample(event.target.value)} className="glass-control rounded-md border px-2 py-1.5 text-xs">
            <option value="">Choose an example…</option>
            {EXAMPLES.map((example, index) => <option key={example.label} value={index}>{example.label}</option>)}
          </select>
        </label>
        <p className="mt-2 text-[10px] leading-relaxed text-degraded">Examples are synthetic demonstration profiles. Replace the values with approved operator metadata before using this for an operational catalog.</p>
        <p className="text-xs leading-relaxed text-muted-foreground">
          Register operator-supplied metadata. This does not upload telemetry or issue commands.
        </p>
      </div>
      <form onSubmit={submit} className="flex flex-col gap-2">
        <Field label="Spacecraft ID *" value={form.spacecraftId} onChange={value => update('spacecraftId', value)} placeholder="INSAT-EXAMPLE-01" required />
        <Field label="Display name *" value={form.name} onChange={value => update('name', value)} placeholder="My ISRO satellite" required />
        <Field label="Operator *" value={form.operator} onChange={value => update('operator', value)} placeholder="ISRO" required />
        <Field label="Mission" value={form.mission} onChange={value => update('mission', value)} placeholder="Mission name" />
        <Field label="Spacecraft type" value={form.spacecraftType} onChange={value => update('spacecraftType', value)} placeholder="Earth observation" />
        <Field label="Orbit altitude (km)" value={form.altitudeKm} onChange={value => update('altitudeKm', value)} placeholder="Optional" type="number" min="0" />
        <Field label="Inclination (deg)" value={form.inclinationDeg} onChange={value => update('inclinationDeg', value)} placeholder="Optional" type="number" min="0" />
        <Field label="Channel IDs" value={form.channels} onChange={value => update('channels', value)} placeholder="EPS-BUS-V, TCS-PANEL-T" />
        <label className="flex flex-col gap-1 text-[11px] text-muted-foreground">
          Description
          <textarea value={form.description} onChange={event => update('description', event.target.value)} rows={2} className="rounded-md border border-border bg-background px-2 py-1.5 text-xs text-foreground outline-none focus:border-primary" placeholder="Operator-supplied notes" />
        </label>
        <button type="submit" disabled={submitting} className="mt-1 rounded-md border border-primary/50 bg-primary/10 px-3 py-2 text-xs font-medium text-primary hover:bg-primary/20 disabled:opacity-50">
          {submitting ? 'Registering…' : 'Register satellite'}
        </button>
        {status ? <p role="status" className="text-xs text-healthy">{status}</p> : null}
        {error ? <p role="alert" className="text-xs text-critical">{error}</p> : null}
      </form>
    </section>
  )
}

function Field({ label, value, onChange, placeholder, required, type = 'text', min }: { label: string; value: string; onChange: (value: string) => void; placeholder?: string; required?: boolean; type?: string; min?: string }) {
  return (
    <label className="flex flex-col gap-1 text-[11px] text-muted-foreground">
      {label}
      <input required={required} type={type} min={min} value={value} onChange={event => onChange(event.target.value)} placeholder={placeholder} className="rounded-md border border-border bg-background px-2 py-1.5 text-xs text-foreground outline-none focus:border-primary" />
    </label>
  )
}
