import type { EvaluationStatus, RuleResultReport, Severity } from '@/types/api'
import { normalizeForSearch } from '@/utils/text'

export const ALL_STATUSES = 'ALL'
export const ALL_SEVERITIES = 'ALL'

export const STATUS_ORDER: EvaluationStatus[] = [
  'PASS',
  'FAIL',
  'INCONCLUSIVE',
  'NOT_APPLICABLE',
  'ERROR',
]

export const SEVERITY_ORDER: Severity[] = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW', 'INFO']

export interface RuleFilters {
  query: string
  status: EvaluationStatus | typeof ALL_STATUSES
  severity: Severity | typeof ALL_SEVERITIES
  blockingOnly: boolean
}

export function defaultRuleFilters(): RuleFilters {
  return {
    query: '',
    status: ALL_STATUSES,
    severity: ALL_SEVERITIES,
    blockingOnly: false,
  }
}

export function hasActiveRuleFilters(filters: RuleFilters): boolean {
  return (
    filters.query.trim() !== '' ||
    filters.status !== ALL_STATUSES ||
    filters.severity !== ALL_SEVERITIES ||
    filters.blockingOnly
  )
}

/** Combine search, status, severity and blocking filters on the client. */
export function filterRuleResults(
  results: RuleResultReport[],
  filters: RuleFilters,
  blockingRuleIds: ReadonlySet<string>,
): RuleResultReport[] {
  const term = normalizeForSearch(filters.query)

  return results.filter((result) => {
    if (filters.status !== ALL_STATUSES && result.status !== filters.status) {
      return false
    }
    if (filters.severity !== ALL_SEVERITIES && result.severity !== filters.severity) {
      return false
    }
    if (filters.blockingOnly && !blockingRuleIds.has(result.rule_id)) {
      return false
    }
    if (term === '') {
      return true
    }
    const searchable = [result.rule_id, result.rule_name, result.description, result.message]
    return searchable.some((value) => normalizeForSearch(value).includes(term))
  })
}

export interface StatusFilterOption {
  value: EvaluationStatus | typeof ALL_STATUSES
  label: string
  count: number
}

/** Expose every contract status, including those absent from this run. */
export function statusFilterOptions(results: RuleResultReport[]): StatusFilterOption[] {
  const counts = new Map<EvaluationStatus, number>()
  for (const result of results) {
    counts.set(result.status, (counts.get(result.status) ?? 0) + 1)
  }

  return [
    { value: ALL_STATUSES, label: 'Tous', count: results.length },
    ...STATUS_ORDER.map((status) => ({
      value: status,
      label: status,
      count: counts.get(status) ?? 0,
    })),
  ]
}

export interface SeverityFilterOption {
  value: Severity | typeof ALL_SEVERITIES
  label: string
  count: number
}

/** Only expose severities actually present in the returned results. */
export function severityFilterOptions(results: RuleResultReport[]): SeverityFilterOption[] {
  const counts = new Map<Severity, number>()
  for (const result of results) {
    counts.set(result.severity, (counts.get(result.severity) ?? 0) + 1)
  }

  return [
    { value: ALL_SEVERITIES, label: 'Toutes', count: results.length },
    ...SEVERITY_ORDER.filter((severity) => (counts.get(severity) ?? 0) > 0).map((severity) => ({
      value: severity,
      label: severity,
      count: counts.get(severity) ?? 0,
    })),
  ]
}

export interface SeverityViolationEntry {
  severity: Severity
  count: number
}

/** Read violations_by_severity without inventing absent levels. */
export function severityViolationEntries(
  violationsBySeverity: Record<string, number>,
): SeverityViolationEntry[] {
  const known = SEVERITY_ORDER.map((severity) => ({
    severity,
    count: violationsBySeverity[severity] ?? 0,
  })).filter((entry) => entry.count > 0)

  const unknown = Object.keys(violationsBySeverity)
    .filter((severity) => !SEVERITY_ORDER.includes(severity as Severity))
    .sort()
    .map((severity) => ({
      severity: severity as Severity,
      count: violationsBySeverity[severity] ?? 0,
    }))
    .filter((entry) => entry.count > 0)

  return [...known, ...unknown]
}
