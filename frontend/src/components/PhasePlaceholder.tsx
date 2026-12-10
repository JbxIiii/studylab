import type { LucideIcon } from 'lucide-react'

interface PhasePlaceholderProps {
  icon: LucideIcon
  phase: number
  title: string
  children: string
}

/** État vide honnête : dit ce qui arrivera et à quelle phase, sans contenu fictif. */
export function PhasePlaceholder({ icon: Icon, phase, title, children }: PhasePlaceholderProps) {
  return (
    <section className="rounded-xl border border-dashed border-line bg-surface/60 px-6 py-12 text-center">
      <Icon className="mx-auto size-10 text-accent" aria-hidden="true" strokeWidth={1.5} />
      <h2 className="mt-4 text-lg font-semibold text-ink">{title}</h2>
      <p className="mx-auto mt-2 max-w-md text-muted">{children}</p>
      <p className="mt-5 inline-flex items-center rounded-full border border-line bg-raised px-3 py-1 font-mono text-xs text-muted">
        Prévu en phase {phase}
      </p>
    </section>
  )
}
