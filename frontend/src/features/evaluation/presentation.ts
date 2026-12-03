import type { FindingSubject } from '@/types/api'

const FINDING_SUBJECT_LABELS: Record<FindingSubject, string> = {
  ELEMENT: 'Élément',
  RELATIONSHIP: 'Relation',
  ARCHITECTURE: 'Architecture',
  RULE: 'Règle',
}

export function findingSubjectLabel(subject: FindingSubject): string {
  return FINDING_SUBJECT_LABELS[subject] ?? subject
}
