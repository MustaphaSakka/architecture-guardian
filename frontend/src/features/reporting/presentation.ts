import type { ReportKind } from '@/services/reporting/reportExport'
import type { AiAnalysisReport, DeterministicValidationReport } from '@/types/api'

export type ReportCompleteness = 'complete' | 'partial-m4' | 'm3-only' | 'architecture-only'

export function computeReportCompleteness(
  hasArchitecture: boolean,
  evaluation: DeterministicValidationReport | null,
  analysis: AiAnalysisReport | null,
): ReportCompleteness | null {
  if (!hasArchitecture) {
    return null
  }
  if (evaluation === null) {
    return 'architecture-only'
  }
  if (analysis === null) {
    return 'm3-only'
  }
  if (analysis.status !== 'COMPLETED') {
    return 'partial-m4'
  }
  return 'complete'
}

export function reportSourceLabel(kind: ReportKind): string {
  if (kind === 'load') {
    return 'Rapport de chargement'
  }
  if (kind === 'evaluate') {
    return 'Rapport M3'
  }
  return 'Rapport M3 + M4'
}

export function analysisExportModeLabel(enableAi: boolean | null, modeKnown: boolean): string {
  if (!modeKnown) {
    return "Le mode IA du rapport courant n'est pas connu ; l'export sera généré sans IA."
  }
  return enableAi === true
    ? "L'export relance M3 puis M4 avec IA."
    : "L'export relance M3 puis M4 sans IA."
}
