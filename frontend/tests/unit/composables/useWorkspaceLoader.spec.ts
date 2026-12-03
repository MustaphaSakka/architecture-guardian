import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { useWorkspaceLoader } from '@/composables/useWorkspaceLoader'
import { ApiError, NetworkError } from '@/services/api/http'
import { loadArchitecture } from '@/services/api/architectures'
import { useSessionStore } from '@/stores/session'
import type { ProblemDetail, ReportResponse } from '@/types/api'

import { makeAnalysisReport, makeEvaluationReport, makeReport } from '../../fixtures/reports'

vi.mock('@/services/api/architectures', () => ({
  loadArchitecture: vi.fn(),
}))

const loadArchitectureMock = vi.mocked(loadArchitecture)

function problem(code: string): ProblemDetail {
  return {
    type: 'https://architecture-guardian/errors/test',
    title: 'Error',
    status: 404,
    detail: 'Workspace file was not found.',
    instance: '/api/v1/architectures/load',
    code,
    errors: null,
  }
}

beforeEach(() => {
  setActivePinia(createPinia())
  loadArchitectureMock.mockReset()
})

describe('useWorkspaceLoader', () => {
  it('trims the path, loads once and stores the report', async () => {
    loadArchitectureMock.mockResolvedValue(makeReport('load'))
    const session = useSessionStore()
    const loader = useWorkspaceLoader()

    const result = loader.load('  workspace.dsl  ')
    expect(loader.loading.value).toBe(true)

    await expect(result).resolves.toBe(true)
    expect(loader.loading.value).toBe(false)
    expect(loader.problem.value).toBeNull()
    expect(session.workspacePath).toBe('workspace.dsl')
    expect(session.architecture?.architecture.name).toBe('Gestion des Interventions')
    expect(loadArchitectureMock).toHaveBeenCalledWith(
      'workspace.dsl',
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    )
  })

  it('invalidates M3 and M4 results after a successful load', async () => {
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setEvaluation(makeEvaluationReport())
    session.setAnalysis(makeAnalysisReport())
    loadArchitectureMock.mockResolvedValue(makeReport('load'))
    const loader = useWorkspaceLoader()

    await loader.load('examples/interventions-compliant.dsl')

    expect(session.workspacePath).toBe('examples/interventions-compliant.dsl')
    expect(session.evaluation).toBeNull()
    expect(session.analysis).toBeNull()
  })

  it('keeps the previous architecture when a new load fails', async () => {
    const session = useSessionStore()
    const previous = makeReport('load')
    session.setArchitecture('workspace.dsl', previous)
    loadArchitectureMock.mockRejectedValue(new ApiError(404, problem('WORKSPACE_NOT_FOUND')))
    const loader = useWorkspaceLoader()

    await expect(loader.load('missing.dsl')).resolves.toBe(false)

    expect(loader.problem.value?.title).toBe('Workspace introuvable')
    expect(session.workspacePath).toBe('workspace.dsl')
    expect(session.architecture).toStrictEqual(previous)
  })

  it('prevents a second submission while a load is in progress', async () => {
    let resolveLoad: (report: ReportResponse) => void = () => undefined
    loadArchitectureMock.mockReturnValue(
      new Promise<ReportResponse>((resolve) => {
        resolveLoad = resolve
      }),
    )
    const loader = useWorkspaceLoader()

    const first = loader.load('workspace.dsl')
    const second = loader.load('examples/interventions-compliant.dsl')

    await expect(second).resolves.toBe(false)
    expect(loadArchitectureMock).toHaveBeenCalledTimes(1)

    resolveLoad(makeReport('load'))
    await expect(first).resolves.toBe(true)
  })

  it('rejects an empty path without calling the backend', async () => {
    const loader = useWorkspaceLoader()

    await expect(loader.load('   ')).resolves.toBe(false)

    expect(loader.problem.value?.title).toBe('Chemin requis')
    expect(loadArchitectureMock).not.toHaveBeenCalled()
  })

  it('maps a network failure to a backend problem', async () => {
    loadArchitectureMock.mockRejectedValue(new NetworkError())
    const loader = useWorkspaceLoader()

    await expect(loader.load('workspace.dsl')).resolves.toBe(false)

    expect(loader.problem.value?.title).toBe('Backend indisponible')
  })

  it('ignores an aborted request without showing an error', async () => {
    let rejectLoad: (error: unknown) => void = () => undefined
    loadArchitectureMock.mockReturnValue(
      new Promise<ReportResponse>((_resolve, reject) => {
        rejectLoad = reject
      }),
    )
    const loader = useWorkspaceLoader()

    const result = loader.load('workspace.dsl')
    loader.cancel()
    rejectLoad(new DOMException('Aborted', 'AbortError'))

    await expect(result).resolves.toBe(false)
    expect(loader.problem.value).toBeNull()
  })
})
