import type { ElementReport, RelationshipReport } from '@/types/api'

import { elementTypeLabel } from './presentation'

export const ALL_ELEMENT_TYPES = 'ALL'

const C4_TYPE_ORDER = [
  'PERSON',
  'SOFTWARE_SYSTEM',
  'CONTAINER',
  'COMPONENT',
  'DEPLOYMENT_NODE',
  'CONTAINER_INSTANCE',
]

function typeRank(type: string): number {
  const index = C4_TYPE_ORDER.indexOf(type)
  return index === -1 ? C4_TYPE_ORDER.length : index
}

/** Case- and accent-insensitive normalization for user searches. */
export function normalizeForSearch(value: string): string {
  return value
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .trim()
}

export interface ElementTypeOption {
  value: string
  label: string
  count: number
}

/** Only expose types actually present in the loaded model. */
export function elementTypeOptions(elements: ElementReport[]): ElementTypeOption[] {
  const counts = new Map<string, number>()
  for (const element of elements) {
    counts.set(element.type, (counts.get(element.type) ?? 0) + 1)
  }

  const present = [...counts.keys()].sort((left, right) => {
    const rankDifference = typeRank(left) - typeRank(right)
    return rankDifference === 0 ? left.localeCompare(right, 'fr') : rankDifference
  })

  return [
    { value: ALL_ELEMENT_TYPES, label: 'Tous', count: elements.length },
    ...present.map((type) => ({
      value: type,
      label: elementTypeLabel(type),
      count: counts.get(type) ?? 0,
    })),
  ]
}

function compareElements(left: ElementReport, right: ElementReport): number {
  const rankDifference = typeRank(left.type) - typeRank(right.type)
  return rankDifference === 0 ? left.name.localeCompare(right.name, 'fr') : rankDifference
}

/** Combine the text search and the C4 type filter. */
export function filterElements(
  elements: ElementReport[],
  query: string,
  type: string,
): ElementReport[] {
  const term = normalizeForSearch(query)

  return elements.filter((element) => {
    if (type !== ALL_ELEMENT_TYPES && element.type !== type) {
      return false
    }
    if (term === '') {
      return true
    }
    const searchable = [
      element.name,
      element.id,
      element.architecture_id ?? '',
      element.description,
    ]
    return searchable.some((value) => normalizeForSearch(value).includes(term))
  })
}

export interface ElementHierarchy {
  roots: ElementReport[]
  childrenByParent: Record<string, ElementReport[]>
}

/**
 * Build the hierarchy from the real parent_id values.
 *
 * Elements without a parent, with an unknown parent or pointing to themselves
 * are treated as roots. No hierarchy is invented.
 */
export function buildElementHierarchy(elements: ElementReport[]): ElementHierarchy {
  const byId = new Map(elements.map((element) => [element.id, element]))
  const childrenByParent: Record<string, ElementReport[]> = {}
  const roots: ElementReport[] = []

  for (const element of elements) {
    const parentId = element.parent_id
    if (parentId !== null && parentId !== element.id && byId.has(parentId)) {
      const children = childrenByParent[parentId] ?? []
      children.push(element)
      childrenByParent[parentId] = children
    } else {
      roots.push(element)
    }
  }

  for (const children of Object.values(childrenByParent)) {
    children.sort(compareElements)
  }

  return {
    roots: [...roots].sort(compareElements),
    childrenByParent,
  }
}

/** Search relationships by source, destination and description. */
export function filterRelationships(
  relationships: RelationshipReport[],
  query: string,
  elementsById: ReadonlyMap<string, ElementReport>,
): RelationshipReport[] {
  const term = normalizeForSearch(query)
  if (term === '') {
    return relationships
  }

  return relationships.filter((relationship) => {
    const sourceName = elementsById.get(relationship.source_id)?.name ?? relationship.source_id
    const destinationName =
      elementsById.get(relationship.destination_id)?.name ?? relationship.destination_id
    const searchable = [
      sourceName,
      relationship.source_id,
      destinationName,
      relationship.destination_id,
      relationship.description,
      relationship.technology,
    ]
    return searchable.some((value) => normalizeForSearch(value).includes(term))
  })
}

/** Build a stable DOM id for an element row without trusting its raw id. */
export function elementDomId(id: string): string {
  return `element-${id.replace(/[^a-zA-Z0-9_-]/g, '-')}`
}
