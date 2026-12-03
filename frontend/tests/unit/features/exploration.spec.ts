import { describe, expect, it } from 'vitest'

import {
  ALL_ELEMENT_TYPES,
  buildElementHierarchy,
  elementDomId,
  elementTypeOptions,
  filterElements,
  filterRelationships,
  normalizeForSearch,
} from '@/features/architecture/exploration'
import type { ElementReport } from '@/types/api'

import { makeReport } from '../../fixtures/reports'

const REPORT = makeReport('load')
const ELEMENTS = REPORT.architecture.elements
const RELATIONSHIPS = REPORT.architecture.relationships
const ELEMENTS_BY_ID = new Map(ELEMENTS.map((element) => [element.id, element]))

describe('exploration helpers', () => {
  it('normalizes case and accents for search', () => {
    expect(normalizeForSearch('  Système  ')).toBe('systeme')
    expect(filterElements(ELEMENTS, 'systeme', ALL_ELEMENT_TYPES).map((e) => e.id)).toEqual(['2'])
  })

  it('filters by name, identifier and description', () => {
    expect(filterElements(ELEMENTS, 'planif', ALL_ELEMENT_TYPES).map((e) => e.id)).toEqual(['5'])
    expect(filterElements(ELEMENTS, 'container-api', ALL_ELEMENT_TYPES).map((e) => e.id)).toEqual([
      '3',
    ])
    expect(filterElements(ELEMENTS, 'stockage', ALL_ELEMENT_TYPES).map((e) => e.id)).toEqual(['4'])
  })

  it('combines the search with the type filter', () => {
    const result = filterElements(ELEMENTS, 'base', 'CONTAINER')

    expect(result.map((element) => element.id)).toEqual(['4'])
    expect(filterElements(ELEMENTS, 'client', 'CONTAINER')).toEqual([])
  })

  it('exposes only the types present in the model', () => {
    const options = elementTypeOptions(ELEMENTS)

    expect(options.map((option) => option.value)).toEqual([
      'ALL',
      'PERSON',
      'SOFTWARE_SYSTEM',
      'CONTAINER',
      'COMPONENT',
    ])
    expect(options.map((option) => option.count)).toEqual([5, 1, 1, 2, 1])
  })

  it('builds the hierarchy from real parent ids', () => {
    const hierarchy = buildElementHierarchy(ELEMENTS)

    expect(hierarchy.roots.map((element) => element.id)).toEqual(['1', '2'])
    expect(hierarchy.childrenByParent['2']?.map((element) => element.id)).toEqual(['3', '4'])
    expect(hierarchy.childrenByParent['3']?.map((element) => element.id)).toEqual(['5'])
  })

  it('treats an unknown parent as a root without inventing a hierarchy', () => {
    const orphan: ElementReport = {
      ...ELEMENTS[4]!,
      id: 'orphan',
      name: 'Orphelin',
      parent_id: 'missing',
    }

    const hierarchy = buildElementHierarchy([...ELEMENTS, orphan])

    expect(hierarchy.roots.map((element) => element.id)).toContain('orphan')
    expect(hierarchy.childrenByParent['missing']).toBeUndefined()
  })

  it('filters relationships by source, destination and description', () => {
    expect(filterRelationships(RELATIONSHIPS, 'client', ELEMENTS_BY_ID).map((r) => r.id)).toEqual([
      'r1',
    ])
    expect(filterRelationships(RELATIONSHIPS, 'base', ELEMENTS_BY_ID).map((r) => r.id)).toEqual([
      'r2',
    ])
    expect(filterRelationships(RELATIONSHIPS, 'lit', ELEMENTS_BY_ID).map((r) => r.id)).toEqual([
      'r2',
    ])
    expect(filterRelationships(RELATIONSHIPS, 'jdbc', ELEMENTS_BY_ID).map((r) => r.id)).toEqual([
      'r2',
    ])
  })

  it('builds a safe DOM id from an element id', () => {
    expect(elementDomId('api/1')).toBe('element-api-1')
    expect(elementDomId('container-api')).toBe('element-container-api')
  })
})
