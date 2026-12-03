import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import EvaluationLaunchCard from '@/components/evaluation/EvaluationLaunchCard.vue'

function mountCard(
  overrides: Partial<{
    loading: boolean
    problem: { title: string; detail: string; code: string | null } | null
  }> = {},
) {
  return mount(EvaluationLaunchCard, {
    props: {
      workspaceName: 'Gestion des Interventions',
      workspacePath: 'workspace.dsl',
      loading: false,
      problem: null,
      ...overrides,
    },
  })
}

describe('EvaluationLaunchCard', () => {
  it('shows the loaded workspace and an explicit action', () => {
    const wrapper = mountCard()

    expect(wrapper.text()).toContain('Gestion des Interventions')
    expect(wrapper.text()).toContain('workspace.dsl')
    expect(wrapper.text()).toContain('aucun appel IA')
    expect(wrapper.get('button').text()).toBe("Lancer l'évaluation M3")
  })

  it('emits an explicit evaluation request', async () => {
    const wrapper = mountCard()

    await wrapper.get('button').trigger('click')

    expect(wrapper.emitted('evaluate')).toHaveLength(1)
  })

  it('disables the action and announces loading', () => {
    const wrapper = mountCard({ loading: true })

    expect(wrapper.get('button').attributes('disabled')).toBeDefined()
    expect(wrapper.get('button').text()).toBe('Évaluation en cours…')
    expect(wrapper.get('[role="status"]').text()).toContain('Évaluation M3 en cours')
  })

  it('shows a comprehensible technical error', () => {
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
