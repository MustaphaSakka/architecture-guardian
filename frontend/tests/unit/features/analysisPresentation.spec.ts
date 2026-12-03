import { describe, expect, it } from 'vitest'

import {
  analysisErrorAdvice,
  analysisSourceLabel,
  analysisStatusAnnouncement,
  assessmentLabel,
  confidencePercent,
  groundedLabel,
  riskSeverityRank,
  sortRisksBySeverity,
} from '@/features/analysis/presentation'

import { makeAnalysis } from '../../fixtures/reports'

describe('analysis presentation', () => {
  it('labels assessments and sources', () => {
    expect(assessmentLabel('CONCERNS')).toBe('Points de vigilance')
    expect(assessmentLabel(null)).toBe('Non disponible')
    expect(analysisSourceLabel('MODEL_OBSERVATION')).toBe('Constat du modèle')
    expect(analysisSourceLabel('M3_RULE_RESULT')).toBe('Résultat M3')
    expect(analysisSourceLabel('AI_INFERENCE')).toBe('Inférence IA')
  })

  it('explains AI_DISABLED differently for an explicit no-AI request', () => {
    expect(analysisErrorAdvice('AI_DISABLED', false)?.title).toBe('Analyse exécutée sans IA')
    expect(analysisErrorAdvice('AI_DISABLED', true)?.title).toBe('Analyse IA désactivée')
    expect(analysisErrorAdvice('AI_DISABLED', true)?.advice).toContain('désactivée côté backend')
    expect(analysisErrorAdvice('AI_PROVIDER_UNAVAILABLE', true)?.title).toBe(
      'Provider indisponible',
    )
    expect(analysisErrorAdvice(null, true)).toBeNull()
  })

  it('sorts risks by the backend severity without changing it', () => {
    const risks = sortRisksBySeverity(makeAnalysis().risks)

    expect(risks.map((risk) => risk.severity)).toEqual(['CRITICAL', 'HIGH', 'HIGH', 'MEDIUM'])
    expect(riskSeverityRank('CRITICAL')).toBeLessThan(riskSeverityRank('LOW'))
  })

  it('formats confidence, grounding and status announcements', () => {
    expect(confidencePercent(0.9)).toBe('90 %')
    expect(groundedLabel(true)).toBe('Groundé')
    expect(groundedLabel(false)).toBe('Non groundé')
    expect(analysisStatusAnnouncement('COMPLETED')).toBe('Analyse M4 terminée.')
    expect(analysisStatusAnnouncement('SKIPPED')).toBe('Analyse M4 ignorée.')
    expect(analysisStatusAnnouncement('FAILED')).toBe('Analyse M4 échouée.')
    expect(analysisStatusAnnouncement('REFUSED')).toBe('Analyse M4 refusée.')
    expect(analysisStatusAnnouncement(null)).toBe('')
  })
})
