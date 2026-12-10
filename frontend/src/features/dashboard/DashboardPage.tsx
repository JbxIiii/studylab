import { FileUp, Library } from 'lucide-react'
import { Link } from 'react-router'

import { useDashboard } from '../../api/documents'
import type { DocumentType, FileFormat } from '../../api/types'
import { PageHeader } from '../../components/PageHeader'
import { SystemStatusCard } from '../../components/SystemStatusCard'
import { DOC_TYPE_LABELS, FORMAT_LABELS, formatBytes } from '../../lib/labels'
import { buttonClass } from '../../lib/ui'

const PHASES = [
  { n: 0, title: 'Socle', detail: 'API, base, worker, navigation' },
  { n: 1, title: 'Import et bibliothèque', detail: 'Empreinte SHA-256, originaux immuables' },
  { n: 2, title: 'Extraction', detail: 'PDF, DOCX, HTML, TXT, Markdown' },
  { n: 3, title: 'Revue et doublons', detail: 'Validation humaine, corrections en surcouche' },
  { n: 4, title: 'Référentiel et classement', detail: 'Semestres, matières, chapitres' },
  { n: 5, title: 'Cours, exercices et complétude', detail: 'Provenance de chaque contenu' },
  { n: 6, title: 'Assistant IA', detail: 'Claude ou ChatGPT, réponses citées' },
  { n: 7, title: 'Progression et tableau de bord', detail: "Tentatives, carnet d'erreurs, notes" },
  { n: 8, title: 'Consolidation', detail: 'OCR, sauvegardes, PostgreSQL' },
]

const CURRENT_PHASE = 1

export function DashboardPage() {
  return (
    <>
      <PageHeader
        title="Tableau de bord"
        description="Le tableau de bord complet arrive en phase 7. Pour l’instant, il montre la bibliothèque, l’état du système et l’avancement du projet."
      />
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <div className="space-y-6">
          <LibraryCard />
          <SystemStatusCard />
        </div>

        <section aria-labelledby="roadmap-title" className="rounded-xl border border-line bg-surface p-6">
          <h2 id="roadmap-title" className="text-lg font-semibold text-ink">
            Avancement du projet
          </h2>
          <ol className="mt-4 space-y-1">
            {PHASES.map(({ n, title, detail }) => {
              const current = n === CURRENT_PHASE
              return (
                <li
                  key={n}
                  aria-current={current ? 'step' : undefined}
                  className={`flex items-start gap-3 rounded-lg px-3 py-2 ${current ? 'bg-accent/15' : ''}`}
                >
                  <span
                    className={`mt-0.5 grid size-6 shrink-0 place-items-center rounded-full font-mono text-xs ${
                      current ? 'bg-accent-strong text-white' : 'border border-line text-muted'
                    }`}
                  >
                    {n}
                  </span>
                  <div className="min-w-0">
                    <p className={current ? 'font-medium text-ink' : 'text-ink'}>
                      {title}
                      {current && <span className="ml-2 text-sm text-accent-text">en cours</span>}
                    </p>
                    <p className="text-sm text-muted">{detail}</p>
                  </div>
                </li>
              )
            })}
          </ol>
        </section>
      </div>
    </>
  )
}

function LibraryCard() {
  const stats = useDashboard()
  const data = stats.data
  const active = data ? data.documents_total - data.documents_archived : 0

  return (
    <section aria-labelledby="library-title" className="rounded-xl border border-line bg-surface p-6">
      <div className="flex items-center justify-between gap-3">
        <h2 id="library-title" className="flex items-center gap-2 text-lg font-semibold text-ink">
          <Library className="size-5 text-accent" aria-hidden="true" /> Bibliothèque
        </h2>
        <Link to="/importer" className={buttonClass('secondary', 'px-3 py-1.5')}>
          <FileUp className="size-4" aria-hidden="true" /> Importer
        </Link>
      </div>
      {stats.isPending && <p className="mt-4 text-muted">Chargement…</p>}
      {stats.isError && <p className="mt-4 text-danger-text">Statistiques indisponibles.</p>}
      {data && data.documents_total === 0 && (
        <p className="mt-4 text-muted">Aucun document pour l'instant. Importe tes cours, TD et corrigés pour commencer.</p>
      )}
      {data && data.documents_total > 0 && (
        <>
          <dl className="mt-4 grid grid-cols-3 gap-3">
            <Stat label="documents" value={String(active)} />
            <Stat label="fichiers stockés" value={String(data.storage_files)} />
            <Stat label="sur le disque" value={formatBytes(data.storage_bytes)} />
          </dl>
          <Breakdown
            title="Par format"
            entries={Object.entries(data.by_format).map(([k, v]) => [FORMAT_LABELS[k as FileFormat], v ?? 0])}
          />
          <Breakdown
            title="Par type"
            entries={Object.entries(data.by_type).map(([k, v]) => [DOC_TYPE_LABELS[k as DocumentType], v ?? 0])}
          />
          <Link to="/bibliotheque" className="mt-4 inline-block text-sm text-accent-text hover:underline">
            Ouvrir la bibliothèque
          </Link>
        </>
      )}
    </section>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col-reverse rounded-lg bg-raised px-3 py-2">
      <dt className="text-xs text-muted">{label}</dt>
      <dd className="text-xl font-semibold text-ink">{value}</dd>
    </div>
  )
}

function Breakdown({ title, entries }: { title: string; entries: [string, number][] }) {
  if (!entries.length) return null
  return (
    <div className="mt-4">
      <p className="text-sm text-muted">{title}</p>
      <ul className="mt-1 flex flex-wrap gap-2">
        {entries
          .sort((a, b) => b[1] - a[1])
          .map(([label, count]) => (
            <li key={label} className="rounded-full border border-line px-2.5 py-0.5 text-sm text-ink">
              {label} <span className="font-mono text-muted">{count}</span>
            </li>
          ))}
      </ul>
    </div>
  )
}
