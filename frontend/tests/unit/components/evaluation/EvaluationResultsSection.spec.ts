import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import EvaluationResultsSection from '@/components/evaluation/EvaluationResultsSection.vue'

import { makeEvaluation, makeReport } from '../../../fixtures/reports'
import { createTestRouter } from '../../../helpers/router'

const EVALUATION = makeEvaluation()
const ELEMENTS_BY_ID = new Map(
  makeReport('load').architecture.elements.map((element) => [element.id, element]),
)

async function mountSection(blockingRuleIds = EVALUATION.quality_gate.blocking_rule_ids) {
  const router = await createTestRouter()
  return mount(EvaluationResultsSection, {
    props: {
      results: EVALUATION.results,
      blockingRuleIds,
      elementsById: ELEMENTS_BY_ID,
    },
    global: { plugins: [router] },
  })
}

function resultCount(wrapper: Awaited<ReturnType<typeof mountSection>>): number {
  return wrapper.findAll('details').length
}

describe('EvaluationResultsSection', () => {
  it('renders all results and the filter options', async () => {
    const wrapper = await mountSection()

    expect(resultCount(wrapper)).toBe(7)
    expect(wrapper.text()).toContain('7 résultats affichés')
    expect(wrapper.text()).toContain("Le filtre par catégorie n'est pas disponible")

    const statusOptions = wrapper
      .findAll('select')[0]
      ?.findAll('option')
      .map((option) => option.text().trim())
    const severityOptions = wrapper
      .findAll('select')[1]
      ?.findAll('option')
      .map((option) => option.text().trim())

    expect(statusOptions).toContain('PASS (2)')
    expect(statusOptions).toContain('FAIL (2)')
    expect(statusOptions).toContain('ERROR (1)')
    expect(severityOptions).toContain('HIGH (3)')
    expect(severityOptions).toContain('MEDIUM (2)')
    expect(severityOptions).toContain('LOW (2)')
    expect(severityOptions?.some((option) => option.includes('CRITICAL'))).toBe(false)
    expect(wrapper.find('input[type="checkbox"]').exists()).toBe(true)
  })

  it('searches rule identifiers, names, descriptions and messages', async () => {
    const wrapper = await mountSection()

    await wrapper.get('input[type="search"]').setValue('authentification')

    expect(resultCount(wrapper)).toBe(1)
    expect(wrapper.text()).toContain('1 résultat affiché')
    expect(wrapper.text()).toContain('SEC-001')
    expect(wrapper.text()).not.toContain('DB-001')
  })

  it('filters by status', async () => {
    const wrapper = await mountSection()

    await wrapper.findAll('select')[0]?.setValue('FAIL')

    expect(resultCount(wrapper)).toBe(2)
    expect(wrapper.text()).toContain('SEC-001')
    expect(wrapper.text()).toContain('ARCH-001')
    expect(wrapper.text()).not.toContain('DB-001')
  })

  it('filters by severity and combines filters', async () => {
    const wrapper = await mountSection()

    await wrapper.findAll('select')[1]?.setValue('HIGH')
    expect(resultCount(wrapper)).toBe(3)

    await wrapper.findAll('select')[0]?.setValue('FAIL')
    expect(resultCount(wrapper)).toBe(1)
    expect(wrapper.text()).toContain('SEC-001')
    expect(wrapper.text()).toContain('1 résultat affiché')
  })

  it('filters the explicit blocking results', async () => {
    const wrapper = await mountSection()

    await wrapper.get('input[type="checkbox"]').setValue(true)

    expect(resultCount(wrapper)).toBe(2)
    expect(wrapper.text()).toContain('SEC-001')
    expect(wrapper.text()).toContain('ARCH-002')
  })

  it('resets filters and restores every result', async () => {
    const wrapper = await mountSection()

    await wrapper.get('input[type="search"]').setValue('authentification')
    await wrapper.findAll('select')[0]?.setValue('FAIL')
    await wrapper.findAll('select')[1]?.setValue('HIGH')
    await wrapper.get('input[type="checkbox"]').setValue(true)
    const resetButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('Réinitialiser les filtres'))
    await resetButton?.trigger('click')

    expect(resultCount(wrapper)).toBe(7)
    expect((wrapper.get('input[type="search"]').element as HTMLInputElement).value).toBe('')
    expect((wrapper.findAll('select')[0]?.element as HTMLSelectElement).value).toBe('ALL')
    expect((wrapper.findAll('select')[1]?.element as HTMLSelectElement).value).toBe('ALL')
    expect((wrapper.get('input[type="checkbox"]').element as HTMLInputElement).checked).toBe(false)
  })

  it('shows an explicit empty result state', async () => {
    const wrapper = await mountSection()

    await wrapper.get('input[type="search"]').setValue('aucun-resultat')

    expect(resultCount(wrapper)).toBe(0)
    expect(wrapper.text()).toContain('0 résultat affiché')
    expect(wrapper.text()).toContain('Aucun résultat ne correspond aux filtres.')
  })

  it('hides the blocking filter when the gate has no blocking rule', async () => {
    const wrapper = await mountSection([])

    expect(wrapper.find('input[type="checkbox"]').exists()).toBe(false)
  })
})
