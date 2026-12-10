import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import { API_BASE, apiGet, apiSend, queryString } from './client'
import type {
  DashboardStats,
  DocumentDetail,
  DocumentPage,
  DocumentStatus,
  DocumentText,
  DocumentType,
  DocumentUpdate,
  FileFormat,
} from './types'

export interface DocumentFilters {
  q?: string
  format?: FileFormat[]
  doc_type?: DocumentType
  status?: DocumentStatus
  include_archived?: boolean
}

export const documentKeys = {
  all: ['documents'] as const,
  list: (filters: DocumentFilters) => ['documents', 'list', filters] as const,
  detail: (id: string) => ['documents', 'detail', id] as const,
  text: (id: string) => ['documents', 'text', id] as const,
}

export function originalUrl(id: string, download = false) {
  return `${API_BASE}/documents/${id}/original${download ? '?download=true' : ''}`
}

export function previewUrl(id: string) {
  return `${API_BASE}/documents/${id}/preview`
}

export function useDocuments(filters: DocumentFilters, pageSize = 50) {
  return useInfiniteQuery({
    queryKey: documentKeys.list(filters),
    queryFn: ({ pageParam }) =>
      apiGet<DocumentPage>(
        `/documents${queryString({ ...filters, limit: pageSize, cursor: pageParam })}`,
      ),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (last) => last.next_cursor ?? undefined,
  })
}

export function useDocument(id: string) {
  return useQuery({
    queryKey: documentKeys.detail(id),
    queryFn: () => apiGet<DocumentDetail>(`/documents/${id}`),
  })
}

export function useDocumentText(id: string, enabled: boolean) {
  return useQuery({
    queryKey: documentKeys.text(id),
    queryFn: () => apiGet<DocumentText>(`/documents/${id}/text`),
    enabled,
    staleTime: Infinity, // l'original ne change jamais
  })
}

function useDocumentMutation<V>(id: string, run: (vars: V) => Promise<DocumentDetail>) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: run,
    onSuccess: (doc) => {
      client.setQueryData(documentKeys.detail(id), doc)
      void client.invalidateQueries({ queryKey: [...documentKeys.all, 'list'] })
      void client.invalidateQueries({ queryKey: ['dashboard'] })
    },
  })
}

export function useUpdateDocument(id: string) {
  return useDocumentMutation(id, (changes: DocumentUpdate) =>
    apiSend<DocumentDetail>('PATCH', `/documents/${id}`, changes),
  )
}

export function useArchiveDocument(id: string) {
  return useDocumentMutation(id, (archived: boolean) =>
    apiSend<DocumentDetail>('POST', `/documents/${id}/${archived ? 'archive' : 'restore'}`),
  )
}

export function useDashboard() {
  return useQuery({
    queryKey: ['dashboard'],
    queryFn: () => apiGet<DashboardStats>('/dashboard'),
  })
}
