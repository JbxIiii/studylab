import { CircleAlert, CircleCheck, CircleX, LoaderCircle } from 'lucide-react'

import { useHealth } from '../api/health'

interface CheckRowProps {
  label: string
  ok: boolean
  detail: string
  /** Un manque non bloquant s'affiche en orange plutôt qu'en rouge. */
  optional?: boolean
}

function CheckRow({ label, ok, detail, optional = false }: CheckRowProps) {
  const Icon = ok ? CircleCheck : optional ? CircleAlert : CircleX
  const color = ok ? 'text-ok' : optional ? 'text-warn' : 'text-danger-text'
  return (
    <li className="flex items-start gap-3 py-3">
      <Icon className={`mt-0.5 size-5 shrink-0 ${color}`} aria-hidden="true" />
      <div className="min-w-0">
        <p className="font-medium text-ink">
          {label}
          <span className="sr-only"> : {ok ? 'opérationnel' : 'à vérifier'}</span>
        </p>
        <p className="text-sm text-muted">{detail}</p>
      </div>
    </li>
  )
}

export function SystemStatusCard() {
  const health = useHealth()

  return (
    <section
      aria-labelledby="system-status-title"
      className="rounded-xl border border-line bg-surface p-6"
    >
      <h2 id="system-status-title" className="text-lg font-semibold text-ink">
        État du système
      </h2>

      {health.isPending && (
        <p className="mt-4 flex items-center gap-2 text-muted">
          <LoaderCircle className="size-4 animate-spin" aria-hidden="true" /> Vérification…
        </p>
      )}

      {health.isError && (
        <div className="mt-4 rounded-lg border border-danger/40 bg-danger/10 p-4">
          <p className="font-medium text-danger-text">L’API ne répond pas.</p>
          <p className="mt-1 text-sm text-muted">
            Lance l’application avec <code className="font-mono text-ink">python scripts/dev.py</code>{' '}
            depuis le dossier du projet.
          </p>
        </div>
      )}

      {health.isSuccess && (
        <ul className="mt-2 divide-y divide-line">
          <CheckRow
            label="API"
            ok
            detail={`${health.data.app} ${health.data.version}`}
          />
          <CheckRow
            label="Base de données"
            ok={health.data.database.ok && health.data.database.schema_up_to_date}
            detail={
              health.data.database.ok
                ? `${health.data.database.dialect}, schéma ${health.data.database.schema_up_to_date ? 'à jour' : 'à migrer'} (${health.data.database.schema_revision ?? 'aucun'})`
                : 'Connexion impossible'
            }
          />
          <CheckRow
            label="Worker"
            ok={health.data.worker.alive}
            detail={
              health.data.worker.alive
                ? 'Actif : les tâches de fond seront traitées'
                : 'Arrêté : les extractions ne seront pas traitées'
            }
          />
          <CheckRow
            label="Pandoc"
            ok={health.data.tools.pandoc}
            optional
            detail={
              health.data.tools.pandoc
                ? 'Installé : conversion des DOCX avec leurs équations'
                : 'Absent : nécessaire à partir de la phase 2 (DOCX)'
            }
          />
          <CheckRow
            label="Tesseract"
            ok={health.data.tools.tesseract}
            optional
            detail={
              health.data.tools.tesseract
                ? 'Installé : OCR des pages scannées'
                : 'Absent : nécessaire en phase 8 (OCR)'
            }
          />
        </ul>
      )}
    </section>
  )
}
