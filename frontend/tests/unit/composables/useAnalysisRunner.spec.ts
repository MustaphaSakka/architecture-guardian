import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useAnalysisRunner } from '@/composables/useAnalysisRunner'
import { ApiError, NetworkError } from '@/services/api/http'
import { analyzeArchitecture } from '@/services/api/architectures'
import { useSessionStore } from '@/stores/session'
import type { ProblemDetail, ReportResponse } from '@/types/api'

import { makeAnalysisReport, makeReport } from '../../fixtures/reports'

vi.mock('@/services/api/architectures', () => ({
  analyzeArchitecture: vi.fn(),
}))

const analyzeArchitectureMock = vi.mocked(analyzeArchitecture)

function problem(code: string): ProblemDetail {
  return {
    type: 'https://architecture-guardian/errors/test',
    title: 'Error',
    status: 500,
    detail: 'An internal error occurred while loading the rule catalog.',
    instance: '/api/v1/architectures/analyze',
    code,
    errors: null,
  }
}

beforeEach(() => {
  setActivePinia(createPinia())
  analyzeArchitectureMock.mockReset()
})

describe('useAnalysisRunner', () => {
  it('requires a loaded workspace before calling the backend', async () => {
    const runner = useAnalysisRunner()

    await expect(runner.run(true)).resolves.toBe(false)

    expect(runner.problem.value?.title).toBe('Aucune architecture chargée')
    expect(analyzeArchitectureMock).not.toHaveBeenCalled()
  })

  it('sends the requested AI mode and stores both M3 and M4 sections', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const report = makeAnalysisReport()
    analyzeArchitectureMock.mockResolvedValue(report)
    const runner = useAnalysisRunner()

    const result = runner.run(true)
    expect(runner.loading.value).toBe(true)

    await expect(result).resolves.toBe(true)
    expect(runner.loading.value).toBe(false)
    expect(runner.problem.value).toBeNull()
    expect(session.analysis).toStrictEqual(report)
    expect(session.evaluation).toStrictEqual(report)
    expect(analyzeArchitectureMock).toHaveBeenCalledWith(
      'workspace.dsl',
      true,
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    )
  })

  it('supports an explicit no-AI request', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    analyzeArchitectureMock.mockResolvedValue(makeAnalysisReport())
    const runner = useAnalysisRunner()

    await runner.run(false)

    expect(analyzeArchitectureMock).toHaveBeenCalledWith('workspace.dsl', false, expect.anything())
  })

  it('keeps the previous M3 and M4 reports when the HTTP call fails', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const previous = makeAnalysisReport()
    session.setAnalyzedReport(previous)
    analyzeArchitectureMock.mockRejectedValue(new ApiError(500, problem('RULE_CATALOG_INVALID')))
    const runner = useAnalysisRunner()

    await expect(runner.run(true)).resolves.toBe(false)

    expect(runner.problem.value?.title).toBe('Catalogue de règles invalide')
    expect(session.analysis).toStrictEqual(previous)
    expect(session.evaluation).toStrictEqual(previous)
  })

  it('maps a network failure without touching the previous reports', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const previous = makeAnalysisReport()
    session.setAnalyzedReport(previous)
    analyzeArchitectureMock.mockRejectedValue(new NetworkError())
    const runner = useAnalysisRunner()

    await expect(runner.run(true)).resolves.toBe(false)

    expect(runner.problem.value?.title).toBe('Backend indisponible')
    expect(session.analysis).toStrictEqual(previous)
    expect(session.evaluation).toStrictEqual(previous)
  })

  it('prevents a second submission while an analysis is in progress', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    let resolveAnalysis: (report: ReportResponse) => void = () => undefined
    analyzeArchitectureMock.mockReturnValue(
      new Promise<ReportResponse>((resolve) => {
        resolveAnalysis = resolve
      }),
    )
    const runner = useAnalysisRunner()

    const first = runner.run(true)
    const second = runner.run(false)

    await expect(second).resolves.toBe(false)
    expect(analyzeArchitectureMock).toHaveBeenCalledTimes(1)

    resolveAnalysis(makeAnalysisReport())
    await expect(first).resolves.toBe(true)
  })

  it('ignores an aborted analysis', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    let rejectAnalysis: (error: unknown) => void = () => undefined
    analyzeArchitectureMock.mockReturnValue(
      new Promise<ReportResponse>((_resolve, reject) => {
        rejectAnalysis = reject
      }),
    )
    const runner = useAnalysisRunner()

    const result = runner.run(true)
    runner.cancel()
    rejectAnalysis(new DOMException('Aborted', 'AbortError'))

    await expect(result).resolves.toBe(false)
    expect(runner.problem.value).toBeNull()
  })
})
