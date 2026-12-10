/**
 * Client HTTP minimal. Toutes les routes passent par /api/v1 (proxy Vite en développement).
 * Les erreurs de l'API arrivent au format application/problem+json et deviennent des ApiError.
 */

export const API_BASE = '/api/v1'

export interface Problem {
  type?: string
  title?: string
  status: number
  code: string
  detail: string
  instance?: string
  [key: string]: unknown
}

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly problem: Problem | null

  constructor(status: number, code: string, message: string, problem: Problem | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.problem = problem
  }
}

export async function apiGet<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      ...init,
      headers: { Accept: 'application/json', ...init?.headers },
    })
  } catch {
    throw new ApiError(0, 'network_error', "L'API ne répond pas. Est-elle lancée ?")
  }

  if (!response.ok) {
    const isProblem = response.headers.get('content-type')?.includes('application/problem+json')
    const problem = isProblem ? ((await response.json()) as Problem) : null
    throw new ApiError(
      response.status,
      problem?.code ?? `http_${response.status}`,
      problem?.detail ?? `Erreur ${response.status}`,
      problem,
    )
  }
  return (await response.json()) as T
}
