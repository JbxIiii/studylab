import {
  Archive,
  ArchiveRestore,
  ArrowLeft,
  Check,
  Copy,
  Download,
  ExternalLink,
  LoaderCircle,
} from 'lucide-react'
import { type FormEvent, Suspense, lazy, useState } from 'react'
import { Link, useParams } from 'react-router'

import {
  originalUrl,
  previewUrl,
  useArchiveDocument,
  useDocument,
  useDocumentText,
  useUpdateDocument,
} from '../../api/documents'
import type { DocumentDetail, DocumentType, SourceAuthority } from '../../api/types'
import { Badge } from '../../components/Badge'
import { Button } from '../../components/Button'
import { buttonClass } from '../../lib/ui'
import { ErrorNotice } from '../../components/ErrorNotice'
import { IsolatedFrame } from '../../components/viewers/IsolatedFrame'
import { TextViewer } from '../../components/viewers/TextViewer'
import {
  AUTHORITY_LABELS,
  DOC_TYPE_LABELS,
  FORMAT_LABELS,
  STATUS_LABELS,
  formatBytes,
  formatDate,
} from '../../lib/labels'

// PDF.js, KaTeX et le moteur Markdown sont lourds : chargés seulement quand un document en a besoin.
const PdfViewer = lazy(() => import('../../components/viewers/PdfViewer'))
const MarkdownViewer = lazy(() => import('../../components/viewers/MarkdownViewer'))

const ORIGIN_LABELS: Record<DocumentDetail['origin'], string> = {
  upload: 'Fichier importé',
  claude_doc_export: 'Export Claude Docs',
  project_folder: 'Dossier importé',
}

export function DocumentPage() {
  const { id = '' } = useParams()
  const document = useDocument(id)

  if (document.isPending) {
    return (
      <p className="flex items-center gap-2 text-muted">
        <LoaderCircle className="size-4 animate-spin" aria-hidden="true" /> Chargement…
      </p>
    )
  }
  if (document.isError) {
    return (
      <>
        <BackLink />
        <ErrorNotice error={document.error} title="Document introuvable" />
      </>
    )
  }
  return <DocumentView doc={document.data} />
}

function BackLink() {
  return (
    <Link to="/bibliotheque" className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink">
      <ArrowLeft className="size-4" aria-hidden="true" /> Bibliothèque
    </Link>
  )
}

function DocumentView({ doc }: { doc: DocumentDetail }) {
  const archive = useArchiveDocument(doc.id)
  // La mutation vit ici : le formulaire est remonté après chaque enregistrement
  // (clé updated_at) et doit pouvoir confirmer que l'enregistrement a réussi.
  const update = useUpdateDocument(doc.id)
  const archived = doc.status === 'archived'

  return (
    <>
      <BackLink />
      <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0">
          <h1 className="text-2xl font-semibold tracking-tight break-words text-ink">{doc.title}</h1>
          <div className="mt-2 flex flex-wrap gap-2">
            <Badge tone="accent">{FORMAT_LABELS[doc.format]}</Badge>
            <Badge>{DOC_TYPE_LABELS[doc.doc_type]}</Badge>
            <Badge>{AUTHORITY_LABELS[doc.authority]}</Badge>
            <Badge tone={archived ? 'warn' : 'neutral'}>{STATUS_LABELS[doc.status]}</Badge>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <a href={originalUrl(doc.id)} target="_blank" rel="noreferrer" className={buttonClass('secondary')}>
            <ExternalLink className="size-4" aria-hidden="true" /> Ouvrir l'original
          </a>
          <a href={originalUrl(doc.id, true)} className={buttonClass('secondary')}>
            <Download className="size-4" aria-hidden="true" /> Télécharger
          </a>
          <Button variant={archived ? 'secondary' : 'danger'} onClick={() => archive.mutate(!archived)} disabled={archive.isPending}>
            {archived ? (
              <>
                <ArchiveRestore className="size-4" aria-hidden="true" /> Restaurer
              </>
            ) : (
              <>
                <Archive className="size-4" aria-hidden="true" /> Archiver
              </>
            )}
          </Button>
        </div>
      </header>
      {archive.isError && <ErrorNotice error={archive.error} title="Action impossible" />}

      <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_22rem]">
        <section aria-label="Aperçu" className="flex min-h-[70vh] flex-col overflow-hidden rounded-xl border border-line bg-surface">
          <Preview doc={doc} />
        </section>
        <aside className="space-y-6">
          <MetadataForm key={doc.updated_at} doc={doc} update={update} />
          <FileFacts doc={doc} />
        </aside>
      </div>
    </>
  )
}

function Preview({ doc }: { doc: DocumentDetail }) {
  const textual = doc.format === 'markdown' || doc.format === 'text'
  const text = useDocumentText(doc.id, textual)
  const [htmlMode, setHtmlMode] = useState<'clean' | 'original'>('clean')

  if (doc.format === 'pdf') {
    return (
      <Suspense fallback={<p className="p-4 text-muted">Chargement de la visionneuse…</p>}>
        <PdfViewer key={doc.id} url={originalUrl(doc.id)} />
      </Suspense>
    )
  }
  if (doc.format === 'docx') {
    // L'aperçu servi par l'API signale déjà qu'il s'agit d'une conversion approximative.
    return <IsolatedFrame src={previewUrl(doc.id)} title={`Aperçu de ${doc.title}`} />
  }
  if (doc.format === 'html') {
    return (
      <>
        <div className="flex items-center gap-2 border-b border-line px-4 py-2 text-xs text-muted">
          <span>Affichage :</span>
          {(['clean', 'original'] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              aria-pressed={htmlMode === mode}
              onClick={() => setHtmlMode(mode)}
              className={`rounded px-2 py-0.5 ${htmlMode === mode ? 'bg-raised text-ink' : 'hover:text-ink'}`}
            >
              {mode === 'clean' ? 'nettoyé (sans scripts)' : 'original isolé'}
            </button>
          ))}
        </div>
        <IsolatedFrame
          src={htmlMode === 'clean' ? previewUrl(doc.id) : originalUrl(doc.id)}
          title={`Aperçu de ${doc.title}`}
        />
      </>
    )
  }
  if (text.isPending) return <p className="p-4 text-muted">Lecture du texte…</p>
  if (text.isError) return <div className="p-4"><ErrorNotice error={text.error} title="Aperçu indisponible" /></div>
  return (
    <div className="overflow-auto p-5 sm:p-8">
      {doc.format === 'markdown' ? (
        <Suspense fallback={<p className="text-muted">Mise en forme…</p>}>
          <MarkdownViewer content={text.data.content} />
        </Suspense>
      ) : (
        <TextViewer content={text.data.content} />
      )}
    </div>
  )
}

const fieldClass =
  'mt-1 w-full rounded-lg border border-line bg-night px-3 py-2 text-sm text-ink focus:border-accent focus:outline-none'

function MetadataForm({ doc, update }: { doc: DocumentDetail; update: ReturnType<typeof useUpdateDocument> }) {
  const [title, setTitle] = useState(doc.title)
  const [docType, setDocType] = useState<DocumentType>(doc.doc_type)
  const [authority, setAuthority] = useState<SourceAuthority>(doc.authority)
  const [notes, setNotes] = useState(doc.notes ?? '')
  const dirty =
    title.trim() !== doc.title || docType !== doc.doc_type || authority !== doc.authority || notes.trim() !== (doc.notes ?? '')

  function submit(event: FormEvent) {
    event.preventDefault()
    if (!title.trim()) return
    update.mutate({ title: title.trim(), doc_type: docType, authority, notes: notes.trim() || null })
  }

  return (
    <form onSubmit={submit} className="space-y-4 rounded-xl border border-line bg-surface p-5">
      <h2 className="font-semibold text-ink">Fiche</h2>
      <label className="block text-sm text-muted">
        Titre
        <input value={title} onChange={(e) => setTitle(e.target.value)} required maxLength={500} className={fieldClass} />
      </label>
      <label className="block text-sm text-muted">
        Type
        <select value={docType} onChange={(e) => setDocType(e.target.value as DocumentType)} className={fieldClass}>
          {Object.entries(DOC_TYPE_LABELS).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
      </label>
      <label className="block text-sm text-muted">
        Nature de la source
        <select value={authority} onChange={(e) => setAuthority(e.target.value as SourceAuthority)} className={fieldClass}>
          {Object.entries(AUTHORITY_LABELS).map(([value, label]) => (
            <option key={value} value={value}>{label}</option>
          ))}
        </select>
        <span className="mt-1 block text-xs">Un document rédigé avec Claude ne sera jamais présenté comme le cours officiel.</span>
      </label>
      <label className="block text-sm text-muted">
        Notes
        <textarea value={notes} onChange={(e) => setNotes(e.target.value)} rows={3} maxLength={5000} className={fieldClass} />
      </label>
      {update.isError && <ErrorNotice error={update.error} title="Enregistrement impossible" />}
      <div className="flex items-center gap-3">
        <Button type="submit" disabled={!dirty || update.isPending}>
          {update.isPending ? 'Enregistrement…' : 'Enregistrer'}
        </Button>
        {update.isSuccess && !dirty && (
          <span className="flex items-center gap-1 text-sm text-ok">
            <Check className="size-4" aria-hidden="true" /> Enregistré
          </span>
        )}
      </div>
    </form>
  )
}

function FileFacts({ doc }: { doc: DocumentDetail }) {
  const [copied, setCopied] = useState(false)
  const file = doc.source_file
  const rows: [string, string][] = [
    ['Fichier', doc.original_filename],
    ['Taille', formatBytes(file.size_bytes)],
    ...(file.page_count ? [['Pages', String(file.page_count)] as [string, string]] : []),
    ...(file.text_encoding ? [['Encodage', file.text_encoding] as [string, string]] : []),
    ['Provenance', ORIGIN_LABELS[doc.origin]],
    ...(doc.origin_ref ? [['Chemin', doc.origin_ref] as [string, string]] : []),
    ['Importé le', formatDate(doc.imported_at)],
  ]

  async function copy() {
    await navigator.clipboard.writeText(file.sha256)
    setCopied(true)
    window.setTimeout(() => setCopied(false), 1500)
  }

  return (
    <section className="rounded-xl border border-line bg-surface p-5">
      <h2 className="font-semibold text-ink">Original conservé</h2>
      <dl className="mt-3 space-y-2 text-sm">
        {rows.map(([label, value]) => (
          <div key={label} className="grid grid-cols-[6.5rem_minmax(0,1fr)] gap-2">
            <dt className="text-muted">{label}</dt>
            <dd className="break-words text-ink">{value}</dd>
          </div>
        ))}
        <div className="grid grid-cols-[6.5rem_minmax(0,1fr)] gap-2">
          <dt className="text-muted">SHA-256</dt>
          <dd className="flex items-start gap-1">
            <code className="min-w-0 break-all font-mono text-xs text-ink">{file.sha256}</code>
            <button type="button" onClick={() => void copy()} className="shrink-0 rounded p-1 text-muted hover:bg-raised hover:text-ink" aria-label="Copier l'empreinte SHA-256">
              {copied ? <Check className="size-3.5 text-ok" aria-hidden="true" /> : <Copy className="size-3.5" aria-hidden="true" />}
            </button>
          </dd>
        </div>
      </dl>
      <p className="mt-3 text-xs text-muted">
        L'empreinte identifie le fichier de façon unique : un même fichier réimporté n'est jamais dupliqué.
      </p>
    </section>
  )
}
