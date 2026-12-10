import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { vi } from 'vitest'

import { routes } from '../app/routes'

/** Monte l'application complète à une adresse donnée, sans navigateur. */
export function renderApp(path = '/') {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  return {
    router,
    ...render(
      <QueryClientProvider client={queryClient}>
        <RouterProvider router={router} />
      </QueryClientProvider>,
    ),
  }
}

export function mockHealth(body: unknown, status = 200) {
  return vi.spyOn(globalThis, 'fetch').mockResolvedValue(
    new Response(JSON.stringify(body), {
      status,
      headers: { 'Content-Type': 'application/json' },
    }),
  )
}

export const HEALTHY = {
  status: 'ok',
  app: 'STUDYLAB L1',
  version: '0.1.0',
  database: { ok: true, dialect: 'sqlite', schema_revision: '8a55d59ad69a', schema_up_to_date: true },
  worker: { alive: true, last_seen: '2026-12-10T08:00:00Z' },
  tools: { pandoc: true, tesseract: false },
}

type Handler = unknown | ((request: { url: URL; method: string; body: BodyInit | null | undefined }) => unknown)

/**
 * Simule l'API route par route : clé « MÉTHODE /chemin » (sans /api/v1 ni paramètres).
 * Une route absente répond 404 au format problem+json. Renvoie l'espion fetch.
 */
export function mockApi(routes: Record<string, Handler>) {
  return vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
    const url = new URL(String(input), 'http://localhost')
    const method = (init?.method ?? 'GET').toUpperCase()
    const key = `${method} ${url.pathname.replace(/^\/api\/v1/, '')}`
    if (!(key in routes)) {
      return new Response(JSON.stringify({ status: 404, code: 'not_found', detail: `Pas de mock pour ${key}` }), {
        status: 404,
        headers: { 'Content-Type': 'application/problem+json' },
      })
    }
    const handler = routes[key]
    const body = typeof handler === 'function' ? handler({ url, method, body: init?.body }) : handler
    return new Response(JSON.stringify(body), { status: 200, headers: { 'Content-Type': 'application/json' } })
  })
}
