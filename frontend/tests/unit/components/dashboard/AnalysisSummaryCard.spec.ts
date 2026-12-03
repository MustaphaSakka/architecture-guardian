import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import AnalysisSummaryCard from '@/components/dashboard/AnalysisSummaryCard.vue'

import { makeAnalysis, makeSkippedAnalysis } from '../../../fixtures/reports'
import { createTestRouter } from '../../../helpers/router'

const CONSULTATIVE_NOTICE =
  "M4 est une analyse qualitative consultative. M3 reste l'autorité pour la conformité et la Quality Gate."

describe('AnalysisSummaryCard', () => {
  it('offers a clear empty state and keeps the M4 notice visible', async () => {
    const router = await createTestRouter()
    const wrapper = mount(AnalysisSummaryCard, {
      props: { analysis: null },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain('Aucune analyse M4')
    expect(wrapper.text()).toContain(CONSULTATIVE_NOTICE)
  })

  it('shows the completed assessment and finding counts', async () => {
    const router = await createTestRouter()
    const wrapper = mount(AnalysisSummaryCard, {
      props: { analysis: makeAnalysis() },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain('COMPLETED — Terminée')
    expect(wrapper.text()).toContain('Points de vigilance')
    expect(wrapper.text()).toContain('Risques')
    expect(wrapper.text()).toContain('Recommandations')
    expect(wrapper.text()).toContain('Observations')
    expect(wrapper.text()).toContain('Hypothèses')
    expect(wrapper.text()).toContain('Informations manquantes')
    expect(wrapper.text()).toContain(CONSULTATIVE_NOTICE)
  })

  it('never presents a skipped analysis as having findings', async () => {
    const router = await createTestRouter()
    const wrapper = mount(AnalysisSummaryCard, {
      props: { analysis: makeSkippedAnalysis() },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain('SKIPPED — Ignorée')
    expect(wrapper.text()).toContain('Analyse non aboutie')
    expect(wrapper.text()).toContain('AI_DISABLED')
    expect(wrapper.text()).not.toContain('Risques')
    expect(wrapper.text()).not.toContain('Recommandations')
    expect(wrapper.text()).toContain(CONSULTATIVE_NOTICE)
  })
})
