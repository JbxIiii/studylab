import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'

import { SUMMARY } from '../../test/fixtures'
import { HEALTHY, mockApi, renderApp } from '../../test/render'

describe('Bibliothèque', () => {
  it('liste les documents et transmet les filtres à l’API', async () => {
    const queries: URLSearchParams[] = []
    mockApi({
      'GET /health': HEALTHY,
      'GET /documents': ({ url }: { url: URL }) => {
        queries.push(url.searchParams)
        return { items: [SUMMARY], next_cursor: null, total: 1 }
      },
    })
    const user = userEvent.setup()
    renderApp('/bibliotheque')

    const link = await screen.findByRole('link', { name: /Chapitre 1 Le premier principe/ })
    expect(link).toHaveAttribute('href', `/bibliotheque/${SUMMARY.id}`)
    expect(screen.getByText('1 document')).toBeInTheDocument()
    expect(screen.getByText(/14 p\./)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'PDF' }))
    await user.selectOptions(screen.getByRole('combobox', { name: 'Type de document' }), 'course')
    await waitFor(() => {
      const last = queries.at(-1)
      expect(last?.getAll('format')).toEqual(['pdf'])
      expect(last?.get('doc_type')).toBe('course')
    })
  })

  it('invite à importer quand la bibliothèque est vide', async () => {
    mockApi({ 'GET /health': HEALTHY, 'GET /documents': { items: [], next_cursor: null, total: 0 } })
    renderApp('/bibliotheque')
    expect(await screen.findByText('La bibliothèque est vide')).toBeInTheDocument()
  })
})
