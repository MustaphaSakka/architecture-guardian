import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import StatusBadge from '@/components/common/StatusBadge.vue'

describe('StatusBadge', () => {
  it('renders the status and a readable label', () => {
    const wrapper = mount(StatusBadge, { props: { status: 'PASS' } })

    expect(wrapper.text()).toContain('PASS')
    expect(wrapper.text()).toContain('Conforme')
    expect(wrapper.attributes('data-status')).toBe('PASS')
  })

  it('renders an honest fallback for an unknown status', () => {
    const wrapper = mount(StatusBadge, { props: { status: 'UNKNOWN' } })

    expect(wrapper.text()).toContain('Statut inconnu')
    expect(wrapper.attributes('data-status')).toBe('UNKNOWN')
  })
})
