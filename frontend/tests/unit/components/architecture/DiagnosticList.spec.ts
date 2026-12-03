import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import DiagnosticList from '@/components/architecture/DiagnosticList.vue'
import type { DiagnosticReport } from '@/types/api'

const DIAGNOSTICS: DiagnosticReport[] = [
  {
    code: 'MISSING_ARCHITECTURE_ID',
    severity: 'INFO',
    message: 'Information de mapping.',
    path: 'model',
  },
  {
    code: 'MISSING_DESCRIPTION',
    severity: 'WARNING',
    message: 'Description manquante.',
    path: 'model.elements[0]',
  },
  {
    code: 'UNSUPPORTED_FIELD',
    severity: 'ERROR',
    message: 'Champ non mappé.',
    path: 'model.elements[1]',
  },
]

describe('DiagnosticList', () => {
  it('renders a readable severity label for each diagnostic', () => {
    const wrapper = mount(DiagnosticList, { props: { diagnostics: DIAGNOSTICS } })

    expect(wrapper.text()).toContain('Information')
    expect(wrapper.text()).toContain('Avertissement')
    expect(wrapper.text()).toContain('Erreur')
    expect(wrapper.findAll('[data-severity]')).toHaveLength(3)
  })

  it('renders an explicit empty state', () => {
    const wrapper = mount(DiagnosticList, { props: { diagnostics: [] } })

    expect(wrapper.text()).toContain('Aucun diagnostic de mapping.')
  })
})
