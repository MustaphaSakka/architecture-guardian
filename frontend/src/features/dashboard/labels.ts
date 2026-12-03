import type { OverallAssessment } from '@/types/api'

const ASSESSMENT_LABELS: Record<OverallAssessment, string> = {
  SOUND: 'Sain',
  CONCERNS: 'Points de vigilance',
  SIGNIFICANT_RISKS: 'Risques significatifs',
  CRITICAL_RISKS: 'Risques critiques',
  INSUFFICIENT_EVIDENCE: 'Preuves insuffisantes',
}

/** Readable French label for the advisory M4 overall assessment. */
export function assessmentLabel(value: OverallAssessment | null): string {
  return value === null ? 'Non disponible' : ASSESSMENT_LABELS[value]
}
