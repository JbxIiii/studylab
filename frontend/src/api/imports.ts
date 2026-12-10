import { apiSend } from './client'
import type { ImportBatch, ImportBatchDetail, ImportFilesResult, ImportItem } from './types'

export interface FileToImport {
  file: File
  /** Chemin dans le dossier importé (« S2/THERMOCHIMIE/Chapitre 1.pdf »), sinon le nom seul. */
  relativePath: string
}

export interface ImportProgress {
  filesDone: number
  filesTotal: number
  bytesDone: number
  bytesTotal: number
  items: ImportItem[]
}

/** Au plus 10 fichiers ou 40 Mo par envoi : progression visible, requêtes raisonnables. */
export const CHUNK_MAX_FILES = 10
export const CHUNK_MAX_BYTES = 40 * 1024 * 1024

export function chunkFiles(files: FileToImport[]): FileToImport[][] {
  const chunks: FileToImport[][] = []
  let current: FileToImport[] = []
  let size = 0
  for (const entry of files) {
    if (current.length && (current.length >= CHUNK_MAX_FILES || size + entry.file.size > CHUNK_MAX_BYTES)) {
      chunks.push(current)
      current = []
      size = 0
    }
    current.push(entry)
    size += entry.file.size
  }
  if (current.length) chunks.push(current)
  return chunks
}

export async function runImport(
  files: FileToImport[],
  onProgress: (progress: ImportProgress) => void,
  signal?: AbortSignal,
): Promise<ImportBatchDetail> {
  const batch = await apiSend<ImportBatch>('POST', '/imports')
  const bytesTotal = files.reduce((sum, f) => sum + f.file.size, 0)
  const progress: ImportProgress = { filesDone: 0, filesTotal: files.length, bytesDone: 0, bytesTotal, items: [] }
  onProgress({ ...progress })

  for (const chunk of chunkFiles(files)) {
    if (signal?.aborted) break
    const form = new FormData()
    for (const entry of chunk) {
      form.append('files', entry.file, entry.file.name)
      form.append('relative_paths', entry.relativePath)
    }
    const result = await apiSend<ImportFilesResult>('POST', `/imports/${batch.id}/files`, form)
    progress.items = [...progress.items, ...result.items]
    progress.filesDone += chunk.length
    progress.bytesDone += chunk.reduce((sum, f) => sum + f.file.size, 0)
    onProgress({ ...progress })
  }
  return apiSend<ImportBatchDetail>('POST', `/imports/${batch.id}/complete`)
}
