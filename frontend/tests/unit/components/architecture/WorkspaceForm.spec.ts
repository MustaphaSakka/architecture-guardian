import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import WorkspaceForm from '@/components/architecture/WorkspaceForm.vue'
import type { LoadProblem } from '@/features/architecture/errors'

function mountForm(
  overrides: Partial<{ initialPath: string; loading: boolean; problem: LoadProblem | null }> = {},
) {
  return mount(WorkspaceForm, {
    props: {
      initialPath: '',
      loading: false,
      problem: null,
      errorId: 'workspace-error',
      ...overrides,
    },
  })
}

describe('WorkspaceForm', () => {
  it('prefills the field from the URL-provided path', () => {
    const wrapper = mountForm({
      initialPath: 'examples/interventions-non-compliant.dsl',
    })

    expect(wrapper.get('input').element.value).toBe('examples/interventions-non-compliant.dsl')
  })

  it('updates the field when the initial path changes', async () => {
    const wrapper = mountForm({ initialPath: 'workspace.dsl' })

    await wrapper.setProps({ initialPath: 'examples/interventions-minimal.dsl' })

    expect(wrapper.get('input').element.value).toBe('examples/interventions-minimal.dsl')
  })

  it('fills the field from an example without triggering a load', async () => {
    const wrapper = mountForm()
    const button = wrapper
      .findAll('fieldset button')
      .find((candidate) => candidate.text().includes('Non conforme'))

    await button?.trigger('click')

    expect(wrapper.get('input').element.value).toBe('examples/interventions-non-compliant.dsl')
    expect(wrapper.emitted('load')).toBeUndefined()
  })

  it('keeps the invalid DSL example separate and does not load it', async () => {
    const wrapper = mountForm()
    const button = wrapper
      .findAll('button')
      .find((candidate) => candidate.text().includes('DSL invalide'))

    await button?.trigger('click')

    expect(wrapper.get('input').element.value).toBe('examples/invalid.dsl')
    expect(wrapper.emitted('load')).toBeUndefined()
  })

  it('emits the trimmed path on explicit submission', async () => {
    const wrapper = mountForm()

    await wrapper.get('input').setValue('  workspace.dsl  ')
    await wrapper.get('form').trigger('submit')

    expect(wrapper.emitted('load')).toEqual([['workspace.dsl']])
  })

  it('does not submit an empty path', async () => {
    const wrapper = mountForm()

    await wrapper.get('input').setValue('   ')
    await wrapper.get('form').trigger('submit')

    expect(wrapper.get('button[type="submit"]').attributes('disabled')).toBeDefined()
    expect(wrapper.emitted('load')).toBeUndefined()
  })

  it('disables the form and announces loading', () => {
    const wrapper = mountForm({ loading: true })

    expect(wrapper.get('input').attributes('disabled')).toBeDefined()
    expect(wrapper.get('button[type="submit"]').attributes('disabled')).toBeDefined()
    expect(wrapper.get('[role="status"]').text()).toContain("Chargement de l'architecture en cours")
  })

  it('associates the problem message with the field', () => {
    const wrapper = mountForm({
      problem: {
        title: 'DSL invalide',
        detail: "Le fichier Structurizr DSL n'a pas pu être validé.",
        code: 'DSL_VALIDATION_FAILED',
      },
    })

    const input = wrapper.get('input')
    const describedBy = input.attributes('aria-describedby') ?? ''

    expect(wrapper.get('[role="alert"]').text()).toContain('DSL invalide')
    expect(wrapper.get('[role="alert"]').text()).toContain('DSL_VALIDATION_FAILED')
    expect(input.attributes('aria-invalid')).toBe('true')
    expect(describedBy).toContain('workspace-error')
  })
})
