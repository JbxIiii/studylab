import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import { HEALTHY, mockApi, renderApp } from '../../test/render'

describe('Importer', () => {
  it('écarte les formats non pris en charge, importe le reste et affiche le bilan', async () => {
    mockApi({
      'GET /health': HEALTHY,
      'POST /imports': { id: 'b1', status: 'running', started_at: '', finished_at: null, counts: {} },
      'POST /imports/b1/files': { batch_id: 'b1', items: [] },
      'POST /imports/b1/complete': {
        id: 'b1',
        status: 'completed_with_errors',
        started_at: '',
        finished_at: '',
        counts: { new: 1, exact_duplicate: 1 },
        items: [
          { id: 'i1', original_filename: 'TD 1.pdf', sha256: 'x', outcome: 'new', document_id: 'd1', message: null },
          { id: 'i2', original_filename: 'cours.md', sha256: 'y', outcome: 'exact_duplicate', document_id: 'd2', message: 'Déjà importé : « Cours ».' },
        ],
      },
    })
    const user = userEvent.setup({ applyAccept: false })
    renderApp('/importer')

    await user.upload(screen.getByLabelText('Fichiers à importer'), [
      new File(['%PDF'], 'TD 1.pdf'),
      new File(['# Cours'], 'cours.md'),
      new File(['x'], 'photo.png'),
    ])

    expect(screen.getByRole('heading', { name: '2 fichiers à importer' })).toBeInTheDocument()
    expect(screen.getByText(/1 ignoré/)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Importer 2 fichiers' }))

    const report = await screen.findByRole('region', { name: 'Import terminé' })
    expect(within(report).getByText('Importé : 1')).toBeInTheDocument()
    expect(within(report).getByText('Déjà présent : 1')).toBeInTheDocument()
    expect(within(report).getByRole('link', { name: 'TD 1.pdf' })).toHaveAttribute('href', '/bibliotheque/d1')
    expect(within(report).getByText('Déjà importé : « Cours ».')).toBeInTheDocument()
  })

  it("garde la sélection et explique l'erreur si l'API refuse", async () => {
    mockApi({ 'GET /health': HEALTHY })
    const user = userEvent.setup()
    renderApp('/importer')
    await user.upload(screen.getByLabelText('Fichiers à importer'), [new File(['a'], 'notes.txt')])
    await user.click(screen.getByRole('button', { name: 'Importer 1 fichier' }))
    expect(await screen.findByRole('alert')).toHaveTextContent("L'import s'est interrompu")
    expect(screen.getByText('notes.txt')).toBeInTheDocument()
  })
})
