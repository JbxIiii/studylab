import type { DocumentDetail, DocumentSummary } from '../api/types'

export const SUMMARY: DocumentSummary = {
  id: '11111111-1111-4111-8111-111111111111',
  title: 'Chapitre 1 Le premier principe de la thermodynamique',
  original_filename: 'Chapitre 1  Le premier principe de la thermodynamique .pdf',
  format: 'pdf',
  doc_type: 'course',
  authority: 'official',
  status: 'imported',
  origin: 'project_folder',
  origin_ref: 'S2/THERMOCHIMIE/Chapitre 1  Le premier principe de la thermodynamique .pdf',
  size_bytes: 482_133,
  page_count: 14,
  imported_at: '2026-12-10T09:30:00Z',
}

export const MARKDOWN_DOC: DocumentDetail = {
  ...SUMMARY,
  id: '22222222-2222-4222-8222-222222222222',
  title: 'Cours détaillés S2',
  original_filename: 'cours-s2.md',
  format: 'markdown',
  doc_type: 'summary',
  authority: 'claude_authored',
  origin: 'claude_doc_export',
  origin_ref: null,
  size_bytes: 2048,
  page_count: null,
  notes: null,
  updated_at: '2026-12-10T09:30:00Z',
  source_file: {
    sha256: 'a'.repeat(64),
    size_bytes: 2048,
    mime_type: 'text/markdown',
    extension: 'md',
    page_count: null,
    text_encoding: 'utf-8',
  },
}
