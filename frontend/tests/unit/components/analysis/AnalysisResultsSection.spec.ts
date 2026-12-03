import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import AnalysisResultsSection from '@/components/analysis/AnalysisResultsSection.vue'

import { makeAnalysis, makeReport } from '../../../fixtures/reports'
import { createTestRouter } from '../../../helpers/router'

const ANALYSIS = makeAnalysis()
const ELEMENTS_BY_ID = new Map(
  makeReport('load').architecture.elements.map((element) => [element.id, element]),
)

async function mountSection() {
  const router = await createTestRouter()
  return mount(AnalysisResultsSection, {
    props: { analysis: ANALYSIS, elementsById: ELEMENTS_BY_ID },
    global: { plugins: [router] },
  })
}

function articles(wrapper: Awaited<ReturnType<typeof mountSection>>): number {
  return wrapper.findAll('article').length
}

function resultCount(wrapper: Awaited<ReturnType<typeof mountSection>>): string {
  return wrapper.get('[role="status"]').text()
}

describe('AnalysisResultsSection', () => {
  it('renders all categories and sorts risks by severity', async () => {
    const wrapper = await mountSection()

    expect(articles(wrapper)).toBe(14)
    expect(resultCount(wrapper)).toContain('14 résultats affichés')
    expect(wrapper.findAll('article')[0]?.text()).toContain('RISK-004')
    expect(wrapper.text()).toContain('Risques architecturaux')
    expect(wrapper.text()).toContain('Recommandations')
    expect(wrapper.text()).toContain('Observations')
    expect(wrapper.text()).toContain('Hypothèses')
    expect(wrapper.text()).toContain('Informations manquantes')
  })

  it('filters by category', async () => {
    const wrapper = await mountSection()

    await wrapper.findAll('select')[0]?.setValue('risks')

    expect(articles(wrapper)).toBe(4)
    expect(resultCount(wrapper)).toContain('4 résultats affichés')
    expect(wrapper.findAll('h3').map((heading) => heading.text())).toEqual([
      'Risques architecturaux',
    ])
  })

  it('searches across categories without an API call', async () => {
    const wrapper = await mountSection()

    await wrapper.get('input[type="search"]').setValue('authentification')

    expect(articles(wrapper)).toBe(3)
    expect(resultCount(wrapper)).toContain('3 résultats affichés')
    expect(wrapper.text()).toContain('RISK-001')
    expect(wrapper.text()).toContain('REC-001')
    expect(wrapper.text()).toContain('MISS-002')
  })

  it('combines category and severity filters', async () => {
    const wrapper = await mountSection()

    await wrapper.findAll('select')[0]?.setValue('risks')
    await wrapper.findAll('select')[1]?.setValue('CRITICAL')

    expect(articles(wrapper)).toBe(1)
    expect(wrapper.text()).toContain('RISK-004')
    expect(resultCount(wrapper)).toContain('1 résultat affiché')
  })

  it('filters by a referenced C4 element', async () => {
    const wrapper = await mountSection()

    await wrapper.findAll('select')[2]?.setValue('3')

    expect(articles(wrapper)).toBe(6)
    expect(resultCount(wrapper)).toContain('6 résultats affichés')
  })

  it('only exposes referenced elements and present severities', async () => {
    const wrapper = await mountSection()
    const selects = wrapper.findAll('select')
    const severityOptions = selects[1]?.findAll('option').map((option) => option.text().trim())
    const elementOptions = selects[2]?.findAll('option').map((option) => option.text().trim())

    expect(severityOptions).toContain('CRITICAL (2)')
    expect(severityOptions).toContain('HIGH (3)')
    expect(severityOptions).toContain('MEDIUM (2)')
    expect(severityOptions?.some((option) => option.includes('LOW'))).toBe(false)
    expect(elementOptions?.some((option) => option.includes('API'))).toBe(true)
    expect(elementOptions?.some((option) => option.includes('Client'))).toBe(false)
  })

  it('resets filters and restores every result', async () => {
    const wrapper = await mountSection()

    await wrapper.get('input[type="search"]').setValue('authentification')
    await wrapper.findAll('select')[0]?.setValue('risks')
    await wrapper.findAll('select')[1]?.setValue('HIGH')
    await wrapper.findAll('select')[2]?.setValue('3')
    const resetButton = wrapper
      .findAll('button')
      .find((button) => button.text().includes('Réinitialiser les filtres'))
    await resetButton?.trigger('click')

    expect(articles(wrapper)).toBe(14)
    expect((wrapper.get('input[type="search"]').element as HTMLInputElement).value).toBe('')
    expect((wrapper.findAll('select')[0]?.element as HTMLSelectElement).value).toBe('ALL')
    expect((wrapper.findAll('select')[1]?.element as HTMLSelectElement).value).toBe('ALL')
    expect((wrapper.findAll('select')[2]?.element as HTMLSelectElement).value).toBe('ALL')
  })

  it('shows an explicit empty state for a filtered category', async () => {
    const wrapper = await mountSection()

    await wrapper.findAll('select')[0]?.setValue('observations')
    await wrapper.get('input[type="search"]').setValue('aucun-resultat')

    expect(articles(wrapper)).toBe(0)
    expect(resultCount(wrapper)).toContain('0 résultat affiché')
    expect(wrapper.text()).toContain('Aucune observation ne correspond aux filtres.')
  })
})
