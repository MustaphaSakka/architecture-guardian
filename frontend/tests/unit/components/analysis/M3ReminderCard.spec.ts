import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import M3ReminderCard from '@/components/analysis/M3ReminderCard.vue'

import { makeEvaluation, makeGate } from '../../../fixtures/reports'
import { createTestRouter } from '../../../helpers/router'

describe('M3ReminderCard', () => {
  it('keeps the M3 gate and global status visible', async () => {
    const router = await createTestRouter()
    const wrapper = mount(M3ReminderCard, {
      props: { evaluation: makeEvaluation() },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain('Rappel M3')
    expect(wrapper.text()).toContain('Quality Gate')
    expect(wrapper.text()).toContain('FAIL — Non conforme')
    expect(wrapper.text()).toContain("L'analyse M4 ne modifie jamais ce résultat déterministe.")
    expect(wrapper.get('a').attributes('href')).toBe('/evaluation')
  })

  it('can show a passing gate with a failing global status', async () => {
    const router = await createTestRouter()
    const wrapper = mount(M3ReminderCard, {
      props: {
        evaluation: makeEvaluation({
          global_status: 'FAIL',
          quality_gate: makeGate({ status: 'PASS', blocking_rule_ids: [] }),
        }),
      },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain('PASS — Conforme')
    expect(wrapper.text()).toContain('FAIL — Non conforme')
  })

  it('explains that no prior M3 is required', async () => {
    const router = await createTestRouter()
    const wrapper = mount(M3ReminderCard, {
      props: { evaluation: null },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain("Aucune évaluation M3 n'est encore disponible")
    expect(wrapper.text()).toContain('M3 puis M4 dans le même appel')
  })
})
