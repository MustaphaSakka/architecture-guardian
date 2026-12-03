import type { ProblemDetail } from '@/types/api'

const DEFAULT_TIMEOUT_MS = 60_000

export interface RequestOptions {
  /** Cancels the request from the caller (for example when a view unmounts). */
  signal?: AbortSignal
  /** Overrides the default client-side timeout. */
  timeoutMs?: number
}

/** A non-2xx response returned by the REST API. */
export class ApiError extends Error {
  readonly status: number
  readonly code: string | null
  readonly title: string
  readonly detail: string
  readonly errors: ProblemDetail['errors']

  constructor(status: number, problem: ProblemDetail | null) {
    const detail = problem?.detail ?? 'La requête a échoué.'
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.code = problem?.code ?? null
    this.title = problem?.title ?? 'Erreur HTTP'
    this.detail = detail
    this.errors = problem?.errors ?? null
  }
}

/** The backend could not be reached at the network level. */
export class NetworkError extends Error {
  constructor() {
    super("Le backend est injoignable. Vérifiez qu'il est démarré.")
    this.name = 'NetworkError'
  }
}

/** The request exceeded its client-side timeout. */
export class ApiTimeoutError extends Error {
  constructor() {
    super("Le backend n'a pas répondu dans le délai imparti.")
    this.name = 'ApiTimeoutError'
  }
}

function apiBaseUrl(): string {
  const configured = import.meta.env.VITE_API_BASE_URL?.trim() ?? ''
  return configured.endsWith('/') ? configured.slice(0, -1) : configured
}

/** Builds an absolute or same-origin URL for an API path. */
export function apiUrl(path: string): string {
  const normalized = path.startsWith('/') ? path : `/${path}`
  return `${apiBaseUrl()}${normalized}`
}

function isProblemDetail(value: unknown): value is ProblemDetail {
  if (typeof value !== 'object' || value === null) {
    return false
  }
  const candidate = value as Record<string, unknown>
  return (
    typeof candidate['title'] === 'string' &&
    typeof candidate['detail'] === 'string' &&
    typeof candidate['status'] === 'number'
  )
}

async function readBody(response: Response): Promise<unknown> {
  const contentType = response.headers.get('content-type') ?? ''
  if (!contentType.includes('json')) {
    return null
  }
  try {
    return await response.json()
  } catch {
    return null
  }
}

/**
 * Perform one JSON request with a bounded timeout.
 *
 * Error responses are normalized to `ApiError`, which keeps the stable
 * `application/problem+json` code returned by the backend.
 */
export async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  options: RequestOptions = {},
): Promise<T> {
  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS
  const signals: AbortSignal[] = [AbortSignal.timeout(timeoutMs)]
  if (options.signal) {
    signals.push(options.signal)
  }

  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  if (init.body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  let response: Response
  try {
    response = await fetch(apiUrl(path), {
      ...init,
      headers,
      signal: AbortSignal.any(signals),
    })
  } catch (error) {
    if (error instanceof DOMException && error.name === 'TimeoutError') {
      throw new ApiTimeoutError()
    }
    if (error instanceof DOMException && error.name === 'AbortError') {
      throw error
    }
    throw new NetworkError()
  }

  if (!response.ok) {
    const body = await readBody(response)
    throw new ApiError(response.status, isProblemDetail(body) ? body : null)
  }

  return (await readBody(response)) as T
}
