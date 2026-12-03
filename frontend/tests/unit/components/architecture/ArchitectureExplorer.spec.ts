import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ArchitectureExplorer from '@/components/architecture/ArchitectureExplorer.vue'

import { makeReport } from '../../../fixtures/reports'

const REPORT = makeReport('load')
const ELEMENTS = REPORT.architecture.elements
const RELATIONSHIPS = REPORT.architecture.relationships

describe('ArchitectureExplorer', () => {
  it('opens the element detail from a relationship endpoint', async () => {
    const wrapper = mount(ArchitectureExplorer, {
      props: { elements: ELEMENTS, relationships: RELATIONSHIPS },
    })
    const relationshipsSection = wrapper
      .findAll('section')
      .find((section) => section.text().includes('Relations C4'))
    const destinationButton = relationshipsSection
      ?.findAll('button')
      .find((button) => button.text().trim() === 'Base de données')

    await destinationButton?.trigger('click')

    expect(wrapper.text()).toContain("Détail de l'élément")
    expect(wrapper.text()).toContain('Stockage des interventions')
    expect(wrapper.text()).toContain('PostgreSQL')
  })
})
