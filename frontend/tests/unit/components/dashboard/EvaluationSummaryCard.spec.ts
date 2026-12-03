import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import EvaluationSummaryCard from '@/components/dashboard/EvaluationSummaryCard.vue'

import { makeEvaluation } from '../../../fixtures/reports'
import { createTestRouter } from '../../../helpers/router'

describe('EvaluationSummaryCard', () => {
  it('offers a clear empty state', async () => {
    const router = await createTestRouter()
    const wrapper = mount(EvaluationSummaryCard, {
      props: { evaluation: null },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain('Aucune évaluation M3')
    expect(wrapper.get('a').attributes('href')).toBe('/evaluation')
  })

  it('makes the quality gate and rule counts explicit', async () => {
    const router = await createTestRouter()
    const wrapper = mount(EvaluationSummaryCard, {
      props: { evaluation: makeEvaluation() },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain('Quality Gate : FAIL')
    expect(wrapper.text()).toContain('SEC-001')
    expect(wrapper.text()).toContain('FAIL — Non conforme')
    expect(wrapper.text()).toContain('Règles évaluées')
    expect(wrapper.text()).toContain('NOT_APPLICABLE')

    const severityItems = wrapper.findAll('ul li')
    const high = severityItems.find((item) => item.text().includes('HIGH'))
    const medium = severityItems.find((item) => item.text().includes('MEDIUM'))
    const info = severityItems.find((item) => item.text().includes('INFO'))

    expect(high?.text()).toContain('2')
    expect(medium?.text()).toContain('1')
    expect(info?.text()).toContain('0')
  })

  it('uses a level-three gate heading inside the dashboard card', async () => {
    const router = await createTestRouter()
    const wrapper = mount(EvaluationSummaryCard, {
      props: { evaluation: makeEvaluation() },
      global: { plugins: [router] },
    })

    const gateHeading = wrapper
      .findAll('h3')
      .find((heading) => heading.text().includes('Quality Gate'))

    expect(gateHeading).toBeDefined()
  })
})
