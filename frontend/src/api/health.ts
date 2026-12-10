import { useQuery } from '@tanstack/react-query'

import { apiGet } from './client'

/** Miroir du schéma HealthResponse du backend (app/schemas/health.py). */
export interface HealthResponse {
  status: 'ok' | 'degraded'
  app: string
  version: string
  database: {
    ok: boolean
    dialect: string
    schema_revision: string | null
    schema_up_to_date: boolean
  }
  worker: { alive: boolean; last_seen: string | null }
  tools: { pandoc: boolean; tesseract: boolean }
}

export function fetchHealth(): Promise<HealthResponse> {
  return apiGet<HealthResponse>('/health')
}

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
    refetchInterval: 15_000,
    retry: false,
  })
}

export type SystemState = 'loading' | 'ok' | 'degraded' | 'offline'

export function systemState(query: ReturnType<typeof useHealth>): SystemState {
  if (query.isPending) return 'loading'
  if (query.isError) return 'offline'
  return query.data.status === 'ok' ? 'ok' : 'degraded'
}
