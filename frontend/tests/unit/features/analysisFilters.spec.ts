import { describe, expect, it } from 'vitest'

import {
  ALL_CATEGORIES,
  ALL_ELEMENTS,
  ALL_SEVERITIES,
  defaultAnalysisFilters,
  elementFilterOptions,
  filterHypotheses,
  filterMissingInformation,
  filterObservations,
  filterRecommendations,
  filterRisks,
  hasActiveAnalysisFilters,
  isCategoryVisible,
  riskSeverityOptions,
} from '@/features/analysis/filters'

import { makeAnalysis, makeReport } from '../../fixtures/reports'

const ANALYSIS = makeAnalysis()
const ELEMENTS_BY_ID = new Map(
  makeReport('load').architecture.elements.map((element) => [element.id, element]),
)
const DEFAULTS = defaultAnalysisFilters()

describe('analysis filters', () => {
  it('returns every risk with default filters', () => {
    expect(filterRisks(ANALYSIS.risks, DEFAULTS)).toHaveLength(4)
  })

  it('searches risk text and is accent-insensitive', () => {
    const results = filterRisks(ANALYSIS.risks, {
      ...DEFAULTS,
      query: 'AUTHENTIFICATION',
    })

    expect(results.map((risk) => risk.id)).toEqual(['RISK-001'])
  })

  it('filters risks by severity and referenced element', () => {
    const high = filterRisks(ANALYSIS.risks, {
      ...DEFAULTS,
      severity: 'HIGH',
    })
    const critical = filterRisks(ANALYSIS.risks, {
      ...DEFAULTS,
      severity: 'CRITICAL',
    })
    const api = filterRisks(ANALYSIS.risks, {
      ...DEFAULTS,
      elementId: '3',
    })

    expect(high.map((risk) => risk.id)).toEqual(['RISK-001', 'RISK-003'])
    expect(critical.map((risk) => risk.id)).toEqual(['RISK-004'])
    expect(api.map((risk) => risk.id)).toEqual(['RISK-001', 'RISK-004'])
  })

  it('filters recommendations by priority and element', () => {
    const high = filterRecommendations(ANALYSIS.recommendations, {
      ...DEFAULTS,
      severity: 'HIGH',
    })
    const database = filterRecommendations(ANALYSIS.recommendations, {
      ...DEFAULTS,
      elementId: '4',
    })

    expect(high.map((item) => item.id)).toEqual(['REC-001'])
    expect(database.map((item) => item.id)).toEqual(['REC-002'])
  })

  it('filters observations, hypotheses and missing information', () => {
    expect(
      filterObservations(ANALYSIS.observations, { ...DEFAULTS, elementId: '4' }).map(
        (item) => item.id,
      ),
    ).toEqual(['OBS-002'])
    expect(
      filterHypotheses(ANALYSIS.hypotheses, { ...DEFAULTS, elementId: '5' }).map((item) => item.id),
    ).toEqual(['HYP-002'])
    expect(
      filterMissingInformation(ANALYSIS.missing_information, {
        ...DEFAULTS,
        query: 'technologie',
      }).map((item) => item.id),
    ).toEqual(['MISS-001'])
  })

  it('detects active filters and category visibility', () => {
    expect(hasActiveAnalysisFilters(DEFAULTS)).toBe(false)
    expect(hasActiveAnalysisFilters({ ...DEFAULTS, query: 'x' })).toBe(true)
    expect(hasActiveAnalysisFilters({ ...DEFAULTS, category: 'risks' })).toBe(true)
    expect(isCategoryVisible(DEFAULTS, 'risks')).toBe(true)
    expect(isCategoryVisible({ ...DEFAULTS, category: 'risks' }, 'risks')).toBe(true)
    expect(isCategoryVisible({ ...DEFAULTS, category: 'risks' }, 'observations')).toBe(false)
    expect(ALL_CATEGORIES).toBe('ALL')
    expect(ALL_ELEMENTS).toBe('ALL')
    expect(ALL_SEVERITIES).toBe('ALL')
  })

  it('only exposes present severities and priorities', () => {
    const options = riskSeverityOptions(ANALYSIS)

    expect(options.map((option) => [option.value, option.count])).toEqual([
      [ALL_SEVERITIES, 7],
      ['CRITICAL', 2],
      ['HIGH', 3],
      ['MEDIUM', 2],
    ])
  })

  it('only exposes referenced elements with resolved labels', () => {
    const options = elementFilterOptions(ANALYSIS, ELEMENTS_BY_ID)
    const labels = options.map((option) => option.label)

    expect(options[0]).toMatchObject({ value: ALL_ELEMENTS, count: 14 })
    expect(labels).toContain('API')
    expect(labels).toContain('Base de données')
    expect(labels).toContain('Planificateur')
    expect(labels).toContain('Système de gestion des interventions')
    expect(labels).not.toContain('Client')
  })

  it('keeps an unknown referenced element with a neutral label', () => {
    const analysis = makeAnalysis({
      risks: [
        {
          ...ANALYSIS.risks[0]!,
          affected_element_ids: ['ghost'],
        },
      ],
    })
    const options = elementFilterOptions(analysis, ELEMENTS_BY_ID)

    expect(options.some((option) => option.label === 'ghost (élément non chargé)')).toBe(true)
  })
})
