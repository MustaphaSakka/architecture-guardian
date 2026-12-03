import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import RelationshipExplorer from '@/components/architecture/RelationshipExplorer.vue'

import { makeReport } from '../../../fixtures/reports'

const REPORT = makeReport('load')
const ELEMENTS = REPORT.architecture.elements
const RELATIONSHIPS = REPORT.architecture.relationships

function mountExplorer(relationships = RELATIONSHIPS) {
  return mount(RelationshipExplorer, {
    props: { elements: ELEMENTS, relationships },
  })
}

describe('RelationshipExplorer', () => {
  it('renders source, destination, description and technology', () => {
    const wrapper = mountExplorer()

    expect(wrapper.text()).toContain('Client')
    expect(wrapper.text()).toContain('Système de gestion des interventions')
    expect(wrapper.text()).toContain('API')
    expect(wrapper.text()).toContain('Base de données')
    expect(wrapper.text()).toContain('Lit et écrit')
    expect(wrapper.text()).toContain('JDBC')
    expect(wrapper.text()).toContain('2 relations affichées')
  })

  it('searches by source, destination and description', async () => {
    const wrapper = mountExplorer()
    const search = wrapper.get('input[type="search"]')

    await search.setValue('client')
    expect(wrapper.text()).toContain('1 relation affichée')
    expect(wrapper.text()).toContain('Client')

    await search.setValue('base')
    expect(wrapper.text()).toContain('Base de données')

    await search.setValue('lit')
    expect(wrapper.text()).toContain('Lit et écrit')

    await search.setValue('aucun-resultat')
    expect(wrapper.text()).toContain('0 relation affichée')
    expect(wrapper.text()).toContain('Aucune relation ne correspond à la recherche.')
  })

  it('emits the selected endpoint', async () => {
    const wrapper = mountExplorer()
    const destinationButton = wrapper
      .findAll('button')
      .find((candidate) => candidate.text().trim() === 'Base de données')

    await destinationButton?.trigger('click')

    expect(wrapper.emitted('select-element')).toEqual([['4']])
  })

  it('marks an unresolved endpoint without hiding it', () => {
    const wrapper = mountExplorer([{ ...RELATIONSHIPS[1]!, destination_id: 'ghost' }])

    expect(wrapper.text()).toContain('ghost (élément non chargé)')
    expect(wrapper.findAll('button').some((button) => button.text().includes('ghost'))).toBe(false)
  })
})
