import type { HealthResponse } from '@/types/api'

import { requestJson, type RequestOptions } from './http'

/** Read the dependency-free backend health endpoint. */
export function fetchHealth(options: RequestOptions = {}): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/health', { method: 'GET' }, { timeoutMs: 5_000, ...options })
}
