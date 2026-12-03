import { describe, expect, it } from 'vitest'

import {
  analysisExportModeLabel,
  computeReportCompleteness,
  reportSourceLabel,
} from '@/features/reporting/presentation'

import { makeAnalysis, makeEvaluation, makeSkippedAnalysis } from '../../fixtures/reports'

describe('reporting presentation', () => {
  it('derives the report completeness without inventing data', () => {
    expect(computeReportCompleteness(false, null, null)).toBeNull()
    expect(computeReportCompleteness(true, null, null)).toBe('architecture-only')
    expect(computeReportCompleteness(true, makeEvaluation(), null)).toBe('m3-only')
    expect(computeReportCompleteness(true, makeEvaluation(), makeSkippedAnalysis())).toBe(
      'partial-m4',
    )
    expect(computeReportCompleteness(true, makeEvaluation(), makeAnalysis())).toBe('complete')
  })

  it('labels report sources and AI modes', () => {
    expect(reportSourceLabel('load')).toBe('Rapport de chargement')
    expect(reportSourceLabel('evaluate')).toBe('Rapport M3')
    expect(reportSourceLabel('analyze')).toBe('Rapport M3 + M4')
    expect(analysisExportModeLabel(true, true)).toContain('avec IA')
    expect(analysisExportModeLabel(false, true)).toContain('sans IA')
    expect(analysisExportModeLabel(null, false)).toContain("n'est pas connu")
  })
})
