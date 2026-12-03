import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import AnalysisSummaryCard from '@/components/analysis/AnalysisSummaryCard.vue'

import { makeAnalysis } from '../../../fixtures/reports'

describe('AnalysisSummaryCard', () => {
  it('shows the assessment, summary and safe metadata', () => {
    const wrapper = mount(AnalysisSummaryCard, {
      props: { analysis: makeAnalysis() },
    })
    const text = wrapper.text()

    expect(text).toContain('COMPLETED — Terminée')
    expect(text).toContain('Points de vigilance')
    expect(text).toContain('Analyse qualitative de test.')
    expect(text).toContain('mock')
    expect(text).toContain('42 ms')
    expect(text).toContain('100 / 200')
    expect(text).toContain('1200')
    expect(text).toContain('Oui')
    expect(text).toContain('Éléments omis')
    expect(text).toContain('Relations omises')
    expect(text).toContain('Règles omises')
    expect(text).toContain('stop')
    expect(text).toContain('UNGROUNDED_REFERENCE')
    expect(text).toContain('Le contexte a été borné.')
  })

  it('does not expose prompt or raw response content', () => {
    const wrapper = mount(AnalysisSummaryCard, {
      props: { analysis: makeAnalysis() },
    })

    expect(wrapper.text()).not.toContain('prompt')
    expect(wrapper.text()).not.toContain('raw response')
  })
})
