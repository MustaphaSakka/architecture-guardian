import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import EvaluationSummary from '@/components/evaluation/EvaluationSummary.vue'

import { makeEvaluation, makeGate } from '../../../fixtures/reports'

describe('EvaluationSummary', () => {
  it('makes the gate and the global status distinct', () => {
    const wrapper = mount(EvaluationSummary, {
      props: { evaluation: makeEvaluation(), blockingViolationCount: 2 },
    })

    expect(wrapper.text()).toContain('Quality Gate : FAIL')
    expect(wrapper.text()).toContain('SEC-001')
    expect(wrapper.text()).toContain('ARCH-002')
    expect(wrapper.text()).toContain('Statut global')
    expect(wrapper.text()).toContain('FAIL — Non conforme')
    expect(wrapper.text()).toContain(
      'Le statut global et la Quality Gate sont deux indicateurs distincts.',
    )
    expect(wrapper.text()).toContain('2 règles bloquantes')
    expect(wrapper.text()).toContain('2 résultats bloquants')
  })

  it('can show a passing gate with a failing global status', () => {
    const wrapper = mount(EvaluationSummary, {
      props: {
        evaluation: makeEvaluation({
          global_status: 'FAIL',
          quality_gate: makeGate({ status: 'PASS', blocking_rule_ids: [] }),
        }),
        blockingViolationCount: 0,
      },
    })

    expect(wrapper.text()).toContain('Quality Gate : PASS')
    expect(wrapper.text()).toContain('FAIL — Non conforme')
    expect(wrapper.text()).toContain('0 règle bloquante')
    expect(wrapper.text()).toContain('0 résultat bloquant')
  })

  it('shows the summary counters and severity violations', () => {
    const wrapper = mount(EvaluationSummary, {
      props: { evaluation: makeEvaluation(), blockingViolationCount: 2 },
    })

    expect(wrapper.text()).toContain('Règles évaluées')
    expect(wrapper.text()).toContain('PASS')
    expect(wrapper.text()).toContain('FAIL')
    expect(wrapper.text()).toContain('INCONCLUSIVE')
    expect(wrapper.text()).toContain('NOT_APPLICABLE')
    expect(wrapper.text()).toContain('ERROR')
    expect(wrapper.text()).toContain('HIGH — Élevée')
    expect(wrapper.text()).toContain('MEDIUM — Moyenne')
    expect(wrapper.text()).not.toContain('CRITICAL — Critique')
  })

  it('shows an explicit empty severity summary', () => {
    const evaluation = makeEvaluation()
    const wrapper = mount(EvaluationSummary, {
      props: {
        evaluation: {
          ...evaluation,
          summary: { ...evaluation.summary, violations_by_severity: {} },
        },
        blockingViolationCount: 0,
      },
    })

    expect(wrapper.text()).toContain('Aucune violation par sévérité.')
  })
})
