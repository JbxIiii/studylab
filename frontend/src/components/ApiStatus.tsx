import { type SystemState, systemState, useHealth } from '../api/health'

const LABELS: Record<SystemState, string> = {
  loading: 'Connexion à l’API…',
  ok: 'Système opérationnel',
  degraded: 'Système partiel',
  offline: 'API injoignable',
}

const DOTS: Record<SystemState, string> = {
  loading: 'bg-muted animate-pulse',
  ok: 'bg-ok',
  degraded: 'bg-warn',
  offline: 'bg-danger',
}

/** Pastille d'état affichée en bas de la navigation. */
export function ApiStatus() {
  const health = useHealth()
  const state = systemState(health)
  return (
    <div className="flex items-center gap-2 text-sm text-muted" role="status" aria-live="polite">
      <span className={`size-2.5 rounded-full ${DOTS[state]}`} aria-hidden="true" />
      <span>{LABELS[state]}</span>
    </div>
  )
}
