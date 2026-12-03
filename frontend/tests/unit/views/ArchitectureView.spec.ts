import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/services/api/http'
import { loadArchitecture } from '@/services/api/architectures'
import { useSessionStore } from '@/stores/session'
import type { ProblemDetail } from '@/types/api'
import ArchitectureView from '@/views/ArchitectureView.vue'

import { makeAnalysisReport, makeEvaluationReport, makeReport } from '../../fixtures/reports'
import { createTestRouter } from '../../helpers/router'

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

function setupStore() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return { pinia, session: useSessionStore() }
}

async function mountView(pinia: ReturnType<typeof createPinia>, path = '/architecture') {
  const router = await createTestRouter(path)
  return mount(ArchitectureView, { global: { plugins: [pinia, router] } })
}

beforeEach(() => {
  loadArchitectureMock.mockReset()
})

describe('ArchitectureView', () => {
  it('prefills the path from the URL without loading automatically', async () => {
    const { pinia } = setupStore()
    const wrapper = await mountView(
      pinia,
      '/architecture?workspace=examples/interventions-non-compliant.dsl',
    )

    expect((wrapper.get('input[name="workspace-path"]').element as HTMLInputElement).value).toBe(
      'examples/interventions-non-compliant.dsl',
    )
    expect(loadArchitectureMock).not.toHaveBeenCalled()
  })

  it('also prefills from the last session path when the URL is empty', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))

    const wrapper = await mountView(pinia)

    expect((wrapper.get('input[name="workspace-path"]').element as HTMLInputElement).value).toBe(
      'workspace.dsl',
    )
    expect(loadArchitectureMock).not.toHaveBeenCalled()
  })

  it('fills the field from an example without loading', async () => {
    const { pinia } = setupStore()
    const wrapper = await mountView(pinia)
    const button = wrapper
      .findAll('fieldset button')
      .find((candidate) => candidate.text().includes('Conforme'))

    await button?.trigger('click')

    expect((wrapper.get('input[name="workspace-path"]').element as HTMLInputElement).value).toBe(
      'examples/interventions-compliant.dsl',
    )
    expect(loadArchitectureMock).not.toHaveBeenCalled()
  })

  it('loads on explicit submission, updates the store and invalidates M3/M4', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setEvaluation(makeEvaluationReport())
    session.setAnalysis(makeAnalysisReport())
    loadArchitectureMock.mockResolvedValue(makeReport('load'))
    const wrapper = await mountView(pinia)

    await wrapper
      .get('input[name="workspace-path"]')
      .setValue('examples/interventions-compliant.dsl')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(loadArchitectureMock).toHaveBeenCalledWith(
      'examples/interventions-compliant.dsl',
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    )
    expect(session.workspacePath).toBe('examples/interventions-compliant.dsl')
    expect(session.evaluation).toBeNull()
    expect(session.analysis).toBeNull()
    expect(wrapper.text()).toContain('Architecture chargée')
    expect(wrapper.text()).toContain('Éléments C4')
    expect(wrapper.text()).toContain('Relations C4')
    expect(wrapper.text()).toContain('Client')
  })

  it('keeps the previous architecture visible after a failed attempt', async () => {
    const { pinia, session } = setupStore()
    const previous = makeReport('load')
    session.setArchitecture('workspace.dsl', previous)
    loadArchitectureMock.mockRejectedValue(new ApiError(404, problem('WORKSPACE_NOT_FOUND')))
    const wrapper = await mountView(pinia)

    await wrapper.get('input[name="workspace-path"]').setValue('missing.dsl')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toContain('Workspace introuvable')
    expect(session.workspacePath).toBe('workspace.dsl')
    expect(session.architecture).toStrictEqual(previous)
    expect(wrapper.text()).toContain(
      'La dernière architecture chargée reste disponible ci-dessous.',
    )
    expect(wrapper.text()).toContain('Architecture chargée')
    expect(wrapper.text()).toContain('Éléments C4')
    expect(wrapper.text()).toContain('Client')
  })

  it('resets explorer filters and selection after a new successful load', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const nextReport = { ...makeReport('load'), generated_at: '2026-12-03T01:00:00Z' }
    loadArchitectureMock.mockResolvedValue(nextReport)
    const wrapper = await mountView(pinia)

    const elementSearch = wrapper.findAll('input[type="search"]')[0]
    await elementSearch?.setValue('planif')
    const elementButton = wrapper
      .findAll('button')
      .find((candidate) => candidate.text().includes('Planificateur'))
    await elementButton?.trigger('click')

    expect(wrapper.text()).toContain("Détail de l'élément")

    await wrapper
      .get('input[name="workspace-path"]')
      .setValue('examples/interventions-compliant.dsl')
    await wrapper.get('form').trigger('submit')
    await flushPromises()

    const newSearch = wrapper.findAll('input[type="search"]')[0]
    expect((newSearch?.element as HTMLInputElement).value).toBe('')
    expect(wrapper.text()).not.toContain("Détail de l'élément")
    expect(wrapper.text()).toContain('5 éléments affichés')
  })

  it('opens the element referenced by the URL and shows a neutral notice when it is unknown', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))

    const existing = await mountView(pinia, '/architecture?element=3')
    expect(existing.text()).toContain("Détail de l'élément")
    expect(existing.text()).toContain('API REST')

    const missing = await mountView(pinia, '/architecture?element=ghost')
    expect(missing.text()).toContain(
      "L'élément référencé (ghost) est introuvable dans l'architecture chargée.",
    )
  })

  it('exposes an explicit evaluation action without triggering it', async () => {
    const { pinia, session } = setupStore()
    const previous = makeReport('load')
    session.setArchitecture('workspace.dsl', previous)
    const wrapper = await mountView(pinia)

    const evaluationLink = wrapper.get('a[href="/evaluation"]')

    expect(evaluationLink.text()).toContain("Lancer l'évaluation M3")
    expect(session.evaluation).toBeNull()
  })
})
