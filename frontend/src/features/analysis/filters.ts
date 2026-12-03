import type {
  AiAnalysisReport,
  ElementReport,
  HypothesisReport,
  MissingInformationReport,
  ObservationReport,
  RecommendationReport,
  RiskReport,
  RiskSeverity,
} from '@/types/api'
import { normalizeForSearch } from '@/utils/text'

export const ALL_CATEGORIES = 'ALL'
export const ALL_SEVERITIES = 'ALL'
export const ALL_ELEMENTS = 'ALL'

export type AnalysisCategory =
  'risks' | 'recommendations' | 'observations' | 'hypotheses' | 'missing_information'

export const CATEGORY_OPTIONS: {
  value: AnalysisCategory | typeof ALL_CATEGORIES
  label: string
}[] = [
  { value: ALL_CATEGORIES, label: 'Toutes les catégories' },
  { value: 'risks', label: 'Risques' },
  { value: 'recommendations', label: 'Recommandations' },
  { value: 'observations', label: 'Observations' },
  { value: 'hypotheses', label: 'Hypothèses' },
  { value: 'missing_information', label: 'Informations manquantes' },
]

export interface AnalysisFilters {
  query: string
  category: AnalysisCategory | typeof ALL_CATEGORIES
  severity: RiskSeverity | typeof ALL_SEVERITIES
  elementId: string | typeof ALL_ELEMENTS
}

export function defaultAnalysisFilters(): AnalysisFilters {
  return {
    query: '',
    category: ALL_CATEGORIES,
    severity: ALL_SEVERITIES,
    elementId: ALL_ELEMENTS,
  }
}

export function hasActiveAnalysisFilters(filters: AnalysisFilters): boolean {
  return (
    filters.query.trim() !== '' ||
    filters.category !== ALL_CATEGORIES ||
    filters.severity !== ALL_SEVERITIES ||
    filters.elementId !== ALL_ELEMENTS
  )
}

export function isCategoryVisible(filters: AnalysisFilters, category: AnalysisCategory): boolean {
  return filters.category === ALL_CATEGORIES || filters.category === category
}

function matchesQuery(values: string[], term: string): boolean {
  if (term === '') {
    return true
  }
  return values.some((value) => normalizeForSearch(value).includes(term))
}

function matchesElement(
  elementIds: string[],
  evidenceElementIds: (string | null)[],
  selectedId: string,
): boolean {
  if (selectedId === ALL_ELEMENTS) {
    return true
  }
  return (
    elementIds.includes(selectedId) ||
    evidenceElementIds.some((elementId) => elementId === selectedId)
  )
}

export function filterRisks(risks: RiskReport[], filters: AnalysisFilters): RiskReport[] {
  const term = normalizeForSearch(filters.query)

  return risks.filter((risk) => {
    if (filters.severity !== ALL_SEVERITIES && risk.severity !== filters.severity) {
      return false
    }
    const evidenceElementIds = risk.evidence.map((evidence) => evidence.element_id)
    if (!matchesElement(risk.affected_element_ids, evidenceElementIds, filters.elementId)) {
      return false
    }
    return matchesQuery(
      [
        risk.id,
        risk.title,
        risk.description,
        risk.recommendation,
        ...risk.related_rule_ids,
        ...risk.evidence.map((evidence) => evidence.description),
      ],
      term,
    )
  })
}

export function filterRecommendations(
  recommendations: RecommendationReport[],
  filters: AnalysisFilters,
): RecommendationReport[] {
  const term = normalizeForSearch(filters.query)

  return recommendations.filter((recommendation) => {
    if (filters.severity !== ALL_SEVERITIES && recommendation.priority !== filters.severity) {
      return false
    }
    const evidenceElementIds = recommendation.evidence.map((evidence) => evidence.element_id)
    if (
      !matchesElement(recommendation.affected_element_ids, evidenceElementIds, filters.elementId)
    ) {
      return false
    }
    return matchesQuery(
      [
        recommendation.id,
        recommendation.title,
        recommendation.description,
        ...recommendation.related_rule_ids,
        ...recommendation.evidence.map((evidence) => evidence.description),
      ],
      term,
    )
  })
}

export function filterObservations(
  observations: ObservationReport[],
  filters: AnalysisFilters,
): ObservationReport[] {
  const term = normalizeForSearch(filters.query)

  return observations.filter(
    (observation) =>
      matchesElement(observation.element_ids, [], filters.elementId) &&
      matchesQuery([observation.id, observation.text, ...observation.rule_ids], term),
  )
}

export function filterHypotheses(
  hypotheses: HypothesisReport[],
  filters: AnalysisFilters,
): HypothesisReport[] {
  const term = normalizeForSearch(filters.query)

  return hypotheses.filter(
    (hypothesis) =>
      matchesElement(hypothesis.element_ids, [], filters.elementId) &&
      matchesQuery(
        [hypothesis.id, hypothesis.text, hypothesis.rationale, ...hypothesis.rule_ids],
        term,
      ),
  )
}

export function filterMissingInformation(
  items: MissingInformationReport[],
  filters: AnalysisFilters,
): MissingInformationReport[] {
  const term = normalizeForSearch(filters.query)

  return items.filter(
    (item) =>
      matchesElement(item.element_ids, [], filters.elementId) &&
      matchesQuery([item.id, item.description, item.impact, ...item.rule_ids], term),
  )
}

export interface RiskSeverityOption {
  value: RiskSeverity | typeof ALL_SEVERITIES
  label: string
  count: number
}

const RISK_SEVERITY_ORDER: RiskSeverity[] = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW']

/** Only expose severities and priorities actually present. */
export function riskSeverityOptions(analysis: AiAnalysisReport): RiskSeverityOption[] {
  const counts = new Map<RiskSeverity, number>()
  for (const risk of analysis.risks) {
    counts.set(risk.severity, (counts.get(risk.severity) ?? 0) + 1)
  }
  for (const recommendation of analysis.recommendations) {
    counts.set(recommendation.priority, (counts.get(recommendation.priority) ?? 0) + 1)
  }

  const present = RISK_SEVERITY_ORDER.filter((severity) => (counts.get(severity) ?? 0) > 0)
  if (present.length === 0) {
    return []
  }

  return [
    {
      value: ALL_SEVERITIES,
      label: 'Toutes',
      count: analysis.risks.length + analysis.recommendations.length,
    },
    ...present.map((severity) => ({
      value: severity,
      label: severity,
      count: counts.get(severity) ?? 0,
    })),
  ]
}

export interface ElementFilterOption {
  value: string
  label: string
  count: number
}

function collectReferencedElementIds(analysis: AiAnalysisReport): Map<string, number> {
  const counts = new Map<string, number>()
  const add = (ids: string[]) => {
    for (const id of new Set(ids)) {
      counts.set(id, (counts.get(id) ?? 0) + 1)
    }
  }

  for (const risk of analysis.risks) {
    add([
      ...risk.affected_element_ids,
      ...risk.evidence
        .map((evidence) => evidence.element_id)
        .filter((id): id is string => id !== null),
    ])
  }
  for (const recommendation of analysis.recommendations) {
    add([
      ...recommendation.affected_element_ids,
      ...recommendation.evidence
        .map((evidence) => evidence.element_id)
        .filter((id): id is string => id !== null),
    ])
  }
  for (const observation of analysis.observations) {
    add(observation.element_ids)
  }
  for (const hypothesis of analysis.hypotheses) {
    add(hypothesis.element_ids)
  }
  for (const item of analysis.missing_information) {
    add(item.element_ids)
  }

  return counts
}

/** Only expose elements actually referenced by the analysis. */
export function elementFilterOptions(
  analysis: AiAnalysisReport,
  elementsById: ReadonlyMap<string, ElementReport>,
): ElementFilterOption[] {
  const counts = collectReferencedElementIds(analysis)
  if (counts.size === 0) {
    return []
  }

  const totalItems =
    analysis.risks.length +
    analysis.recommendations.length +
    analysis.observations.length +
    analysis.hypotheses.length +
    analysis.missing_information.length

  return [
    { value: ALL_ELEMENTS, label: 'Tous les éléments', count: totalItems },
    ...[...counts.entries()]
      .map(([id, count]) => ({
        value: id,
        label: elementsById.get(id)?.name ?? `${id} (élément non chargé)`,
        count,
      }))
      .sort((left, right) => left.label.localeCompare(right.label, 'fr')),
  ]
}
