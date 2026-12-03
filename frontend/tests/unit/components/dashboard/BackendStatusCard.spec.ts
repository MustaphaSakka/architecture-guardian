import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import BackendStatusCard from '@/components/dashboard/BackendStatusCard.vue'
import type { HealthResponse } from '@/types/api'

const HEALTH: HealthResponse = {
  status: 'ok',
  application: 'architecture-guardian',
  version: '0.1.0',
  environment: 'development',
}

describe('BackendStatusCard', () => {
  it('shows the application identity when the backend is online', () => {
    const wrapper = mount(BackendStatusCard, {
      props: { status: 'online', health: HEALTH, error: null },
    })

    expect(wrapper.text()).toContain('En ligne')
    expect(wrapper.text()).toContain('architecture-guardian')
    expect(wrapper.text()).toContain('0.1.0')
    expect(wrapper.text()).toContain('development')
  })

  it('shows a useful message when the backend is offline', () => {
    const wrapper = mount(BackendStatusCard, {
      props: {
        status: 'offline',
        health: null,
        error: 'Le backend est injoignable.',
      },
    })

    expect(wrapper.text()).toContain('Hors ligne')
    expect(wrapper.text()).toContain('Le backend est injoignable.')
    expect(wrapper.text()).toContain("Démarrez l'API M6")
  })

  it('emits a refresh action', async () => {
    const wrapper = mount(BackendStatusCard, {
      props: { status: 'online', health: HEALTH, error: null },
    })

    await wrapper.get('button').trigger('click')

    expect(wrapper.emitted('refresh')).toHaveLength(1)
  })

  it('disables refresh while a check is in progress', () => {
    const wrapper = mount(BackendStatusCard, {
      props: { status: 'checking', health: null, error: null },
    })

    expect(wrapper.get('button').attributes('disabled')).toBeDefined()
    expect(wrapper.text()).toContain('Vérification')
  })
})
