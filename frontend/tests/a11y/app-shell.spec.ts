import { flushPromises, mount } from '@vue/test-utils'
import axe from 'axe-core'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { routes } from '@/app/router/routes'
import AppShell from '@/components/layout/AppShell.vue'

import { jsonResponse } from '../helpers/fetch'

beforeEach(() => {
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

describe('AppShell accessibility', () => {
  it('has no automatically detectable WCAG A/AA violation', async () => {
    const router = createRouter({ history: createMemoryHistory(), routes })
    await router.push('/')
    await router.isReady()

    const wrapper = mount(AppShell, {
      attachTo: document.body,
      global: { plugins: [router] },
      slots: { default: '<h1>Page de test</h1><p>Contenu de démonstration.</p>' },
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
