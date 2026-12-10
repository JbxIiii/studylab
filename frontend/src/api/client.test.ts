import { describe, expect, it, vi } from 'vitest'

import { ApiError, apiGet } from './client'

describe('apiGet', () => {
  it('transforme une réponse problem+json en ApiError avec son code métier', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      new Response(JSON.stringify({ status: 404, code: 'not_found', detail: 'Not Found' }), {
        status: 404,
        headers: { 'Content-Type': 'application/problem+json' },
      }),
    )
    const error = await apiGet('/nexiste-pas').catch((e: unknown) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 404, code: 'not_found' })
  })

  it('signale une API injoignable par un code dédié', async () => {
    vi.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Failed to fetch'))
    await expect(apiGet('/health')).rejects.toMatchObject({ code: 'network_error', status: 0 })
  })
})
