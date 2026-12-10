import { useQueryClient } from '@tanstack/react-query'
import { FileUp, FolderUp, LoaderCircle, Trash2, X } from 'lucide-react'
import { type DragEvent, useRef, useState } from 'react'
import { Link } from 'react-router'

import { type FileToImport, type ImportProgress, runImport } from '../../api/imports'
import type { ImportBatchDetail, ImportOutcome } from '../../api/types'
import { Badge, type BadgeTone } from '../../components/Badge'
import { Button } from '../../components/Button'
import { ErrorNotice } from '../../components/ErrorNotice'
import { PageHeader } from '../../components/PageHeader'
import { fromDataTransfer, fromFileList } from '../../lib/fileEntries'
import { ACCEPTED_EXTENSIONS, OUTCOME_LABELS, formatBytes, isAcceptedName } from '../../lib/labels'
import { buttonClass } from '../../lib/ui'

const OUTCOME_TONES: Record<ImportOutcome, BadgeTone> = {
  new: 'ok',
  exact_duplicate: 'accent',
  probable_duplicate: 'warn',
  new_version: 'accent',
  rejected: 'danger',
  failed: 'danger',
}

type Phase = 'select' | 'running' | 'done'

function displayPath(entry: FileToImport) {
  return entry.relativePath || entry.file.name
}

export function ImportPage() {
  const [selection, setSelection] = useState<FileToImport[]>([])
  const [phase, setPhase] = useState<Phase>('select')
  const [progress, setProgress] = useState<ImportProgress | null>(null)
  const [result, setResult] = useState<ImportBatchDetail | null>(null)
  const [error, setError] = useState<unknown>(null)
  const [dragging, setDragging] = useState(false)
  const filesInput = useRef<HTMLInputElement>(null)
  const folderInput = useRef<HTMLInputElement>(null)
  const queryClient = useQueryClient()

  const accepted = selection.filter((entry) => isAcceptedName(entry.file.name))
  const ignored = selection.length - accepted.length
  const totalBytes = accepted.reduce((sum, entry) => sum + entry.file.size, 0)

  function add(entries: FileToImport[]) {
    setSelection((current) => {
      const seen = new Set(current.map((e) => `${displayPath(e)}:${e.file.size}`))
      return [...current, ...entries.filter((e) => !seen.has(`${displayPath(e)}:${e.file.size}`))]
    })
  }

  async function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault()
    setDragging(false)
    add(await fromDataTransfer(event.dataTransfer))
  }

  async function start() {
    setPhase('running')
    setError(null)
    try {
      const batch = await runImport(accepted, setProgress)
      setResult(batch)
      setPhase('done')
      void queryClient.invalidateQueries({ queryKey: ['documents'] })
      void queryClient.invalidateQueries({ queryKey: ['dashboard'] })
    } catch (err) {
      setError(err)
      setPhase('select')
    }
  }

  function reset() {
    setSelection([])
    setProgress(null)
    setResult(null)
    setPhase('select')
  }

  return (
    <>
      <PageHeader
        title="Importer"
        description="Dépose des fichiers ou un dossier entier. Chaque original est conservé tel quel ; un fichier déjà importé n'est jamais stocké deux fois."
      />

      {phase === 'select' && (
        <>
          <div
            onDragOver={(event) => {
              event.preventDefault()
              setDragging(true)
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(event) => void onDrop(event)}
            className={`rounded-xl border-2 border-dashed px-6 py-10 text-center transition-colors ${
              dragging ? 'border-accent bg-accent/10' : 'border-line bg-surface/60'
            }`}
          >
            <FileUp className="mx-auto size-10 text-accent" aria-hidden="true" strokeWidth={1.5} />
            <p className="mt-4 text-lg font-semibold text-ink">Glisse tes fichiers ou dossiers ici</p>
            <p className="mt-1 text-sm text-muted">
              Formats acceptés : PDF, Word (.docx), HTML, Markdown (.md) et texte (.txt).
            </p>
            <div className="mt-6 flex flex-wrap justify-center gap-3">
              <Button onClick={() => filesInput.current?.click()}>
                <FileUp className="size-4" aria-hidden="true" /> Choisir des fichiers
              </Button>
              <Button variant="secondary" onClick={() => folderInput.current?.click()}>
                <FolderUp className="size-4" aria-hidden="true" /> Choisir un dossier
              </Button>
            </div>
            <input
              ref={filesInput}
              type="file"
              multiple
              accept={ACCEPTED_EXTENSIONS.join(',')}
              className="sr-only"
              aria-label="Fichiers à importer"
              onChange={(event) => {
                if (event.target.files) add(fromFileList(event.target.files))
                event.target.value = ''
              }}
            />
            <input
              ref={folderInput}
              type="file"
              webkitdirectory=""
              className="sr-only"
              aria-label="Dossier à importer"
              onChange={(event) => {
                if (event.target.files) add(fromFileList(event.target.files))
                event.target.value = ''
              }}
            />
          </div>

          {error !== null && (
            <div className="mt-6">
              <ErrorNotice error={error} title="L'import s'est interrompu" />
            </div>
          )}

          {selection.length > 0 && (
            <section aria-labelledby="selection-title" className="mt-8 rounded-xl border border-line bg-surface">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4">
                <div>
                  <h2 id="selection-title" className="font-semibold text-ink">
                    {accepted.length} fichier{accepted.length > 1 ? 's' : ''} à importer
                  </h2>
                  <p className="text-sm text-muted">
                    {formatBytes(totalBytes)}
                    {ignored > 0 && ` · ${ignored} ignoré${ignored > 1 ? 's' : ''} (format non pris en charge)`}
                  </p>
                </div>
                <div className="flex gap-2">
                  <Button variant="ghost" onClick={reset}>
                    <Trash2 className="size-4" aria-hidden="true" /> Vider
                  </Button>
                  <Button onClick={() => void start()} disabled={accepted.length === 0}>
                    Importer {accepted.length} fichier{accepted.length > 1 ? 's' : ''}
                  </Button>
                </div>
              </div>
              <ul className="max-h-96 divide-y divide-line overflow-y-auto">
                {selection.map((entry) => {
                  const ok = isAcceptedName(entry.file.name)
                  const key = `${displayPath(entry)}:${entry.file.size}`
                  return (
                    <li key={key} className="flex items-center gap-3 px-5 py-2.5 text-sm">
                      <span className={`min-w-0 flex-1 truncate ${ok ? 'text-ink' : 'text-muted line-through'}`}>
                        {displayPath(entry)}
                      </span>
                      {!ok && <Badge tone="warn">ignoré</Badge>}
                      <span className="shrink-0 font-mono text-xs text-muted">{formatBytes(entry.file.size)}</span>
                      <button
                        type="button"
                        className="rounded p-1 text-muted hover:bg-raised hover:text-ink"
                        aria-label={`Retirer ${displayPath(entry)}`}
                        onClick={() => setSelection((current) => current.filter((e) => e !== entry))}
                      >
                        <X className="size-4" aria-hidden="true" />
                      </button>
                    </li>
                  )
                })}
              </ul>
            </section>
          )}
        </>
      )}

      {phase === 'running' && progress && (
        <section aria-live="polite" className="rounded-xl border border-line bg-surface p-6">
          <p className="flex items-center gap-2 font-medium text-ink">
            <LoaderCircle className="size-5 animate-spin text-accent" aria-hidden="true" />
            Import en cours : {progress.filesDone} / {progress.filesTotal} fichiers
          </p>
          <div
            className="mt-4 h-2 overflow-hidden rounded-full bg-raised"
            role="progressbar"
            aria-label="Progression de l'import"
            aria-valuemin={0}
            aria-valuemax={progress.bytesTotal}
            aria-valuenow={progress.bytesDone}
          >
            <div
              className="h-full rounded-full bg-accent transition-[width]"
              style={{ width: `${progress.bytesTotal ? (100 * progress.bytesDone) / progress.bytesTotal : 0}%` }}
            />
          </div>
          <p className="mt-2 text-sm text-muted">
            {formatBytes(progress.bytesDone)} sur {formatBytes(progress.bytesTotal)}
          </p>
        </section>
      )}

      {phase === 'done' && result && <ImportReport batch={result} onReset={reset} />}
    </>
  )
}

function ImportReport({ batch, onReset }: { batch: ImportBatchDetail; onReset: () => void }) {
  const order: ImportOutcome[] = ['new', 'exact_duplicate', 'rejected', 'failed']
  return (
    <section aria-labelledby="report-title" className="rounded-xl border border-line bg-surface">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-line px-5 py-4">
        <div>
          <h2 id="report-title" className="font-semibold text-ink">
            Import terminé
          </h2>
          <div className="mt-2 flex flex-wrap gap-2">
            {order
              .filter((o) => batch.counts[o])
              .map((o) => (
                <Badge key={o} tone={OUTCOME_TONES[o]}>
                  {OUTCOME_LABELS[o]} : {batch.counts[o]}
                </Badge>
              ))}
          </div>
        </div>
        <div className="flex gap-2">
          <Link to="/bibliotheque" className={buttonClass('secondary')}>
            Voir la bibliothèque
          </Link>
          <Button onClick={onReset}>Nouvel import</Button>
        </div>
      </div>
      <ul className="divide-y divide-line">
        {batch.items.map((item) => (
          <li key={item.id} className="flex flex-wrap items-start gap-x-3 gap-y-1 px-5 py-3 text-sm">
            {item.outcome && <Badge tone={OUTCOME_TONES[item.outcome]}>{OUTCOME_LABELS[item.outcome]}</Badge>}
            <div className="min-w-0 flex-1">
              {item.document_id ? (
                <Link to={`/bibliotheque/${item.document_id}`} className="font-medium text-accent-text hover:underline">
                  {item.original_filename}
                </Link>
              ) : (
                <span className="font-medium text-ink">{item.original_filename}</span>
              )}
              {item.message && <p className="text-muted">{item.message}</p>}
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}
