import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError, NetworkError, apiUrl, requestJson } from '@/services/api/http'

import { jsonResponse } from '../../helpers/fetch'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
})

describe('apiUrl', () => {
  it('uses a same-origin path when no base URL is configured', () => {
    vi.stubEnv('VITE_API_BASE_URL', '')
    expect(apiUrl('/health')).toBe('/health')
  })

  it('joins a configured base URL without duplicating slashes', () => {
    vi.stubEnv('VITE_API_BASE_URL', 'http://api.test/')
    expect(apiUrl('/health')).toBe('http://api.test/health')
  })
})

describe('requestJson', () => {
  it('returns parsed JSON on success', async () => {
    const fetchMock = vi.fn().mockResolvedValue(jsonResponse({ status: 'ok' }))
    vi.stubGlobal('fetch', fetchMock)

    await expect(requestJson('/health')).resolves.toEqual({ status: 'ok' })
    expect(fetchMock).toHaveBeenCalledTimes(1)
  })

  it('maps a problem+json response to ApiError', async () => {
    const problem = {
      type: 'https://architecture-guardian/errors/workspace-not-found',
      title: 'Not Found',
      status: 404,
      detail: 'Workspace file was not found.',
      instance: '/api/v1/architectures/load',
      code: 'WORKSPACE_NOT_FOUND',
      errors: null,
    }
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse(problem, 404, 'application/problem+json')),
    )

    const error = await requestJson('/api/v1/architectures/load').catch((caught) => caught)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({
      status: 404,
      code: 'WORKSPACE_NOT_FOUND',
      detail: 'Workspace file was not found.',
    })
  })

  it('keeps a generic message for an error without a problem body', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(jsonResponse('<html>', 500, 'text/html')))

    const error = await requestJson('/api/v1/architectures/load').catch((caught) => caught)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 500, code: null })
  })

  it('maps a network failure to NetworkError', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

    await expect(requestJson('/health')).rejects.toBeInstanceOf(NetworkError)
  })
})
