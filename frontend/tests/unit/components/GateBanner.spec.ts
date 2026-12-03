import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import GateBanner from '@/components/common/GateBanner.vue'
import type { QualityGateReport } from '@/types/api'

function gate(overrides: Partial<QualityGateReport> = {}): QualityGateReport {
  return {
    status: 'PASS',
    blocking_severities: ['HIGH', 'CRITICAL'],
    blocking_rule_ids: [],
    fail_on_inconclusive: false,
    reason: 'No blocking result.',
    ...overrides,
  }
}

describe('GateBanner', () => {
  it('makes a passing gate explicit', () => {
    const wrapper = mount(GateBanner, { props: { gate: gate() } })

    expect(wrapper.text()).toContain('Quality Gate : PASS')
    expect(wrapper.text()).toContain('Aucune règle bloquante en échec.')
    expect(wrapper.attributes('data-gate-status')).toBe('PASS')
  })

  it('lists blocking rules for a failing gate', () => {
    const wrapper = mount(GateBanner, {
      props: {
        gate: gate({
          status: 'FAIL',
          blocking_rule_ids: ['SEC-001', 'DB-001'],
          reason: 'Blocking violations were found.',
        }),
      },
    })

    expect(wrapper.text()).toContain('Quality Gate : FAIL')
    expect(wrapper.text()).toContain('Des règles bloquantes sont en échec.')
    expect(wrapper.text()).toContain('SEC-001, DB-001')
  })
})
