import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ReportExecutiveSummary from '@/components/reporting/ReportExecutiveSummary.vue'

import { makeAnalysis, makeEvaluation, makeReport } from '../../../fixtures/reports'
import { createTestRouter } from '../../../helpers/router'

const ARCHITECTURE = makeReport('load').architecture

describe('ReportExecutiveSummary', () => {
  it('summarizes architecture, M3 and M4 statuses', async () => {
    const router = await createTestRouter()
    const wrapper = mount(ReportExecutiveSummary, {
      props: {
        architecture: ARCHITECTURE,
        evaluation: makeEvaluation(),
        analysis: makeAnalysis(),
      },
      global: { plugins: [router] },
    })
    const text = wrapper.text()

    expect(text).toContain('Synthèse exécutive')
    expect(text).toContain('Gestion des Interventions')
    expect(text).toContain('workspace.dsl')
    expect(text).toContain('Statut global M3')
    expect(text).toContain('Quality Gate M3')
    expect(text).toContain('FAIL — Non conforme')
    expect(text).toContain('Analyse M4')
    expect(text).toContain('COMPLETED — Terminée')
    expect(text).toContain('Points de vigilance')
    expect(wrapper.findAll('a').map((link) => link.attributes('href'))).toEqual([
      '/architecture',
      '/evaluation',
      '/analysis',
    ])
  })

  it('shows explicit missing-report labels', async () => {
    const router = await createTestRouter()
    const wrapper = mount(ReportExecutiveSummary, {
      props: { architecture: ARCHITECTURE, evaluation: null, analysis: null },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain('Aucun rapport M3')
    expect(wrapper.text()).toContain('Non disponible')
    expect(wrapper.text()).toContain('Aucun rapport M4')
  })
})
