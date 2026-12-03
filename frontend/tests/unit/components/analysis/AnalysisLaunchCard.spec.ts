import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import AnalysisLaunchCard from '@/components/analysis/AnalysisLaunchCard.vue'

function mountCard(
  overrides: Partial<{
    loading: boolean
    problem: { title: string; detail: string; code: string | null } | null
  }> = {},
) {
  return mount(AnalysisLaunchCard, {
    props: {
      workspaceName: 'Gestion des Interventions',
      workspacePath: 'workspace.dsl',
      loading: false,
      problem: null,
      ...overrides,
    },
  })
}

describe('AnalysisLaunchCard', () => {
  it('shows the workspace and both explicit AI modes', () => {
    const wrapper = mountCard()

    expect(wrapper.text()).toContain('Gestion des Interventions')
    expect(wrapper.text()).toContain('workspace.dsl')
    expect(wrapper.text()).toContain('M3 puis M4')
    expect(wrapper.text()).toContain('contrôlée côté backend')
    expect(wrapper.text()).toContain("Lancer l'analyse IA")
    expect(wrapper.text()).toContain('Lancer sans IA')
    expect(wrapper.text()).toContain("Aucune analyse n'est lancée automatiquement")
  })

  it('emits the selected AI mode', async () => {
    const wrapper = mountCard()
    const buttons = wrapper.findAll('button')

    await buttons[0]?.trigger('click')
    await buttons[1]?.trigger('click')

    expect(wrapper.emitted('analyze')).toEqual([[true], [false]])
  })

  it('disables both actions and announces loading', () => {
    const wrapper = mountCard({ loading: true })

    expect(wrapper.get('button').attributes('disabled')).toBeDefined()
    expect(wrapper.text()).toContain('Analyse en cours…')
    expect(wrapper.get('[role="status"]').text()).toContain('Analyse M4 en cours')
  })

  it('shows a technical error without hiding M3', () => {
    const wrapper = mountCard({
      problem: {
        title: 'Catalogue de règles invalide',
        detail: 'Le catalogue YAML de règles est invalide.',
        code: 'RULE_CATALOG_INVALID',
      },
    })

    expect(wrapper.get('[role="alert"]').text()).toContain('Catalogue de règles invalide')
    expect(wrapper.get('[role="alert"]').text()).toContain('RULE_CATALOG_INVALID')
  })
})
