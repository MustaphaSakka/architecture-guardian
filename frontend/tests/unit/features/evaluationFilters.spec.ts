import { describe, expect, it } from 'vitest'

import {
  ALL_SEVERITIES,
  ALL_STATUSES,
  defaultRuleFilters,
  filterRuleResults,
  hasActiveRuleFilters,
  severityFilterOptions,
  severityViolationEntries,
  statusFilterOptions,
} from '@/features/evaluation/filters'

import { makeEvaluation } from '../../fixtures/reports'

const EVALUATION = makeEvaluation()
const RESULTS = EVALUATION.results
const BLOCKING_IDS = new Set(EVALUATION.quality_gate.blocking_rule_ids)

describe('evaluation filters', () => {
  it('returns every result with default filters', () => {
    expect(filterRuleResults(RESULTS, defaultRuleFilters(), BLOCKING_IDS)).toHaveLength(7)
  })

  it('searches identifiers, names, descriptions and messages', () => {
    const search = (query: string) =>
      filterRuleResults(RESULTS, { ...defaultRuleFilters(), query }, BLOCKING_IDS).map(
        (result) => result.rule_id,
      )

    expect(search('ARCH-001')).toEqual(['ARCH-001'])
    expect(search('authentification')).toEqual(['SEC-001'])
    expect(search('vue de contexte')).toEqual(['ARCH-001'])
  })

  it('searches case- and accent-insensitively', () => {
    const result = filterRuleResults(
      RESULTS,
      { ...defaultRuleFilters(), query: 'AUTORISEES' },
      BLOCKING_IDS,
    )

    expect(result.map((item) => item.rule_id)).toEqual(['DB-001'])
  })

  it('filters by status', () => {
    const failures = filterRuleResults(
      RESULTS,
      { ...defaultRuleFilters(), status: 'FAIL' },
      BLOCKING_IDS,
    )
    const errors = filterRuleResults(
      RESULTS,
      { ...defaultRuleFilters(), status: 'ERROR' },
      BLOCKING_IDS,
    )

    expect(failures.map((result) => result.rule_id)).toEqual(['SEC-001', 'ARCH-001'])
    expect(errors.map((result) => result.rule_id)).toEqual(['ARCH-002'])
  })

  it('filters by severity', () => {
    const high = filterRuleResults(
      RESULTS,
      { ...defaultRuleFilters(), severity: 'HIGH' },
      BLOCKING_IDS,
    )

    expect(high.map((result) => result.rule_id)).toEqual(['SEC-001', 'DB-001', 'ARCH-002'])
  })

  it('filters blocking results from the explicit gate list', () => {
    const blocking = filterRuleResults(
      RESULTS,
      { ...defaultRuleFilters(), blockingOnly: true },
      BLOCKING_IDS,
    )

    expect(blocking.map((result) => result.rule_id)).toEqual(['SEC-001', 'ARCH-002'])
  })

  it('combines search, status, severity and blocking filters', () => {
    const combined = filterRuleResults(
      RESULTS,
      {
        query: 'authentification',
        status: 'FAIL',
        severity: 'HIGH',
        blockingOnly: true,
      },
      BLOCKING_IDS,
    )

    expect(combined.map((result) => result.rule_id)).toEqual(['SEC-001'])
  })

  it('detects active filters', () => {
    expect(hasActiveRuleFilters(defaultRuleFilters())).toBe(false)
    expect(hasActiveRuleFilters({ ...defaultRuleFilters(), query: 'x' })).toBe(true)
    expect(hasActiveRuleFilters({ ...defaultRuleFilters(), status: 'FAIL' })).toBe(true)
    expect(hasActiveRuleFilters({ ...defaultRuleFilters(), severity: 'HIGH' })).toBe(true)
    expect(hasActiveRuleFilters({ ...defaultRuleFilters(), blockingOnly: true })).toBe(true)
  })

  it('exposes every status with its real count', () => {
    const options = statusFilterOptions(RESULTS)

    expect(options.map((option) => [option.value, option.count])).toEqual([
      [ALL_STATUSES, 7],
      ['PASS', 2],
      ['FAIL', 2],
      ['INCONCLUSIVE', 1],
      ['NOT_APPLICABLE', 1],
      ['ERROR', 1],
    ])
  })

  it('only exposes severities present in the results', () => {
    const options = severityFilterOptions(RESULTS)

    expect(options.map((option) => [option.value, option.count])).toEqual([
      [ALL_SEVERITIES, 7],
      ['HIGH', 3],
      ['MEDIUM', 2],
      ['LOW', 2],
    ])
    expect(options.some((option) => option.value === 'CRITICAL')).toBe(false)
  })

  it('reads violation severities without inventing absent levels', () => {
    const entries = severityViolationEntries({
      HIGH: 2,
      MEDIUM: 1,
      CRITICAL: 0,
    })

    expect(entries).toEqual([
      { severity: 'HIGH', count: 2 },
      { severity: 'MEDIUM', count: 1 },
    ])
  })
})
