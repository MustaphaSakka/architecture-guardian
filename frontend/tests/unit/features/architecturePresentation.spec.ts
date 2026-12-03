import { describe, expect, it } from 'vitest'

import {
  diagnosticSeverityLabel,
  elementTypeLabel,
  sortedElementTypeCounts,
  viewTypeLabel,
} from '@/features/architecture/presentation'

describe('architecture presentation', () => {
  it('labels known C4 element types and keeps unknown types readable', () => {
    expect(elementTypeLabel('PERSON')).toBe('Personnes')
    expect(elementTypeLabel('CONTAINER')).toBe('Containers')
    expect(elementTypeLabel('CUSTOM_TYPE')).toBe('CUSTOM_TYPE')
  })

  it('orders known element types before unexpected ones', () => {
    const counts = sortedElementTypeCounts({
      COMPONENT: 3,
      PERSON: 3,
      CUSTOM: 1,
    })

    expect(counts.map((item) => item.type)).toEqual(['PERSON', 'COMPONENT', 'CUSTOM'])
    expect(counts[2]?.label).toBe('CUSTOM')
  })

  it('labels views and diagnostic severities', () => {
    expect(viewTypeLabel('SYSTEM_CONTEXT')).toBe('Contexte système')
    expect(viewTypeLabel('DEPLOYMENT')).toBe('Déploiement')
    expect(diagnosticSeverityLabel('WARNING')).toBe('Avertissement')
    expect(diagnosticSeverityLabel('ERROR')).toBe('Erreur')
  })
})
