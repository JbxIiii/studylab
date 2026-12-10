import { ApiError } from '../api/client'

export function ErrorNotice({ error, title = 'Une erreur est survenue' }: { error: unknown; title?: string }) {
  const message = error instanceof ApiError ? error.message : 'Erreur inattendue.'
  return (
    <div role="alert" className="rounded-lg border border-danger/40 bg-danger/10 p-4">
      <p className="font-medium text-danger-text">{title}</p>
      <p className="mt-1 text-sm text-muted">{message}</p>
    </div>
  )
}
