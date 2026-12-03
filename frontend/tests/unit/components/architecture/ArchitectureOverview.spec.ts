import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ArchitectureOverview from '@/components/architecture/ArchitectureOverview.vue'
import type { DiagnosticReport } from '@/types/api'

import { makeReport } from '../../../fixtures/reports'

const DIAGNOSTICS: DiagnosticReport[] = [
  {
    code: 'MISSING_DESCRIPTION',
    severity: 'WARNING',
    message: 'Un élément ne déclare pas de description.',
    path: 'model.elements[0]',
  },
]

describe('ArchitectureOverview', () => {
  it('shows the real load report values', () => {
    const report = makeReport('load')
    const wrapper = mount(ArchitectureOverview, {
      props: {
        architecture: report.architecture,
        structurizrVersion: report.structurizr_version,
        diagnostics: DIAGNOSTICS,
      },
    })

    const text = wrapper.text()

    expect(text).toContain('Gestion des Interventions')
    expect(text).toContain('Architecture de référence neutre')
    expect(text).toContain('workspace.dsl')
    expect(text).toContain('2026.09.19')
    expect(text).toContain('Personnes')
    expect(text).toContain('Systèmes logiciels')
    expect(text).toContain('Container View: Système de gestion des interventions')
    expect(text).toContain('Avertissement')
    expect(text).toContain('Un élément ne déclare pas de description.')
    expect(text).toContain('pas la liste détaillée des éléments ni des relations')
  })

  it('shows explicit empty states for counts, views and diagnostics', () => {
    const report = makeReport('load')
    const architecture = {
      ...report.architecture,
      elements_by_type: {},
      views: [],
    }

    const wrapper = mount(ArchitectureOverview, {
      props: {
        architecture,
        structurizrVersion: report.structurizr_version,
        diagnostics: [],
      },
    })

    expect(wrapper.text()).toContain('Aucun élément déclaré.')
    expect(wrapper.text()).toContain('Aucune vue C4 déclarée.')
    expect(wrapper.text()).toContain('Aucun diagnostic de mapping.')
  })
})
