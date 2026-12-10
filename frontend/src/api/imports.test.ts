import { describe, expect, it, vi } from 'vitest'

import { mockApi } from '../test/render'
import { CHUNK_MAX_BYTES, CHUNK_MAX_FILES, type FileToImport, chunkFiles, runImport } from './imports'

const entry = (name: string, size: number, relativePath = ''): FileToImport => ({
  file: new File([new Uint8Array(size)], name),
  relativePath,
})

describe('chunkFiles', () => {
  it('limite le nombre de fichiers par envoi', () => {
    const files = Array.from({ length: CHUNK_MAX_FILES * 2 + 3 }, (_, i) => entry(`f${i}.txt`, 10))
    expect(chunkFiles(files).map((c) => c.length)).toEqual([CHUNK_MAX_FILES, CHUNK_MAX_FILES, 3])
  })

  it('limite la taille par envoi, sans jamais laisser un envoi vide', () => {
    const big = CHUNK_MAX_BYTES - 10
    const chunks = chunkFiles([entry('a.pdf', big), entry('b.pdf', 100), entry('c.pdf', CHUNK_MAX_BYTES + 5)])
    expect(chunks.map((c) => c.map((e) => e.file.name))).toEqual([['a.pdf'], ['b.pdf'], ['c.pdf']])
  })
})

describe('runImport', () => {
  it('crée un lot, envoie les fichiers avec leur chemin puis clôt le lot', async () => {
    const sent: { names: string[]; paths: string[] }[] = []
    const fetchSpy = mockApi({
      'POST /imports': { id: 'b1', status: 'running', started_at: '', finished_at: null, counts: {} },
      'POST /imports/b1/files': ({ body }: { body: unknown }) => {
        const form = body as FormData
        const files = form.getAll('files') as File[]
        sent.push({ names: files.map((f) => f.name), paths: form.getAll('relative_paths') as string[] })
        return {
          batch_id: 'b1',
          items: files.map((f, i) => ({ id: `i${i}`, original_filename: f.name, sha256: null, outcome: 'new', document_id: null, message: null })),
        }
      },
      'POST /imports/b1/complete': { id: 'b1', status: 'completed', started_at: '', finished_at: '', counts: { new: 2 }, items: [] },
    })
    const progress = vi.fn()

    const result = await runImport([entry('a.pdf', 5, 'S2/RDM/a.pdf'), entry('b.md', 7)], progress)

    expect(result.status).toBe('completed')
    expect(sent).toEqual([{ names: ['a.pdf', 'b.md'], paths: ['S2/RDM/a.pdf', ''] }])
    expect(fetchSpy).toHaveBeenCalledTimes(3)
    expect(progress).toHaveBeenLastCalledWith(expect.objectContaining({ filesDone: 2, bytesDone: 12, bytesTotal: 12 }))
  })
})
