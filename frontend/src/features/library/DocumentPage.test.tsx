import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import type { DocumentUpdate } from '../../api/types'
import { MARKDOWN_DOC } from '../../test/fixtures'
import { HEALTHY, mockApi, renderApp } from '../../test/render'

const CONTENT = [
  '# Thermochimie',
  '',
  '| Grandeur | Unité |',
  '|---|---|',
  '| H | J/mol |',
  '',
  '```latex',
  '\\Delta_r H^\\circ = \\sum \\nu_i \\Delta_f H_i^\\circ',
  '```',
  '',
  '```c',
  'int main(void) { return 0; }',
  '```',
  '',
  '<script>alert(1)</script>',
].join('\n')

function mockDocument(onPatch?: (changes: DocumentUpdate) => void) {
  const path = `/documents/${MARKDOWN_DOC.id}`
  return mockApi({
    'GET /health': HEALTHY,
    [`GET ${path}`]: MARKDOWN_DOC,
    [`GET ${path}/text`]: { format: 'markdown', encoding: 'utf-8', content: CONTENT },
    [`PATCH ${path}`]: ({ body }: { body: unknown }) => {
      const changes = JSON.parse(String(body)) as DocumentUpdate
      onPatch?.(changes)
      return { ...MARKDOWN_DOC, ...changes, updated_at: '2026-12-10T10:00:00Z' }
    },
  })
}

describe('Fiche document', () => {
  it('affiche le Markdown avec tableaux, formules et code, sans exécuter de HTML', async () => {
    mockDocument()
    const { container } = renderApp(`/bibliotheque/${MARKDOWN_DOC.id}`)

    expect(await screen.findByRole('heading', { level: 1, name: 'Cours détaillés S2' })).toBeInTheDocument()
    expect(await screen.findByRole('columnheader', { name: 'Grandeur' })).toBeInTheDocument()
    expect(container.querySelector('.katex-display')).not.toBeNull()
    expect(screen.getByText('int main(void) { return 0; }')).toBeInTheDocument()
    expect(container.querySelector('script')).toBeNull()
    expect(screen.getByText('Rédigé avec Claude', { selector: 'span' })).toBeInTheDocument()
    expect(screen.getByText('a'.repeat(64))).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Ouvrir l'original/ })).toHaveAttribute(
      'href',
      `/api/v1/documents/${MARKDOWN_DOC.id}/original`,
    )
  })

  it('enregistre les modifications de la fiche', async () => {
    const patches: DocumentUpdate[] = []
    mockDocument((changes) => patches.push(changes))
    const user = userEvent.setup()
    renderApp(`/bibliotheque/${MARKDOWN_DOC.id}`)

    const save = await screen.findByRole('button', { name: 'Enregistrer' })
    expect(save).toBeDisabled()
    await user.selectOptions(screen.getByRole('combobox', { name: 'Type' }), 'course')
    await user.type(screen.getByRole('textbox', { name: 'Notes' }), 'Chapitres 1 à 4')
    await user.click(save)

    await waitFor(() => expect(patches).toHaveLength(1))
    expect(patches[0]).toMatchObject({ doc_type: 'course', notes: 'Chapitres 1 à 4', title: 'Cours détaillés S2' })
    expect(await screen.findByText('Enregistré')).toBeInTheDocument()
  })

  it('signale un document introuvable', async () => {
    mockApi({ 'GET /health': HEALTHY })
    renderApp('/bibliotheque/inconnu')
    expect(await screen.findByText('Document introuvable')).toBeInTheDocument()
  })
})
