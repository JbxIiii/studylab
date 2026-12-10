import { PageHeader } from '../../components/PageHeader'
import { SystemStatusCard } from '../../components/SystemStatusCard'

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

const CURRENT_PHASE = 0

export function DashboardPage() {
  return (
    <>
      <PageHeader
        title="Tableau de bord"
        description="Le tableau de bord complet arrive en phase 7. Pour l’instant, il montre l’état du système et l’avancement du projet."
      />
      <div className="grid items-start gap-6 lg:grid-cols-2">
        <SystemStatusCard />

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
