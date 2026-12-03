import { flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useSessionStore } from '@/stores/session'
import DashboardView from '@/views/DashboardView.vue'

import {
  makeAnalysisReport,
  makeEvaluationReport,
  makeReport,
  makeSkippedAnalysis,
} from '../../fixtures/reports'
import { jsonResponse } from '../../helpers/fetch'
import { createTestRouter } from '../../helpers/router'

beforeEach(() => {
  setActivePinia(createPinia())
  vi.stubGlobal(
    'fetch',
    vi.fn().mockResolvedValue(
      jsonResponse({
        status: 'ok',
        application: 'architecture-guardian',
        version: '0.1.0',
        environment: 'test',
      }),
    ),
  )
})

afterEach(() => {
  vi.unstubAllGlobals()
})

async function mountDashboard() {
  const router = await createTestRouter()
  const wrapper = mount(DashboardView, { global: { plugins: [router] } })
  await flushPromises()
  return wrapper
}

describe('DashboardView', () => {
  it('shows honest empty states and the demo starting point', async () => {
    const wrapper = await mountDashboard()

    expect(wrapper.text()).toContain('Tableau de bord')
    expect(wrapper.get('[data-backend-status="online"]').text()).toContain('En ligne')
    expect(wrapper.text()).toContain('Aucune architecture chargée')
    expect(wrapper.text()).toContain('Aucune évaluation M3')
    expect(wrapper.text()).toContain('Aucune analyse M4')
    expect(wrapper.text()).toContain('Démarrer une démonstration')
    expect(wrapper.text()).toContain(
      "M4 est une analyse qualitative consultative. M3 reste l'autorité pour la conformité et la Quality Gate.",
    )
  })

  it('summarizes the session reports already in the store', async () => {
    const store = useSessionStore()
    store.setArchitecture('workspace.dsl', makeReport('load'))
    store.setEvaluation(makeEvaluationReport())
    store.setAnalysis(makeAnalysisReport())

    const wrapper = await mountDashboard()

    expect(wrapper.text()).toContain('Gestion des Interventions')
    expect(wrapper.text()).toContain('Quality Gate : FAIL')
    expect(wrapper.text()).toContain('Dernière analyse M4 (consultative)')
    expect(wrapper.text()).toContain('Points de vigilance')
    expect(wrapper.text()).toContain('Risques')
  })

  it('keeps M3 visible when M4 is skipped', async () => {
    const store = useSessionStore()
    store.setArchitecture('workspace.dsl', makeReport('load'))
    store.setEvaluation(makeEvaluationReport())
    store.setAnalysis(makeAnalysisReport(makeSkippedAnalysis()))

    const wrapper = await mountDashboard()

    expect(wrapper.text()).toContain('Quality Gate : FAIL')
    expect(wrapper.text()).toContain('SKIPPED — Ignorée')
    expect(wrapper.text()).toContain('Analyse non aboutie')
    expect(wrapper.text()).toContain('AI_DISABLED')
  })
})
