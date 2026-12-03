import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'

import ReportCompletenessBanner from '@/components/reporting/ReportCompletenessBanner.vue'

describe('ReportCompletenessBanner', () => {
  it('makes a complete report explicit', () => {
    const wrapper = mount(ReportCompletenessBanner, {
      props: { completeness: 'complete', analysisStatus: 'COMPLETED' },
    })

    expect(wrapper.text()).toContain('Rapport complet')
    expect(wrapper.text()).toContain('M3 et M4 sont disponibles.')
  })

  it('never presents a non-completed M4 as complete', () => {
    const wrapper = mount(ReportCompletenessBanner, {
      props: { completeness: 'partial-m4', analysisStatus: 'FAILED' },
    })

    expect(wrapper.text()).toContain('Rapport partiel')
    expect(wrapper.text()).toContain('Les résultats M3 sont complets')
    expect(wrapper.text()).toContain('FAILED — Échouée')
  })

  it('identifies a report without M4 or without M3', () => {
    const withoutM4 = mount(ReportCompletenessBanner, {
      props: { completeness: 'm3-only', analysisStatus: null },
    })
    const withoutM3 = mount(ReportCompletenessBanner, {
      props: { completeness: 'architecture-only', analysisStatus: null },
    })

    expect(withoutM4.text()).toContain('aucun rapport M4')
    expect(withoutM3.text()).toContain("aucun rapport M3 n'est disponible")
  })
})
