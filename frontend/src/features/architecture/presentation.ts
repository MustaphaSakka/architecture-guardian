import type { DiagnosticSeverity, ViewType } from '@/types/api'

const ELEMENT_TYPE_LABELS: Record<string, string> = {
  PERSON: 'Personnes',
  SOFTWARE_SYSTEM: 'Systèmes logiciels',
  CONTAINER: 'Containers',
  COMPONENT: 'Composants',
  DEPLOYMENT_NODE: 'Nœuds de déploiement',
  CONTAINER_INSTANCE: 'Instances de containers',
}

const ELEMENT_TYPE_ORDER = [
  'PERSON',
  'SOFTWARE_SYSTEM',
  'CONTAINER',
  'COMPONENT',
  'DEPLOYMENT_NODE',
  'CONTAINER_INSTANCE',
]

export interface ElementTypeCount {
  type: string
  label: string
  count: number
}

export function elementTypeLabel(type: string): string {
  return ELEMENT_TYPE_LABELS[type] ?? type
}

/** Order known C4 types first, then any unexpected type alphabetically. */
export function sortedElementTypeCounts(
  elementsByType: Record<string, number>,
): ElementTypeCount[] {
  const known = ELEMENT_TYPE_ORDER.filter((type) => type in elementsByType).map((type) => ({
    type,
    label: elementTypeLabel(type),
    count: elementsByType[type] ?? 0,
  }))

  const unknown = Object.keys(elementsByType)
    .filter((type) => !ELEMENT_TYPE_ORDER.includes(type))
    .sort()
    .map((type) => ({
      type,
      label: elementTypeLabel(type),
      count: elementsByType[type] ?? 0,
    }))

  return [...known, ...unknown]
}

const VIEW_TYPE_LABELS: Record<ViewType, string> = {
  SYSTEM_CONTEXT: 'Contexte système',
  CONTAINER: 'Containers',
  COMPONENT: 'Composants',
  DEPLOYMENT: 'Déploiement',
}

export function viewTypeLabel(type: ViewType): string {
  return VIEW_TYPE_LABELS[type] ?? type
}

const DIAGNOSTIC_SEVERITY_LABELS: Record<DiagnosticSeverity, string> = {
  INFO: 'Information',
  WARNING: 'Avertissement',
  ERROR: 'Erreur',
}

export function diagnosticSeverityLabel(severity: DiagnosticSeverity): string {
  return DIAGNOSTIC_SEVERITY_LABELS[severity] ?? severity
}
