'use client'

import { Check, ChevronDown } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { cn } from '@/lib/utils'

export interface GlassSelectOption {
  value: string
  label: string
}

export function GlassSelect({
  value,
  options,
  onChange,
  ariaLabel,
  disabled = false,
  className,
  placement = 'bottom',
}: {
  value: string
  options: GlassSelectOption[]
  onChange: (value: string) => void
  ariaLabel: string
  disabled?: boolean
  className?: string
  placement?: 'top' | 'bottom'
}) {
  const [open, setOpen] = useState(false)
  const rootRef = useRef<HTMLDivElement>(null)
  const selected = options.find((option) => option.value === value) ?? options[0]

  useEffect(() => {
    const closeOnOutsidePointer = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false)
    }
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('pointerdown', closeOnOutsidePointer)
    document.addEventListener('keydown', closeOnEscape)
    return () => {
      document.removeEventListener('pointerdown', closeOnOutsidePointer)
      document.removeEventListener('keydown', closeOnEscape)
    }
  }, [])

  return (
    <div ref={rootRef} className={cn('glass-select-root', className)}>
      <button
        type="button"
        className="glass-select-trigger"
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={ariaLabel}
        disabled={disabled}
        onClick={() => setOpen((current) => !current)}
      >
        <span className="truncate">{selected?.label ?? 'Select option'}</span>
        <ChevronDown className={cn('size-3.5 shrink-0 text-primary transition-transform', open && 'rotate-180')} aria-hidden />
      </button>
      {open && !disabled ? (
        <div className={cn('glass-select-menu', placement === 'top' && 'opens-up')} role="listbox" aria-label={ariaLabel}>
          {options.map((option) => {
            const active = option.value === value
            return (
              <button
                key={option.value}
                id={`${ariaLabel}-${option.value}`}
                type="button"
                role="option"
                aria-selected={active}
                className={cn('glass-select-option', active && 'is-selected')}
                onClick={() => {
                  onChange(option.value)
                  setOpen(false)
                }}
              >
                <span className="truncate">{option.label}</span>
                {active ? <Check className="size-3.5 shrink-0 text-primary" aria-hidden /> : null}
              </button>
            )
          })}
        </div>
      ) : null}
    </div>
  )
}
