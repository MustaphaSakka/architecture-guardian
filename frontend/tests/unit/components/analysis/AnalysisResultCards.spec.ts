import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import type { Component } from 'vue'

import HypothesisCard from '@/components/analysis/HypothesisCard.vue'
import MissingInformationCard from '@/components/analysis/MissingInformationCard.vue'
import ObservationCard from '@/components/analysis/ObservationCard.vue'
import RecommendationCard from '@/components/analysis/RecommendationCard.vue'
import RiskCard from '@/components/analysis/RiskCard.vue'

import { makeAnalysis, makeReport } from '../../../fixtures/reports'
import { createTestRouter } from '../../../helpers/router'

const ANALYSIS = makeAnalysis()
const ELEMENTS_BY_ID = new Map(
  makeReport('load').architecture.elements.map((element) => [element.id, element]),
)

async function mountWithRouter(component: Component, props: Record<string, unknown>) {
  const router = await createTestRouter()
  return mount(component, { props, global: { plugins: [router] } })
}

describe('analysis result cards', () => {
  it('shows a grounded risk with its evidence and C4 link', async () => {
    const wrapper = await mountWithRouter(RiskCard, {
      risk: ANALYSIS.risks[0]!,
      elementsById: ELEMENTS_BY_ID,
    })
    const text = wrapper.text()

    expect(text).toContain('Authentification absente')
    expect(text).toContain('HIGH — Élevée')
    expect(text).toContain('Groundé')
    expect(text).toContain('Confiance : 90 %')
    expect(text).toContain('Règle SEC-001 évaluée en FAIL.')
    expect(text).toContain('API')
    expect(
      wrapper.findAll('a').some((link) => link.attributes('href') === '/architecture?element=3'),
    ).toBe(true)
  })

  it('shows an ungrounded AI-inference risk without presenting it as fact', async () => {
    const wrapper = await mountWithRouter(RiskCard, {
      risk: ANALYSIS.risks[1]!,
      elementsById: ELEMENTS_BY_ID,
    })

    expect(wrapper.text()).toContain('Inférence IA')
    expect(wrapper.text()).toContain('Non groundé')
    expect(wrapper.text()).toContain('Base de données')
  })

  it('shows a recommendation with priority, related risk and evidence', async () => {
    const wrapper = await mountWithRouter(RecommendationCard, {
      recommendation: ANALYSIS.recommendations[1]!,
      elementsById: ELEMENTS_BY_ID,
    })
    const text = wrapper.text()

    expect(text).toContain('Documenter la base de données')
    expect(text).toContain('MEDIUM — Moyenne')
    expect(text).toContain('Non groundé')
    expect(text).toContain('RISK-002')
    expect(text).toContain('Base de données')
    expect(text).toContain('Inférence IA')
  })

  it('shows an observation with its source and C4 reference', async () => {
    const wrapper = await mountWithRouter(ObservationCard, {
      observation: ANALYSIS.observations[1]!,
      elementsById: ELEMENTS_BY_ID,
    })

    expect(wrapper.text()).toContain('Inférence IA')
    expect(wrapper.text()).toContain('Non groundé')
    expect(wrapper.text()).toContain('point de contention')
    expect(wrapper.text()).toContain('Base de données')
  })

  it('labels hypotheses as AI inferences, not facts', async () => {
    const wrapper = await mountWithRouter(HypothesisCard, {
      hypothesis: ANALYSIS.hypotheses[1]!,
      elementsById: ELEMENTS_BY_ID,
    })
    const text = wrapper.text()

    expect(text).toContain('Hypothèse IA — non établie')
    expect(text).toContain('point de défaillance')
    expect(text).toContain('Aucune information de résilience')
    expect(text).toContain('Planificateur')
    expect(
      wrapper.findAll('a').some((link) => link.attributes('href') === '/architecture?element=5'),
    ).toBe(true)
  })

  it('shows missing information with its impact and references', async () => {
    const wrapper = await mountWithRouter(MissingInformationCard, {
      item: ANALYSIS.missing_information[0]!,
      elementsById: ELEMENTS_BY_ID,
    })
    const text = wrapper.text()

    expect(text).toContain('Technologie de la base non déclarée.')
    expect(text).toContain("L'analyse reste partielle")
    expect(text).toContain('Base de données')
    expect(text).toContain('TECH-001')
  })
})
