import { FileUp, LoaderCircle, Search } from 'lucide-react'
import { useDeferredValue, useState } from 'react'
import { Link } from 'react-router'

import { type DocumentFilters, useDocuments } from '../../api/documents'
import type { DocumentStatus, DocumentSummary, DocumentType, FileFormat } from '../../api/types'
import { Badge } from '../../components/Badge'
import { Button } from '../../components/Button'
import { buttonClass } from '../../lib/ui'
import { ErrorNotice } from '../../components/ErrorNotice'
import { PageHeader } from '../../components/PageHeader'
import {
  AUTHORITY_LABELS,
  DOC_TYPE_LABELS,
  FORMAT_LABELS,
  STATUS_LABELS,
  formatBytes,
  formatDate,
} from '../../lib/labels'

const FORMATS = Object.keys(FORMAT_LABELS) as FileFormat[]

const selectClass =
  'rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink focus:border-accent focus:outline-none'

export function LibraryPage() {
  const [search, setSearch] = useState('')
  const [formats, setFormats] = useState<FileFormat[]>([])
  const [docType, setDocType] = useState<DocumentType | ''>('')
  const [status, setStatus] = useState<DocumentStatus | ''>('')
  const [includeArchived, setIncludeArchived] = useState(false)
  const q = useDeferredValue(search.trim())

  const filters: DocumentFilters = {
    q: q || undefined,
    format: formats.length ? formats : undefined,
    doc_type: docType || undefined,
    status: status || undefined,
    include_archived: includeArchived,
  }
  const documents = useDocuments(filters)
  const items = documents.data?.pages.flatMap((page) => page.items) ?? []
  const total = documents.data?.pages[0]?.total ?? 0
  const filtered = Boolean(q || formats.length || docType || status)

  function toggleFormat(format: FileFormat) {
    setFormats((current) => (current.includes(format) ? current.filter((f) => f !== format) : [...current, format]))
  }

  return (
    <>
      <PageHeader
        title="Bibliothèque"
        description="Tous les documents importés. Chaque fiche donne accès à l'original, intact."
        actions={
          <Link to="/importer" className={buttonClass('primary')}>
            <FileUp className="size-4" aria-hidden="true" /> Importer
          </Link>
        }
      />

      <div className="mb-6 space-y-4">
        <label className="relative block">
          <span className="sr-only">Rechercher un document</span>
          <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted" aria-hidden="true" />
          <input
            type="search"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Titre, nom de fichier ou dossier (ex. thermochimie, TD 4)"
            className="w-full rounded-lg border border-line bg-surface py-2.5 pr-3 pl-9 text-ink placeholder:text-muted/70 focus:border-accent focus:outline-none"
          />
        </label>
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-sm text-muted">Format :</span>
          {FORMATS.map((format) => {
            const active = formats.includes(format)
            return (
              <button
                key={format}
                type="button"
                aria-pressed={active}
                onClick={() => toggleFormat(format)}
                className={`rounded-full border px-3 py-1 text-sm transition-colors ${
                  active ? 'border-accent bg-accent/15 text-ink' : 'border-line text-muted hover:text-ink'
                }`}
              >
                {FORMAT_LABELS[format]}
              </button>
            )
          })}
          <select aria-label="Type de document" value={docType} onChange={(e) => setDocType(e.target.value as DocumentType | '')} className={selectClass}>
            <option value="">Tous les types</option>
            {Object.entries(DOC_TYPE_LABELS).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
          <select aria-label="Statut" value={status} onChange={(e) => setStatus(e.target.value as DocumentStatus | '')} className={selectClass}>
            <option value="">Tous les statuts</option>
            {Object.entries(STATUS_LABELS).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
          <label className="flex items-center gap-2 text-sm text-muted">
            <input type="checkbox" checked={includeArchived} onChange={(e) => setIncludeArchived(e.target.checked)} className="accent-accent" />
            Inclure les archives
          </label>
        </div>
      </div>

      {documents.isPending && (
        <p className="flex items-center gap-2 text-muted">
          <LoaderCircle className="size-4 animate-spin" aria-hidden="true" /> Chargement…
        </p>
      )}
      {documents.isError && <ErrorNotice error={documents.error} title="Impossible de charger la bibliothèque" />}

      {documents.isSuccess && items.length === 0 && (
        <div className="rounded-xl border border-dashed border-line bg-surface/60 px-6 py-12 text-center">
          <p className="font-semibold text-ink">{filtered ? 'Aucun document ne correspond' : 'La bibliothèque est vide'}</p>
          <p className="mt-1 text-muted">
            {filtered ? 'Modifie la recherche ou les filtres.' : 'Commence par importer tes cours, TD et corrigés.'}
          </p>
        </div>
      )}

      {items.length > 0 && (
        <>
          <p className="mb-3 text-sm text-muted">
            {total} document{total > 1 ? 's' : ''}
          </p>
          <ul className="divide-y divide-line overflow-hidden rounded-xl border border-line bg-surface">
            {items.map((doc) => (
              <DocumentRow key={doc.id} doc={doc} />
            ))}
          </ul>
          {documents.hasNextPage && (
            <div className="mt-4 text-center">
              <Button variant="secondary" onClick={() => void documents.fetchNextPage()} disabled={documents.isFetchingNextPage}>
                {documents.isFetchingNextPage ? 'Chargement…' : 'Afficher plus'}
              </Button>
            </div>
          )}
        </>
      )}
    </>
  )
}

function DocumentRow({ doc }: { doc: DocumentSummary }) {
  return (
    <li>
      <Link to={`/bibliotheque/${doc.id}`} className="flex flex-col gap-2 px-5 py-4 hover:bg-raised sm:flex-row sm:items-center sm:gap-4">
        <div className="min-w-0 flex-1">
          <p className="truncate font-medium text-ink">{doc.title}</p>
          <p className="truncate text-sm text-muted">{doc.origin_ref ?? doc.original_filename}</p>
        </div>
        <div className="flex flex-wrap items-center gap-2 sm:justify-end">
          <Badge tone="accent">{FORMAT_LABELS[doc.format]}</Badge>
          <Badge>{DOC_TYPE_LABELS[doc.doc_type]}</Badge>
          {doc.authority !== 'unknown' && <Badge>{AUTHORITY_LABELS[doc.authority]}</Badge>}
          {doc.status === 'archived' && <Badge tone="warn">{STATUS_LABELS.archived}</Badge>}
          <span className="font-mono text-xs text-muted">
            {doc.page_count ? `${doc.page_count} p. · ` : ''}
            {formatBytes(doc.size_bytes)}
          </span>
          <span className="hidden text-xs text-muted lg:inline">{formatDate(doc.imported_at)}</span>
        </div>
      </Link>
    </li>
  )
}
