import type {
  DocumentStatus,
  DocumentType,
  FileFormat,
  ImportOutcome,
  SourceAuthority,
} from '../api/types'

export const FORMAT_LABELS: Record<FileFormat, string> = {
  pdf: 'PDF',
  docx: 'Word',
  html: 'HTML',
  markdown: 'Markdown',
  text: 'Texte',
}

export const DOC_TYPE_LABELS: Record<DocumentType, string> = {
  course: 'Cours',
  exercises: 'TD / exercices',
  solutions: 'Corrigé',
  summary: 'Résumé',
  study_plan: "Plan d'étude",
  syllabus: 'Programme du module',
  exam: 'Examen',
  other: 'Non classé',
}

export const AUTHORITY_LABELS: Record<SourceAuthority, string> = {
  official: 'Support officiel',
  claude_authored: 'Rédigé avec Claude',
  personal: 'Notes personnelles',
  unknown: 'Nature à préciser',
}

export const STATUS_LABELS: Record<DocumentStatus, string> = {
  imported: 'Importé',
  extracting: 'En extraction',
  extracted: 'Extrait',
  in_review: 'En revue',
  validated: 'Validé',
  failed: 'Échec',
  superseded: 'Remplacé',
  archived: 'Archivé',
}

export const OUTCOME_LABELS: Record<ImportOutcome, string> = {
  new: 'Importé',
  exact_duplicate: 'Déjà présent',
  probable_duplicate: 'Doublon probable',
  new_version: 'Nouvelle version',
  rejected: 'Refusé',
  failed: 'Échec',
}

/** Extensions acceptées par l'import, pour un premier tri avant l'envoi. */
export const ACCEPTED_EXTENSIONS = ['.pdf', '.docx', '.html', '.htm', '.xhtml', '.md', '.markdown', '.txt']

export function isAcceptedName(name: string) {
  const lower = name.toLowerCase()
  return ACCEPTED_EXTENSIONS.some((ext) => lower.endsWith(ext))
}

const numberFormat = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 })

export function formatBytes(bytes: number) {
  if (bytes < 1024) return `${bytes} o`
  const units = ['Ko', 'Mo', 'Go']
  let value = bytes / 1024
  let unit = 0
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024
    unit += 1
  }
  return `${numberFormat.format(value)} ${units[unit]}`
}

const dateFormat = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'medium', timeStyle: 'short' })

export function formatDate(iso: string) {
  return dateFormat.format(new Date(iso))
}
