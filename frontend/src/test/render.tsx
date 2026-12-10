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
