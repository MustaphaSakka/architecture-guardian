import type {
  AnalysisErrorCode,
  AnalysisSource,
  AnalysisStatus,
  OverallAssessment,
  RiskReport,
  RiskSeverity,
} from '@/types/api'

const ASSESSMENT_LABELS: Record<OverallAssessment, string> = {
  SOUND: 'Sain',
  CONCERNS: 'Points de vigilance',
  SIGNIFICANT_RISKS: 'Risques significatifs',
  CRITICAL_RISKS: 'Risques critiques',
  INSUFFICIENT_EVIDENCE: 'Preuves insuffisantes',
}

export function assessmentLabel(value: OverallAssessment | null): string {
  return value === null ? 'Non disponible' : ASSESSMENT_LABELS[value]
}

const SOURCE_LABELS: Record<AnalysisSource, string> = {
  MODEL_OBSERVATION: 'Constat du modèle',
  M3_RULE_RESULT: 'Résultat M3',
  AI_INFERENCE: 'Inférence IA',
}

export function analysisSourceLabel(source: AnalysisSource): string {
  return SOURCE_LABELS[source] ?? source
}

const ERROR_TITLES: Record<AnalysisErrorCode, string> = {
  AI_DISABLED: 'Analyse IA désactivée',
  AI_NOT_CONFIGURED: 'Provider IA non configuré',
  AI_INSUFFICIENT_CONTEXT: 'Contexte insuffisant',
  AI_CONTEXT_TOO_LARGE: 'Contexte trop volumineux',
  AI_TIMEOUT: 'Délai dépassé',
  AI_AUTHENTICATION_FAILED: 'Authentification du provider échouée',
  AI_RATE_LIMITED: 'Limite du provider atteinte',
  AI_PROVIDER_UNAVAILABLE: 'Provider indisponible',
  AI_INVALID_RESPONSE: 'Réponse IA invalide',
  AI_REFUSED: 'Analyse refusée',
  AI_UNEXPECTED_ERROR: 'Erreur inattendue',
}

const ERROR_ADVICE: Record<AnalysisErrorCode, string> = {
  AI_DISABLED:
    "L'analyse IA est désactivée côté backend. L'évaluation M3 reste disponible et inchangée. Contactez l'administrateur de l'environnement pour activer cette fonctionnalité.",
  AI_NOT_CONFIGURED:
    "Le provider IA n'est pas configuré côté backend. L'évaluation M3 reste disponible.",
  AI_INSUFFICIENT_CONTEXT:
    "Le modèle ne fournit pas assez d'informations pour une analyse qualitative.",
  AI_CONTEXT_TOO_LARGE:
    'Le contexte dépasse la limite configurée. Réduisez le modèle ou contactez l’administrateur.',
  AI_TIMEOUT: "Le provider n'a pas répondu dans le délai imparti. Vous pouvez relancer l'analyse.",
  AI_AUTHENTICATION_FAILED:
    "La configuration d'authentification du provider est invalide. Contactez l'administrateur.",
  AI_RATE_LIMITED: 'La limite du provider est atteinte. Réessayez plus tard.',
  AI_PROVIDER_UNAVAILABLE: 'Le service IA est indisponible. Vous pouvez relancer l’analyse.',
  AI_INVALID_RESPONSE:
    'Le provider a renvoyé une réponse non conforme au format attendu. Vous pouvez relancer l’analyse.',
  AI_REFUSED: "Le provider a refusé la demande. Aucun résultat qualitatif n'est produit.",
  AI_UNEXPECTED_ERROR: "Une erreur inattendue est survenue. L'évaluation M3 reste disponible.",
}

export interface AnalysisErrorAdvice {
  title: string
  advice: string
}

/**
 * Explain a non-completed analysis without inventing a cause.
 *
 * ``requestedAi`` distinguishes an explicit no-AI request from an AI globally
 * disabled by the backend: both produce SKIPPED/AI_DISABLED.
 */
export function analysisErrorAdvice(
  code: AnalysisErrorCode | null,
  requestedAi: boolean | null,
): AnalysisErrorAdvice | null {
  if (code === null) {
    return null
  }

  if (code === 'AI_DISABLED' && requestedAi === false) {
    return {
      title: 'Analyse exécutée sans IA',
      advice: 'Vous avez demandé une analyse sans IA. Le résultat M3 reste disponible.',
    }
  }

  return { title: ERROR_TITLES[code], advice: ERROR_ADVICE[code] }
}

const RISK_SEVERITY_ORDER: RiskSeverity[] = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']

export function riskSeverityRank(severity: RiskSeverity): number {
  return RISK_SEVERITY_ORDER.indexOf(severity)
}

/** Sort by the backend severity, without recalculating it. */
export function sortRisksBySeverity(risks: RiskReport[]): RiskReport[] {
  return [...risks].sort((left, right) => {
    const difference = riskSeverityRank(left.severity) - riskSeverityRank(right.severity)
    return difference === 0 ? left.id.localeCompare(right.id) : difference
  })
}

export function confidencePercent(confidence: number): string {
  return `${Math.round(confidence * 100)} %`
}

export function groundedLabel(grounded: boolean): string {
  return grounded ? 'Groundé' : 'Non groundé'
}

const STATUS_ANNOUNCEMENTS: Record<AnalysisStatus, string> = {
  COMPLETED: 'Analyse M4 terminée.',
  SKIPPED: 'Analyse M4 ignorée.',
  FAILED: 'Analyse M4 échouée.',
  REFUSED: 'Analyse M4 refusée.',
}

export function analysisStatusAnnouncement(status: AnalysisStatus | null): string {
  return status === null ? '' : STATUS_ANNOUNCEMENTS[status]
}
