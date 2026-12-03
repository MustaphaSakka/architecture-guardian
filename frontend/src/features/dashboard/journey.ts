import type { AnalysisStatus } from '@/types/api'

export type JourneyStepKey = 'architecture' | 'evaluation' | 'analysis' | 'reports'

export type JourneyStatus = 'not-started' | 'completed' | 'attention'

export interface JourneyStep {
  key: JourneyStepKey
  title: string
  description: string
  status: JourneyStatus
  to: string
  actionLabel: string
}

export interface JourneyInput {
  hasArchitecture: boolean
  hasEvaluation: boolean
  analysisStatus: AnalysisStatus | null
}

/**
 * Derive the demonstration journey from the session reports only.
 * No progress is persisted or inferred from a backend history.
 */
export function buildJourney(input: JourneyInput): JourneyStep[] {
  const analysisStatus: JourneyStatus =
    input.analysisStatus === null
      ? 'not-started'
      : input.analysisStatus === 'COMPLETED'
        ? 'completed'
        : 'attention'

  return [
    {
      key: 'architecture',
      title: 'Architecture',
      description: 'Charger un workspace Structurizr DSL.',
      status: input.hasArchitecture ? 'completed' : 'not-started',
      to: '/architecture',
      actionLabel: input.hasArchitecture ? 'Ouvrir' : 'Charger',
    },
    {
      key: 'evaluation',
      title: 'Évaluation M3',
      description: 'Vérifier les règles déterministes et le Quality Gate.',
      status: input.hasEvaluation ? 'completed' : 'not-started',
      to: '/evaluation',
      actionLabel: input.hasEvaluation ? 'Consulter' : 'Évaluer',
    },
    {
      key: 'analysis',
      title: 'Analyse M4',
      description: 'Identifier les risques et recommandations consultatifs.',
      status: analysisStatus,
      to: '/analysis',
      actionLabel: input.analysisStatus === null ? 'Analyser' : 'Consulter',
    },
    {
      key: 'reports',
      title: 'Rapports',
      description: 'Consulter ou télécharger le rapport JSON ou Markdown.',
      status: input.hasEvaluation ? 'completed' : 'not-started',
      to: input.hasEvaluation ? '/evaluation' : '/architecture',
      actionLabel: input.hasEvaluation ? 'Voir le rapport' : "Charger d'abord",
    },
  ]
}
