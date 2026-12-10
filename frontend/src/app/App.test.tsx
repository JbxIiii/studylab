import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'

import { HEALTHY, mockHealth, renderApp } from '../test/render'
import { NAV_ITEMS } from './navigation'

describe('Navigation', () => {
  it('affiche les neuf écrans dans la navigation latérale', () => {
    mockHealth(HEALTHY)
    renderApp('/')
    const nav = screen.getAllByRole('navigation', { name: 'Navigation principale' })[0]
    const links = within(nav).getAllByRole('link')
    expect(links.map((link) => link.textContent)).toEqual(NAV_ITEMS.map((item) => item.label))
  })

  it('ouvre chaque écran prévu avec son titre et sa phase', async () => {
    mockHealth(HEALTHY)
    renderApp('/exercices')
    expect(await screen.findByRole('heading', { level: 1, name: 'Exercices' })).toBeInTheDocument()
    expect(screen.getByText('Prévu en phase 5')).toBeInTheDocument()
  })

  it('marque le lien actif et navigue au clic', async () => {
    mockHealth(HEALTHY)
    const user = userEvent.setup()
    const { router } = renderApp('/')
    const nav = screen.getAllByRole('navigation', { name: 'Navigation principale' })[0]
    await user.click(within(nav).getByRole('link', { name: 'Exercices' }))
    expect(router.state.location.pathname).toBe('/exercices')
    expect(within(nav).getByRole('link', { name: 'Exercices' })).toHaveAttribute('aria-current', 'page')
  })

  it('affiche une page introuvable pour une adresse inconnue', async () => {
    mockHealth(HEALTHY)
    renderApp('/adresse-inconnue')
    expect(await screen.findByRole('heading', { name: 'Page introuvable' })).toBeInTheDocument()
  })
})

describe('État du système', () => {
  it('signale un système opérationnel', async () => {
    mockHealth(HEALTHY)
    renderApp('/')
    expect(await screen.findAllByText('Système opérationnel')).not.toHaveLength(0)
    expect(screen.getByText(/sqlite, schéma à jour/)).toBeInTheDocument()
    expect(screen.getByText('Absent : nécessaire en phase 8 (OCR)')).toBeInTheDocument()
  })

  it("signale un worker arrêté comme un système partiel", async () => {
    mockHealth({ ...HEALTHY, status: 'degraded', worker: { alive: false, last_seen: null } })
    renderApp('/parametres')
    expect(await screen.findAllByText('Système partiel')).not.toHaveLength(0)
    expect(screen.getByText('Arrêté : les extractions ne seront pas traitées')).toBeInTheDocument()
  })

  it("signale une API injoignable sans planter", async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))
    renderApp('/')
    expect(await screen.findAllByText('API injoignable')).not.toHaveLength(0)
    expect(screen.getByText('L’API ne répond pas.')).toBeInTheDocument()
  })
})
