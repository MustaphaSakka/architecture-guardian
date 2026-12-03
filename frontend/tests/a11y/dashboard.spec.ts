import { flushPromises, mount } from '@vue/test-utils'
import axe from 'axe-core'
import { createPinia, setActivePinia } from 'pinia'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { useSessionStore } from '@/stores/session'
import DashboardView from '@/views/DashboardView.vue'

import { makeAnalysisReport, makeEvaluationReport, makeReport } from '../fixtures/reports'
import { jsonResponse } from '../helpers/fetch'
import { createTestRouter } from '../helpers/router'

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

describe('Dashboard accessibility', () => {
  it('has no automatically detectable WCAG A/AA violation', async () => {
    const store = useSessionStore()
    store.setArchitecture('workspace.dsl', makeReport('load'))
    store.setEvaluation(makeEvaluationReport())
    store.setAnalysis(makeAnalysisReport())

    const router = await createTestRouter()
    const wrapper = mount(DashboardView, {
      attachTo: document.body,
      global: { plugins: [router] },
    })
    await flushPromises()

    const results = await axe.run(wrapper.element, {
      runOnly: { type: 'tag', values: ['wcag2a', 'wcag2aa'] },
      // jsdom has no layout engine, so color contrast must be checked manually.
      rules: { 'color-contrast': { enabled: false } },
    })

    expect(results.violations).toEqual([])
    wrapper.unmount()
  })
})
