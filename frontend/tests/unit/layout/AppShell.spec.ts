import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'

import { routes } from '@/app/router/routes'
import AppShell from '@/components/layout/AppShell.vue'

import { jsonResponse } from '../../helpers/fetch'

function healthResponse(): Response {
  return jsonResponse({
    status: 'ok',
    application: 'architecture-guardian',
    version: '0.1.0',
    environment: 'test',
  })
}

async function mountShell() {
  const router = createRouter({ history: createMemoryHistory(), routes })
  await router.push('/')
  await router.isReady()

  const wrapper = mount(AppShell, {
    attachTo: document.body,
    global: { plugins: [router] },
    slots: { default: '<h1>Page de test</h1>' },
  })
  await flushPromises()
  return wrapper
}

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(healthResponse()))
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('AppShell', () => {
  it('provides a skip link and a focusable main landmark', async () => {
    const wrapper = await mountShell()

    expect(wrapper.get('a[href="#main-content"]').text()).toBe('Aller au contenu principal')
    expect(wrapper.get('main').attributes('id')).toBe('main-content')
    expect(wrapper.get('main').attributes('tabindex')).toBe('-1')
  })

  it('exposes the main navigation links', async () => {
    const wrapper = await mountShell()
    const labels = wrapper.findAll('nav a').map((link) => link.text())

    expect(labels).toContain('Tableau de bord')
    expect(labels).toContain('Architecture')
    expect(labels).toContain('Évaluation M3')
    expect(labels).toContain('Analyse M4')
  })

  it('shows the backend status from the health endpoint', async () => {
    const wrapper = await mountShell()

    expect(wrapper.text()).toContain('Backend en ligne')
    expect(wrapper.text()).toContain('v0.1.0')
  })

  it('toggles the mobile navigation and closes it with Escape', async () => {
    const wrapper = await mountShell()
    const toggle = wrapper.get('button[aria-controls="mobile-navigation"]')

    expect(toggle.attributes('aria-expanded')).toBe('false')
    expect(wrapper.get('#mobile-navigation').isVisible()).toBe(false)

    await toggle.trigger('click')

    expect(toggle.attributes('aria-expanded')).toBe('true')
    expect(wrapper.get('#mobile-navigation').isVisible()).toBe(true)

    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }))
    await wrapper.vm.$nextTick()

    expect(toggle.attributes('aria-expanded')).toBe('false')
    expect(wrapper.get('#mobile-navigation').isVisible()).toBe(false)
  })
})
