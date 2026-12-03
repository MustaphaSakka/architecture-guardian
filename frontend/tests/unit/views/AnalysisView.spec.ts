import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError } from '@/services/api/http'
import { analyzeArchitecture } from '@/services/api/architectures'
import { useSessionStore } from '@/stores/session'
import type { ProblemDetail } from '@/types/api'
import AnalysisView from '@/views/AnalysisView.vue'

import {
  makeAnalysisReport,
  makeFailedAnalysis,
  makeRefusedAnalysis,
  makeReport,
  makeSkippedAnalysis,
} from '../../fixtures/reports'
import { createTestRouter } from '../../helpers/router'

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

function setupStore() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return { pinia, session: useSessionStore() }
}

async function mountView(pinia: ReturnType<typeof createPinia>) {
  const router = await createTestRouter('/analysis')
  return mount(AnalysisView, { global: { plugins: [pinia, router] } })
}

function buttonByText(wrapper: Awaited<ReturnType<typeof mountView>>, text: string) {
  return wrapper.findAll('button').find((button) => button.text().includes(text))
}

beforeEach(() => {
  analyzeArchitectureMock.mockReset()
})

describe('AnalysisView', () => {
  it('shows an empty state without architecture and never calls the backend', async () => {
    const { pinia } = setupStore()
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('Aucune architecture chargée')
    expect(wrapper.text()).not.toContain("Lancer l'analyse IA")
    expect(analyzeArchitectureMock).not.toHaveBeenCalled()
  })

  it('does not analyze automatically when the page opens', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('Lancer une analyse qualitative')
    expect(wrapper.text()).toContain("Lancer l'analyse IA")
    expect(wrapper.text()).toContain('Lancer sans IA')
    expect(wrapper.text()).toContain('Aucune analyse M4 réalisée')
    expect(wrapper.text()).toContain("Aucune évaluation M3 n'est encore disponible")
    expect(wrapper.text()).toContain("L'analyse IA fournit des recommandations consultatives")
    expect(analyzeArchitectureMock).not.toHaveBeenCalled()
  })

  it('runs an explicit AI analysis and displays the completed results', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    analyzeArchitectureMock.mockResolvedValue(makeAnalysisReport())
    const wrapper = await mountView(pinia)

    await buttonByText(wrapper, "Lancer l'analyse IA")?.trigger('click')
    await flushPromises()

    expect(analyzeArchitectureMock).toHaveBeenCalledWith(
      'workspace.dsl',
      true,
      expect.objectContaining({ signal: expect.any(AbortSignal) }),
    )
    expect(session.analysis).not.toBeNull()
    expect(session.evaluation).not.toBeNull()
    expect(wrapper.get('p.sr-only').text()).toContain('Analyse M4 terminée')
    expect(wrapper.text()).toContain('COMPLETED — Terminée')
    expect(wrapper.text()).toContain('Points de vigilance')
    expect(wrapper.text()).toContain("Synthèse de l'analyse M4")
    expect(wrapper.text()).toContain('Risques architecturaux')
    expect(wrapper.text()).toContain('Recommandations')
    expect(wrapper.text()).toContain('Observations')
    expect(wrapper.text()).toContain('Hypothèses')
    expect(wrapper.text()).toContain('Informations manquantes')
    expect(wrapper.text()).toContain('Quality Gate')
    expect(
      wrapper.findAll('a').some((link) => link.attributes('href') === '/architecture?element=3'),
    ).toBe(true)
  })

  it('distinguishes an explicit no-AI analysis and preserves M3', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    analyzeArchitectureMock.mockResolvedValue(makeAnalysisReport(makeSkippedAnalysis()))
    const wrapper = await mountView(pinia)

    await buttonByText(wrapper, 'Lancer sans IA')?.trigger('click')
    await flushPromises()

    expect(analyzeArchitectureMock).toHaveBeenCalledWith('workspace.dsl', false, expect.anything())
    expect(session.evaluation).not.toBeNull()
    expect(wrapper.text()).toContain('SKIPPED — Ignorée')
    expect(wrapper.text()).toContain('Analyse exécutée sans IA')
    expect(wrapper.text()).toContain("L'évaluation M3 reste disponible et inchangée.")
    expect(wrapper.text()).toContain('Quality Gate')
  })

  it('explains a globally disabled AI without bypassing it', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    analyzeArchitectureMock.mockResolvedValue(makeAnalysisReport(makeSkippedAnalysis()))
    const wrapper = await mountView(pinia)

    await buttonByText(wrapper, "Lancer l'analyse IA")?.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('Analyse IA désactivée')
    expect(wrapper.text()).toContain('désactivée côté backend')
    expect(wrapper.text()).toContain('Contactez')
  })

  it('shows a failed provider and keeps M3 visible', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    analyzeArchitectureMock.mockResolvedValue(
      makeAnalysisReport(makeFailedAnalysis('AI_PROVIDER_UNAVAILABLE')),
    )
    const wrapper = await mountView(pinia)

    await buttonByText(wrapper, "Lancer l'analyse IA")?.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('FAILED — Échouée')
    expect(wrapper.text()).toContain('Provider indisponible')
    expect(wrapper.text()).toContain('Vous pouvez relancer')
    expect(wrapper.text()).toContain('Quality Gate')
    expect(wrapper.text()).not.toContain('Risques architecturaux')
  })

  it('shows a refusal and its motive', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    analyzeArchitectureMock.mockResolvedValue(makeAnalysisReport(makeRefusedAnalysis()))
    const wrapper = await mountView(pinia)

    await buttonByText(wrapper, "Lancer l'analyse IA")?.trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('REFUSED — Refusée')
    expect(wrapper.text()).toContain('Analyse refusée')
    expect(wrapper.text()).toContain('Le fournisseur a refusé de produire une analyse.')
  })

  it('keeps the previous M3 and M4 reports when the HTTP call fails', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const previous = makeAnalysisReport()
    session.setAnalyzedReport(previous)
    analyzeArchitectureMock.mockRejectedValue(new ApiError(500, problem('RULE_CATALOG_INVALID')))
    const wrapper = await mountView(pinia)

    await buttonByText(wrapper, "Lancer l'analyse IA")?.trigger('click')
    await flushPromises()

    expect(wrapper.get('[role="alert"]').text()).toContain('Catalogue de règles invalide')
    expect(session.analysis).toStrictEqual(previous)
    expect(session.evaluation).toStrictEqual(previous)
    expect(wrapper.text()).toContain("Synthèse de l'analyse M4")
  })

  it('invalidates M3 and M4 after a new architecture is loaded', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setAnalyzedReport(makeAnalysisReport())
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain("Synthèse de l'analyse M4")

    session.setArchitecture('examples/interventions-compliant.dsl', makeReport('load'))
    await flushPromises()

    expect(wrapper.text()).toContain('Aucune analyse M4 réalisée')
    expect(wrapper.text()).not.toContain("Synthèse de l'analyse M4")
    expect(wrapper.text()).toContain("Aucune évaluation M3 n'est encore disponible")
  })
})
