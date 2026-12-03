import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import AnalysisStatusNotice from '@/components/analysis/AnalysisStatusNotice.vue'

import {
  makeFailedAnalysis,
  makeRefusedAnalysis,
  makeSkippedAnalysis,
} from '../../../fixtures/reports'

describe('AnalysisStatusNotice', () => {
  it('distinguishes an explicit no-AI request', () => {
    const wrapper = mount(AnalysisStatusNotice, {
      props: { analysis: makeSkippedAnalysis(), requestedAi: false },
    })

    expect(wrapper.text()).toContain('SKIPPED — Ignorée')
    expect(wrapper.text()).toContain('Analyse exécutée sans IA')
    expect(wrapper.text()).toContain('Vous avez demandé une analyse sans IA.')
    expect(wrapper.text()).toContain("L'évaluation M3 reste disponible et inchangée.")
  })

  it('explains a globally disabled AI', () => {
    const wrapper = mount(AnalysisStatusNotice, {
      props: { analysis: makeSkippedAnalysis(), requestedAi: true },
    })

    expect(wrapper.text()).toContain('Analyse IA désactivée')
    expect(wrapper.text()).toContain('désactivée côté backend')
    expect(wrapper.text()).toContain('Contactez')
  })

  it('shows a failed provider with a retry hint', () => {
    const wrapper = mount(AnalysisStatusNotice, {
      props: {
        analysis: makeFailedAnalysis('AI_PROVIDER_UNAVAILABLE'),
        requestedAi: true,
      },
    })

    expect(wrapper.text()).toContain('FAILED — Échouée')
    expect(wrapper.text()).toContain('Provider indisponible')
    expect(wrapper.text()).toContain('Le fournisseur IA est injoignable.')
    expect(wrapper.text()).toContain('Vous pouvez relancer')
    expect(wrapper.text()).toContain("L'évaluation M3 reste disponible et inchangée.")
  })

  it('shows a refusal motive without inventing one', () => {
    const wrapper = mount(AnalysisStatusNotice, {
      props: { analysis: makeRefusedAnalysis(), requestedAi: true },
    })

    expect(wrapper.text()).toContain('REFUSED — Refusée')
    expect(wrapper.text()).toContain('Analyse refusée')
    expect(wrapper.text()).toContain('Le fournisseur a refusé de produire une analyse.')
    expect(wrapper.text()).toContain('Code : AI_REFUSED')
  })
})
