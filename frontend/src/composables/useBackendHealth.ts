import { ref, type Ref } from 'vue'

import { fetchHealth } from '@/services/api/health'
import { ApiError, NetworkError, ApiTimeoutError } from '@/services/api/http'
import type { HealthResponse } from '@/types/api'

export type BackendStatus = 'checking' | 'online' | 'offline'

export interface BackendHealth {
  status: Ref<BackendStatus>
  health: Ref<HealthResponse | null>
  error: Ref<string | null>
  check: () => Promise<void>
}

function messageFor(error: unknown): string {
  if (error instanceof ApiError) {
    return error.detail
  }
  if (error instanceof NetworkError || error instanceof ApiTimeoutError) {
    return error.message
  }
  return 'Le backend ne répond pas.'
}

/**
 * Shared backend-health state.
 *
 * The layout header and the dashboard both display this state, so a single
 * module-level check is used instead of two independent requests. Concurrent
 * callers share the same in-flight promise.
 */
const status = ref<BackendStatus>('checking')
const health = ref<HealthResponse | null>(null)
const error = ref<string | null>(null)
let inFlight: Promise<void> | null = null

async function performCheck(): Promise<void> {
  status.value = 'checking'
  error.value = null
  try {
    health.value = await fetchHealth()
    status.value = 'online'
  } catch (caught) {
    health.value = null
    status.value = 'offline'
    error.value = messageFor(caught)
  }
}

/** Expose the shared health state and a refresh action. */
export function useBackendHealth(): BackendHealth {
  function check(): Promise<void> {
    if (inFlight === null) {
      inFlight = performCheck().finally(() => {
        inFlight = null
      })
    }
    return inFlight
  }

  return { status, health, error, check }
}
