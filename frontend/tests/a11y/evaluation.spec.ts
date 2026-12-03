import { mount } from '@vue/test-utils'
import axe from 'axe-core'
import { createPinia, setActivePinia } from 'pinia'
import { describe, expect, it } from 'vitest'

import { useSessionStore } from '@/stores/session'
import EvaluationView from '@/views/EvaluationView.vue'

import { makeEvaluationReport, makeReport } from '../fixtures/reports'
import { createTestRouter } from '../helpers/router'

describe('Evaluation accessibility', () => {
  it('has no automatically detectable WCAG A/AA violation', async () => {
    const pinia = createPinia()
    setActivePinia(pinia)
    const session = useSessionStore()
    session.setArchitecture('workspace.dsl', makeReport('load'))
    session.setEvaluation(makeEvaluationReport())

    const router = await createTestRouter('/evaluation')
    const wrapper = mount(EvaluationView, {
      attachTo: document.body,
      global: { plugins: [pinia, router] },
    })

    const results = await axe.run(wrapper.element, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa'] },
      // jsdom has no layout engine, so color contrast must be checked manually.
      rules: { 'color-contrast': { enabled: false } },
    })

    expect(results.violations).toEqual([])
    wrapper.unmount()
  })
})
