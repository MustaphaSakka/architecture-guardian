import { describe, expect, it } from 'vitest'

import { buildJourney } from '@/features/dashboard/journey'

describe('buildJourney', () => {
  it('starts every step when no report exists', () => {
    const steps = buildJourney({
      hasArchitecture: false,
      hasEvaluation: false,
      analysisStatus: null,
    })

    expect(steps.map((step) => step.status)).toEqual([
      'not-started',
      'not-started',
      'not-started',
      'not-started',
    ])
    expect(steps[3]?.to).toBe('/architecture')
    expect(steps[3]?.actionLabel).toBe("Charger d'abord")
  })

  it('marks architecture and evaluation as completed', () => {
    const steps = buildJourney({
      hasArchitecture: true,
      hasEvaluation: true,
      analysisStatus: null,
    })

    expect(steps.map((step) => step.status)).toEqual([
      'completed',
      'completed',
      'not-started',
      'completed',
    ])
    expect(steps[3]?.to).toBe('/evaluation')
    expect(steps[3]?.actionLabel).toBe('Voir le rapport')
  })

  it('marks a completed analysis as completed', () => {
    const steps = buildJourney({
      hasArchitecture: true,
      hasEvaluation: true,
      analysisStatus: 'COMPLETED',
    })

    expect(steps[2]?.status).toBe('completed')
    expect(steps[2]?.actionLabel).toBe('Consulter')
  })

  it('marks a skipped or failed analysis as needing attention', () => {
    const skipped = buildJourney({
      hasArchitecture: true,
      hasEvaluation: true,
      analysisStatus: 'SKIPPED',
    })
    const failed = buildJourney({
      hasArchitecture: true,
      hasEvaluation: true,
      analysisStatus: 'FAILED',
    })

    expect(skipped[2]?.status).toBe('attention')
    expect(failed[2]?.status).toBe('attention')
  })
})
