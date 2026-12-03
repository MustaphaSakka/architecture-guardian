import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useEvaluationRunner } from '@/composables/useEvaluationRunner'
import { ApiError, NetworkError } from '@/services/api/http'
import { evaluateArchitecture } from '@/services/api/architectures'
import { useSessionStore } from '@/stores/session'
import type { ProblemDetail, ReportResponse } from '@/types/api'

import { makeAnalysisReport, makeEvaluationReport, makeReport } from '../../fixtures/reports'

vi.mock('@/services/api/architectures', () => ({
  evaluateArchitecture: vi.fn(),
}))

const evaluateArchitectureMock = vi.mocked(evaluateArchitecture)

function problem(code: string): ProblemDetail {
  return {
    type: 'https://architecture-guardian/errors/test',
    title: 'Error',
    status: 500,
    detail: 'An internal error occurred while loading the rule catalog.',
    instance: '/api/v1/architectures/evaluate',
    code,
    errors: null,
  }
}

beforeEach(() => {
  setActivePinia(createPinia())
  evaluateArchitectureMock.mockReset()
})

describe('useEvaluationRunner', () => {
  it('requires a loaded workspace before calling the backend', async () => {
    const runner = useEvaluationRunner()

    await expect(runner.run()).resolves.toBe(false)

    expect(runner.problem.value?.title).toBe('Aucune architecture chargée')
    expect(evaluateArchitectureMock).not.toHaveBeenCalled()
  })

  it('evaluates the stored workspace and saves the report', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const report = makeEvaluationReport()
    evaluateArchitectureMock.mockResolvedValue(report)
    const runner = useEvaluationRunner()

    const result = runner.run()
    expect(runner.loading.value).toBe(true)

    await expect(result).resolves.toBe(true)
    expect(runner.loading.value).toBe(false)
    expect(runner.problem.value).toBeNull()
    expect(session.evaluation).toStrictEqual(report)
    expect(evaluateArchitectureMock).toHaveBeenCalledWith(
      'workspace.dsl',
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    )
  })

  it('keeps the previous evaluation when a new attempt fails', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const previous = makeEvaluationReport()
    session.setEvaluation(previous)
    evaluateArchitectureMock.mockRejectedValue(new ApiError(500, problem('RULE_CATALOG_INVALID')))
    const runner = useEvaluationRunner()

    await expect(runner.run()).resolves.toBe(false)

    expect(runner.problem.value?.title).toBe('Catalogue de règles invalide')
    expect(session.evaluation).toStrictEqual(previous)
  })

  it('maps a network failure without touching the previous report', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const previous = makeEvaluationReport()
    session.setEvaluation(previous)
    evaluateArchitectureMock.mockRejectedValue(new NetworkError())
    const runner = useEvaluationRunner()

    await expect(runner.run()).resolves.toBe(false)

    expect(runner.problem.value?.title).toBe('Backend indisponible')
    expect(session.evaluation).toStrictEqual(previous)
  })

  it('prevents a second submission while an evaluation is in progress', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    let resolveEvaluation: (report: ReportResponse) => void = () => undefined
    evaluateArchitectureMock.mockReturnValue(
      new Promise<ReportResponse>((resolve) => {
        resolveEvaluation = resolve
      }),
    )
    const runner = useEvaluationRunner()

    const first = runner.run()
    const second = runner.run()

    await expect(second).resolves.toBe(false)
    expect(evaluateArchitectureMock).toHaveBeenCalledTimes(1)

    resolveEvaluation(makeEvaluationReport())
    await expect(first).resolves.toBe(true)
  })

  it('clears the previous M4 analysis after a successful evaluation', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setAnalysis(makeAnalysisReport())
    evaluateArchitectureMock.mockResolvedValue(makeEvaluationReport())
    const runner = useEvaluationRunner()

    await runner.run()

    expect(session.analysis).toBeNull()
  })

  it('ignores an aborted evaluation', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    let rejectEvaluation: (error: unknown) => void = () => undefined
    evaluateArchitectureMock.mockReturnValue(
      new Promise<ReportResponse>((_resolve, reject) => {
        rejectEvaluation = reject
      }),
    )
    const runner = useEvaluationRunner()

    const result = runner.run()
    runner.cancel()
    rejectEvaluation(new DOMException('Aborted', 'AbortError'))

    await expect(result).resolves.toBe(false)
    expect(runner.problem.value).toBeNull()
  })
})
