import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useSessionStore } from '@/stores/session'
import ReportView from '@/views/ReportView.vue'

import {
  makeAnalysisReport,
  makeEvaluationReport,
  makeFailedAnalysis,
  makeRefusedAnalysis,
  makeReport,
  makeSkippedAnalysis,
} from '../../fixtures/reports'
import { createTestRouter } from '../../helpers/router'

function setupStore() {
  const pinia = createPinia()
  setActivePinia(pinia)
  return { pinia, session: useSessionStore() }
}

async function mountView(pinia: ReturnType<typeof createPinia>) {
  const router = await createTestRouter('/report')
  return mount(ReportView, { global: { plugins: [pinia, router] } })
}

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn())
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('ReportView', () => {
  it('shows an empty state without architecture and never generates a report', async () => {
    const { pinia } = setupStore()
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('Aucune architecture chargée')
    expect(wrapper.text()).not.toContain('Exporter le rapport')
    expect(fetch).not.toHaveBeenCalled()
  })

  it('shows a partial architecture-only report', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('Rapport partiel')
    expect(wrapper.text()).toContain('Rapport de chargement')
    expect(wrapper.text()).toContain('Aucun rapport M3 disponible')
    expect(wrapper.text()).toContain('Aucun rapport M4 disponible')
    expect(fetch).not.toHaveBeenCalled()
  })

  it('shows an M3-only report with an explicit missing M4', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setEvaluation(makeEvaluationReport())
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('Rapport partiel')
    expect(wrapper.text()).toContain('Quality Gate : FAIL')
    expect(wrapper.text()).toContain('Résultats des règles')
    expect(wrapper.text()).toContain('Rapport M3')
    expect(wrapper.text()).toContain('Aucun rapport M4 disponible')
    expect(wrapper.text()).not.toContain("Synthèse de l'analyse M4")
    expect(fetch).not.toHaveBeenCalled()
  })

  it('shows a complete M3 + M4 report', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setAnalyzedReport(makeAnalysisReport(), true)
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('Rapport complet')
    expect(wrapper.text()).toContain('M3 et M4 sont disponibles.')
    expect(wrapper.text()).toContain('Rapport M3 + M4')
    expect(wrapper.text()).toContain('avec IA')
    expect(wrapper.text()).toContain('Quality Gate : FAIL')
    expect(wrapper.text()).toContain('Résultats des règles')
    expect(wrapper.text()).toContain("Synthèse de l'analyse M4")
    expect(wrapper.text()).toContain('Risques architecturaux')
    expect(fetch).not.toHaveBeenCalled()
  })

  it('keeps M3 when M4 is skipped and marks the report as partial', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setAnalyzedReport(makeAnalysisReport(makeSkippedAnalysis()), false)
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('Rapport partiel')
    expect(wrapper.text()).toContain('SKIPPED — Ignorée')
    expect(wrapper.text()).toContain('Analyse exécutée sans IA')
    expect(wrapper.text()).toContain('Résultats des règles')
    expect(wrapper.text()).toContain('sans IA')
    expect(wrapper.text()).not.toContain("Synthèse de l'analyse M4")
  })

  it('keeps M3 when M4 fails and never shows invented M4 results', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setAnalyzedReport(makeAnalysisReport(makeFailedAnalysis()), true)
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('Rapport partiel')
    expect(wrapper.text()).toContain('FAILED — Échouée')
    expect(wrapper.text()).toContain('Provider indisponible')
    expect(wrapper.text()).toContain('Résultats des règles')
    expect(wrapper.text()).toContain('Quality Gate : FAIL')
    expect(wrapper.text()).not.toContain('Risques architecturaux')
  })

  it('shows a refused M4 status while keeping M3', async () => {
    const { pinia, session } = setupStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setAnalyzedReport(makeAnalysisReport(makeRefusedAnalysis()), true)
    const wrapper = await mountView(pinia)

    expect(wrapper.text()).toContain('REFUSED — Refusée')
    expect(wrapper.text()).toContain('Analyse refusée')
    expect(wrapper.text()).toContain('Résultats des règles')
  })
})
