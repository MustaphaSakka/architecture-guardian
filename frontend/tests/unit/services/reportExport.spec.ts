import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/services/api/http'
import {
  buildReportFilename,
  fetchReportExport,
  parseContentDispositionFilename,
  reportRequestBody,
  ReportExportError,
  sanitizeFilename,
} from '@/services/reporting/reportExport'

import { jsonResponse, textResponse } from '../../helpers/fetch'

beforeEach(() => {
  vi.stubEnv('VITE_API_BASE_URL', '')
})

afterEach(() => {
  vi.unstubAllGlobals()
  vi.unstubAllEnvs()
})

describe('report export helpers', () => {
  it('builds the analyze body with the explicit AI mode', () => {
    expect(reportRequestBody('analyze', 'workspace.dsl', false)).toEqual({
      workspace_path: 'workspace.dsl',
      enable_ai: false,
    })
    expect(reportRequestBody('evaluate', 'workspace.dsl', true)).toEqual({
      workspace_path: 'workspace.dsl',
    })
  })

  it('sanitizes server filenames and generated names', () => {
    expect(sanitizeFilename('../secret.md')).toBe('secret.md')
    expect(sanitizeFilename('..\\..\\secret.json')).toBe('secret.json')
    expect(sanitizeFilename('...')).toBe('')
    expect(buildReportFilename('evaluate', 'examples/interventions-compliant.dsl', 'json')).toBe(
      'architecture-guardian-evaluate-interventions-compliant.json',
    )
  })

  it('parses quoted, plain and UTF-8 content dispositions', () => {
    expect(parseContentDispositionFilename('attachment; filename="report.md"')).toBe('report.md')
    expect(parseContentDispositionFilename('attachment; filename=report.json')).toBe('report.json')
    expect(parseContentDispositionFilename("attachment; filename*=UTF-8''rapport%20final.md")).toBe(
      'rapport final.md',
    )
    expect(parseContentDispositionFilename(null)).toBeNull()
  })
})

describe('fetchReportExport', () => {
  it('fetches a JSON report from the evaluate endpoint', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(textResponse('{"schema_version":"1.1"}', 200, 'application/json'))
    vi.stubGlobal('fetch', fetchMock)

    const report = await fetchReportExport({
      kind: 'evaluate',
      workspacePath: 'workspace.dsl',
      format: 'json',
    })

    expect(report).toMatchObject({
      text: '{"schema_version":"1.1"}',
      filename: 'architecture-guardian-evaluate-workspace.json',
      mimeType: 'application/json',
      format: 'json',
      kind: 'evaluate',
    })
    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/v1/architectures/evaluate?format=json')
    const init = fetchMock.mock.calls[0]?.[1] as RequestInit
    expect(JSON.parse(String(init.body))).toEqual({ workspace_path: 'workspace.dsl' })
    expect((init.headers as Headers).get('Accept')).toBe('application/json')
  })

  it('fetches a backend-rendered Markdown report and uses the server filename', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValue(
        textResponse(
          '# Rapport',
          200,
          'text/markdown; charset=utf-8',
          'attachment; filename="custom.md"',
        ),
      )
    vi.stubGlobal('fetch', fetchMock)

    const report = await fetchReportExport({
      kind: 'analyze',
      workspacePath: 'workspace.dsl',
      format: 'markdown',
      enableAi: false,
    })

    expect(report).toMatchObject({
      text: '# Rapport',
      filename: 'custom.md',
      mimeType: 'text/markdown',
      format: 'markdown',
      kind: 'analyze',
    })
    expect(fetchMock.mock.calls[0]?.[0]).toBe('/api/v1/architectures/analyze?format=markdown')
    const init = fetchMock.mock.calls[0]?.[1] as RequestInit
    expect(JSON.parse(String(init.body))).toEqual({
      workspace_path: 'workspace.dsl',
      enable_ai: false,
    })
    expect((init.headers as Headers).get('Accept')).toBe('text/markdown')
  })

  it('keeps problem+json errors as ApiError', async () => {
    const problem = {
      type: 'https://architecture-guardian/errors/internal-error',
      title: 'Internal Server Error',
      status: 500,
      detail: 'An internal error occurred.',
      instance: '/api/v1/architectures/evaluate',
      code: 'INTERNAL_ERROR',
      errors: null,
    }
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(jsonResponse(problem, 500, 'application/problem+json')),
    )

    await expect(
      fetchReportExport({
        kind: 'evaluate',
        workspacePath: 'workspace.dsl',
        format: 'json',
      }),
    ).rejects.toBeInstanceOf(ApiError)
  })

  it('rejects a successful response with the wrong MIME type', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(textResponse('{"detail":"erreur"}', 200, 'application/json')),
    )

    await expect(
      fetchReportExport({
        kind: 'evaluate',
        workspacePath: 'workspace.dsl',
        format: 'markdown',
      }),
    ).rejects.toBeInstanceOf(ReportExportError)
  })
})
