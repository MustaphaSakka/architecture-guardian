import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ArchitectureSummaryCard from '@/components/dashboard/ArchitectureSummaryCard.vue'

import { makeReport } from '../../../fixtures/reports'
import { createTestRouter } from '../../../helpers/router'

describe('ArchitectureSummaryCard', () => {
  it('offers a clear empty state', async () => {
    const router = await createTestRouter()
    const wrapper = mount(ArchitectureSummaryCard, {
      props: { architecture: null, structurizrVersion: null },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain('Aucune architecture chargée')
    expect(wrapper.get('a').attributes('href')).toBe('/architecture')
  })

  it('shows the real report values when an architecture is loaded', async () => {
    const router = await createTestRouter()
    const report = makeReport('load')
    const wrapper = mount(ArchitectureSummaryCard, {
      props: {
        architecture: report.architecture,
        structurizrVersion: report.structurizr_version,
      },
      global: { plugins: [router] },
    })

    expect(wrapper.text()).toContain('Gestion des Interventions')
    expect(wrapper.text()).toContain('Architecture de référence neutre')
    expect(wrapper.text()).toContain('workspace.dsl')
    expect(wrapper.text()).toContain('2026.09.19')
    expect(wrapper.text()).toContain('22')
    expect(wrapper.text()).toContain('20')
    expect(wrapper.text()).toContain('4')
  })
})
