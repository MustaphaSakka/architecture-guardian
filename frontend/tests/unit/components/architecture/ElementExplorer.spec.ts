import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ElementExplorer from '@/components/architecture/ElementExplorer.vue'
import type { ElementReport } from '@/types/api'

import { makeReport } from '../../../fixtures/reports'

const REPORT = makeReport('load')
const ELEMENTS = REPORT.architecture.elements
const RELATIONSHIPS = REPORT.architecture.relationships

function mountExplorer(selectedId: string | null = null) {
  return mount(ElementExplorer, {
    props: { elements: ELEMENTS, relationships: RELATIONSHIPS, selectedId },
  })
}

describe('ElementExplorer', () => {
  it('renders the C4 hierarchy', () => {
    const wrapper = mountExplorer()

    expect(wrapper.text()).toContain('Client')
    expect(wrapper.text()).toContain('Système de gestion des interventions')
    expect(wrapper.text()).toContain('API')
    expect(wrapper.text()).toContain('Base de données')
    expect(wrapper.text()).toContain('Planificateur')
    expect(wrapper.text()).toContain('5 éléments affichés')
  })

  it('searches by name and shows a result count', async () => {
    const wrapper = mountExplorer()

    await wrapper.get('input[type="search"]').setValue('planif')

    expect(wrapper.text()).toContain('Planificateur')
    expect(wrapper.text()).not.toContain('Client')
    expect(wrapper.text()).toContain('1 élément affiché')
  })

  it('filters by C4 type and only offers types present in the model', async () => {
    const wrapper = mountExplorer()
    const options = wrapper.findAll('select option').map((option) => option.text())

    expect(options).toContain('Personnes (1)')
    expect(options).toContain('Containers (2)')
    expect(options.some((option) => option.includes('Déploiement'))).toBe(false)

    await wrapper.get('select').setValue('COMPONENT')

    expect(wrapper.text()).toContain('Planificateur')
    expect(wrapper.text()).not.toContain('Client')
    expect(wrapper.text()).toContain('1 élément affiché')
  })

  it('resets the filters', async () => {
    const wrapper = mountExplorer()

    await wrapper.get('input[type="search"]').setValue('planif')
    const resetButton = wrapper
      .findAll('button')
      .find((candidate) => candidate.text().includes('Réinitialiser les filtres'))
    await resetButton?.trigger('click')

    const search = wrapper.get('input[type="search"]').element as HTMLInputElement
    expect(search.value).toBe('')
    expect(wrapper.text()).toContain('5 éléments affichés')
  })

  it('shows an explicit empty result state', async () => {
    const wrapper = mountExplorer()

    await wrapper.get('input[type="search"]').setValue('aucun-resultat')

    expect(wrapper.text()).toContain('Aucun élément ne correspond à la recherche.')
    expect(wrapper.text()).toContain('0 élément affiché')
  })

  it('emits the selected element', async () => {
    const wrapper = mountExplorer()
    const button = wrapper
      .findAll('button')
      .find((candidate) => candidate.text().trim().startsWith('API'))

    await button?.trigger('click')

    expect(wrapper.emitted('select')).toEqual([['3']])
  })

  it('shows the detail panel with parent and outgoing relationships', () => {
    const wrapper = mountExplorer('3')

    expect(wrapper.text()).toContain("Détail de l'élément")
    expect(wrapper.text()).toContain('API REST')
    expect(wrapper.text()).toContain('Python')
    expect(wrapper.text()).toContain('Système de gestion des interventions')
    expect(wrapper.text()).toContain('Relations sortantes')
    expect(wrapper.text()).toContain('Base de données')
    expect(wrapper.text()).toContain('Lit et écrit')
    expect(wrapper.text()).toContain('Aucune relation entrante.')
  })

  it('does not invent a parent when the parent id is unknown', () => {
    const orphan: ElementReport = {
      ...ELEMENTS[2]!,
      parent_id: 'missing-parent',
    }
    const wrapper = mount(ElementExplorer, {
      props: {
        elements: [...ELEMENTS.filter((element) => element.id !== '3'), orphan],
        relationships: RELATIONSHIPS,
        selectedId: '3',
      },
    })

    expect(wrapper.text()).toContain('Parent inconnu (missing-parent)')
  })

  it('marks an unresolved relationship endpoint without hiding it', () => {
    const wrapper = mount(ElementExplorer, {
      props: {
        elements: ELEMENTS,
        relationships: [{ ...RELATIONSHIPS[1]!, destination_id: 'ghost' }],
        selectedId: '3',
      },
    })

    expect(wrapper.text()).toContain('ghost (élément non chargé)')
  })

  it('shows a neutral notice when the selected id is missing', () => {
    const wrapper = mountExplorer('ghost')

    expect(wrapper.text()).toContain(
      "L'élément référencé (ghost) est introuvable dans l'architecture chargée.",
    )
  })

  it('emits close from the detail panel', async () => {
    const wrapper = mountExplorer('3')
    const closeButton = wrapper
      .findAll('button')
      .find((candidate) => candidate.text().includes('Fermer le détail'))

    await closeButton?.trigger('click')

    expect(wrapper.emitted('close')).toHaveLength(1)
  })
})
