/** Miroir des schémas Pydantic du backend (app/schemas/documents.py). */

export type FileFormat = 'pdf' | 'docx' | 'html' | 'markdown' | 'text'
export type DocumentType =
  | 'course'
  | 'exercises'
  | 'solutions'
  | 'summary'
  | 'study_plan'
  | 'syllabus'
  | 'exam'
  | 'other'
export type SourceAuthority = 'official' | 'claude_authored' | 'personal' | 'unknown'
export type DocumentStatus =
  | 'imported'
  | 'extracting'
  | 'extracted'
  | 'in_review'
  | 'validated'
  | 'failed'
  | 'superseded'
  | 'archived'
export type DocumentOrigin = 'upload' | 'claude_doc_export' | 'project_folder'
export type ImportOutcome =
  | 'new'
  | 'exact_duplicate'
  | 'probable_duplicate'
  | 'new_version'
  | 'rejected'
  | 'failed'
export type ImportBatchStatus = 'pending' | 'running' | 'completed' | 'completed_with_errors'

export interface DocumentSummary {
  id: string
  title: string
  original_filename: string
  format: FileFormat
  doc_type: DocumentType
  authority: SourceAuthority
  status: DocumentStatus
  origin: DocumentOrigin
  origin_ref: string | null
  size_bytes: number
  page_count: number | null
  imported_at: string
}

export interface SourceFile {
  sha256: string
  size_bytes: number
  mime_type: string
  extension: string
  page_count: number | null
  text_encoding: string | null
}

export interface DocumentDetail extends DocumentSummary {
  notes: string | null
  updated_at: string
  source_file: SourceFile
}

export interface DocumentPage {
  items: DocumentSummary[]
  next_cursor: string | null
  total: number
}

export interface DocumentUpdate {
  title?: string
  doc_type?: DocumentType
  authority?: SourceAuthority
  notes?: string | null
}

export interface DocumentText {
  format: FileFormat
  encoding: string
  content: string
}

export interface ImportItem {
  id: string
  original_filename: string
  sha256: string | null
  outcome: ImportOutcome | null
  document_id: string | null
  message: string | null
}

export interface ImportBatch {
  id: string
  status: ImportBatchStatus
  started_at: string
  finished_at: string | null
  counts: Partial<Record<ImportOutcome, number>>
}

export interface ImportBatchDetail extends ImportBatch {
  items: ImportItem[]
}

export interface ImportFilesResult {
  batch_id: string
  items: ImportItem[]
}

export interface DashboardStats {
  documents_total: number
  documents_archived: number
  by_status: Partial<Record<DocumentStatus, number>>
  by_format: Partial<Record<FileFormat, number>>
  by_type: Partial<Record<DocumentType, number>>
  storage_files: number
  storage_bytes: number
  last_batches: ImportBatch[]
}
