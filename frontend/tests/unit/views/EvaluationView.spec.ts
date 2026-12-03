import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/services/api/http'
import { evaluateArchitecture } from '@/services/api/architectures'
import { useSessionStore } from '@/stores/session'
import type { ProblemDetail } from '@/types/api'
import EvaluationView from '@/views/EvaluationView.vue'

import { makeEvaluationReport, makeReport } from '../../fixtures/reports'
import { createTestRouter } from '../../helpers/router'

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

function setupStore() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return { pinia, session: useSessionStore() }
}

async function mountView(pinia: ReturnType<typeof createPinia>) {
  const router = await createTestRouter('/evaluation')
  return mount(EvaluationView, { global: { plugins: [pinia, router] } })
}

beforeEach(() => {
  evaluateArchitectureMock.mockReset()
})

describe('EvaluationView', () => {
  it('shows an empty state without architecture and never calls the backend', async () => {
    const { pinia } = setupStore()
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('Aucune architecture chargée')
    expect(wrapper.text()).not.toContain("Lancer l'évaluation M3")
    expect(evaluateArchitectureMock).not.toHaveBeenCalled()
  })

  it('does not evaluate automatically when the page opens', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain("Évaluer l'architecture chargée")
    expect(wrapper.text()).toContain("Lancer l'évaluation M3")
    expect(wrapper.text()).toContain('Aucune évaluation réalisée')
    expect(wrapper.text()).toContain('Aucun appel IA')
    expect(evaluateArchitectureMock).not.toHaveBeenCalled()
  })

  it('evaluates explicitly and renders gate, summary and results', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    evaluateArchitectureMock.mockResolvedValue(makeEvaluationReport())
    const wrapper = await mountView(pinia)

    await wrapper
      .findAll('button')
      .find((button) => button.text().includes("Lancer l'évaluation M3"))
      ?.trigger('click')
    await flushPromises()

    expect(evaluateArchitectureMock).toHaveBeenCalledWith(
      'workspace.dsl',
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    )
    expect(session.evaluation).not.toBeNull()
    expect(wrapper.text()).toContain('Quality Gate : FAIL')
    expect(wrapper.text()).toContain('Synthèse M3')
    expect(wrapper.text()).toContain('Résultats des règles')
    expect(wrapper.findAll('details')).toHaveLength(7)
    expect(
      wrapper.findAll('a').some((link) => link.attributes('href') === '/architecture?element=3'),
    ).toBe(true)
  })

  it('keeps the previous evaluation when a new attempt fails', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const previous = makeEvaluationReport()
    session.setEvaluation(previous)
    evaluateArchitectureMock.mockRejectedValue(new ApiError(500, problem('RULE_CATALOG_INVALID')))
    const wrapper = await mountView(pinia)

    await wrapper
      .findAll('button')
      .find((button) => button.text().includes("Lancer l'évaluation M3"))
      ?.trigger('click')
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toContain('Catalogue de règles invalide')
    expect(session.evaluation).toStrictEqual(previous)
    expect(wrapper.text()).toContain('Quality Gate : FAIL')
    expect(wrapper.text()).toContain('Résultats des règles')
  })

  it('invalidates the evaluation after a new architecture is loaded', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setEvaluation(makeEvaluationReport())
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('Résultats des règles')

    session.setArchitecture('examples/interventions-compliant.dsl', makeReport('load'))
    await flushPromises()

    expect(wrapper.text()).toContain('Aucune évaluation réalisée')
    expect(wrapper.text()).not.toContain('Résultats des règles')
  })
})
