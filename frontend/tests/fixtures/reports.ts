import type {
  AiAnalysisReport,
  AnalysisMetadataReport,
  DeterministicValidationReport,
  QualityGateReport,
  ReportResponse,
} from '@/types/api'

/**
 * Contract-shaped fixtures.
 *
 * They mirror the REST envelope and the documented workspace.dsl outcomes. They
 * are used only by tests; the application never displays fixture data.
 */
export function makeReport(analysisType: ReportResponse['analysis_type'] = 'load'): ReportResponse {
  return {
    schema_version: '1.1',
    generated_at: '2026-12-03T00:00:00Z',
    application: {
      name: 'architecture-guardian',
      version: '0.1.0',
      environment: 'test',
    },
    analysis_type: analysisType,
    architecture: {
      id: '0',
      name: 'Gestion des Interventions',
      description: 'Architecture de référence neutre pour Architecture Guardian',
      source_path: 'workspace.dsl',
      counts: { elements: 5, relationships: 2, views: 1 },
      elements_by_type: {
        COMPONENT: 1,
        CONTAINER: 2,
        PERSON: 1,
        SOFTWARE_SYSTEM: 1,
      },
      views: [
        {
          key: 'Containers',
          name: 'Container View: Système de gestion des interventions',
          type: 'CONTAINER',
          environment: null,
        },
      ],
      elements: [
        {
          id: '1',
          architecture_id: 'person-client',
          type: 'PERSON',
          name: 'Client',
          description: 'Client demandant une intervention',
          technology: '',
          parent_id: null,
        },
        {
          id: '2',
          architecture_id: 'system-interventions',
          type: 'SOFTWARE_SYSTEM',
          name: 'Système de gestion des interventions',
          description: 'Système principal',
          technology: '',
          parent_id: null,
        },
        {
          id: '3',
          architecture_id: 'container-api',
          type: 'CONTAINER',
          name: 'API',
          description: 'API REST',
          technology: 'Python',
          parent_id: '2',
        },
        {
          id: '4',
          architecture_id: 'container-database',
          type: 'CONTAINER',
          name: 'Base de données',
          description: 'Stockage des interventions',
          technology: 'PostgreSQL',
          parent_id: '2',
        },
        {
          id: '5',
          architecture_id: 'component-planner',
          type: 'COMPONENT',
          name: 'Planificateur',
          description: 'Planifie les tournées',
          technology: 'Python',
          parent_id: '3',
        },
      ],
      relationships: [
        {
          id: 'r1',
          architecture_id: null,
          source_id: '1',
          destination_id: '2',
          description: 'Utilise',
          technology: 'HTTPS',
        },
        {
          id: 'r2',
          architecture_id: null,
          source_id: '3',
          destination_id: '4',
          description: 'Lit et écrit',
          technology: 'JDBC',
        },
      ],
    },
    structurizr_version: '2026.09.19',
    mapping_diagnostics: [],
    deterministic_validation: null,
    ai_analysis: null,
  }
}

export function makeGate(overrides: Partial<QualityGateReport> = {}): QualityGateReport {
  return {
    status: 'PASS',
    blocking_severities: ['HIGH', 'CRITICAL'],
    blocking_rule_ids: [],
    fail_on_inconclusive: false,
    reason: 'No blocking result.',
    ...overrides,
  }
}

export function makeEvaluation(
  overrides: Partial<DeterministicValidationReport> = {},
): DeterministicValidationReport {
  return {
    global_status: 'FAIL',
    quality_gate: makeGate({
      status: 'FAIL',
      blocking_rule_ids: ['SEC-001', 'DB-001'],
      reason: 'Blocking violations were found.',
    }),
    summary: {
      rules_evaluated: 7,
      passed: 4,
      failed: 2,
      inconclusive: 1,
      not_applicable: 0,
      errors: 0,
      violations_by_severity: { HIGH: 2, MEDIUM: 1 },
    },
    results: [],
    disabled_rule_ids: ['ARCH-003'],
    ...overrides,
  }
}

export function makeMetadata(
  overrides: Partial<AnalysisMetadataReport> = {},
): AnalysisMetadataReport {
  return {
    provider: 'mock',
    model: 'mock',
    prompt_version: 'mock-v1',
    response_format: 'none',
    duration_ms: 12,
    input_tokens: null,
    output_tokens: null,
    total_tokens: null,
    reasoning_tokens: null,
    finish_reason: null,
    content_characters: null,
    reasoning_characters: null,
    max_output_tokens: null,
    context_characters: 120,
    context_truncated: false,
    omitted_elements: 0,
    omitted_relationships: 0,
    omitted_rules: 0,
    ...overrides,
  }
}

export function makeAnalysis(overrides: Partial<AiAnalysisReport> = {}): AiAnalysisReport {
  return {
    status: 'COMPLETED',
    summary: 'Analyse qualitative de test.',
    overall_assessment: 'CONCERNS',
    error_code: null,
    error_message: null,
    metadata: makeMetadata(),
    context_warnings: [],
    grounding_warnings: [],
    risks: [
      {
        id: 'RISK-001',
        title: 'Authentification absente',
        description: 'Une API exposée ne déclare pas de mécanisme accepté.',
        severity: 'HIGH',
        confidence: 0.9,
        recommendation: "Déclarer un mécanisme d'authentification.",
        affected_element_ids: ['api-1'],
        affected_relationship_ids: [],
        related_rule_ids: ['SEC-001'],
        evidence: [
          {
            source: 'M3_RULE_RESULT',
            description: 'Règle SEC-001 évaluée en FAIL.',
            element_id: null,
            relationship_id: null,
            rule_id: 'SEC-001',
          },
        ],
        grounded: true,
      },
    ],
    recommendations: [
      {
        id: 'REC-001',
        title: 'Corriger SEC-001',
        description: "Déclarer un mécanisme d'authentification.",
        priority: 'HIGH',
        related_risk_ids: ['RISK-001'],
        related_rule_ids: ['SEC-001'],
        affected_element_ids: ['api-1'],
        affected_relationship_ids: [],
        evidence: [],
        grounded: true,
      },
    ],
    observations: [
      {
        id: 'OBS-001',
        text: 'Le moteur M3 a évalué 7 règles.',
        source: 'M3_RULE_RESULT',
        element_ids: [],
        relationship_ids: [],
        rule_ids: [],
        grounded: true,
      },
    ],
    hypotheses: [
      {
        id: 'HYP-001',
        text: "L'absence de description pourrait masquer un risque.",
        rationale: 'Le modèle ne fournit pas assez de contexte.',
        element_ids: [],
        relationship_ids: [],
        rule_ids: [],
        grounded: false,
      },
    ],
    missing_information: [
      {
        id: 'MISS-001',
        description: 'Technologie de la base non déclarée.',
        impact: "L'analyse reste partielle sur cette règle.",
        element_ids: [],
        relationship_ids: [],
        rule_ids: ['TECH-001'],
      },
    ],
    ...overrides,
  }
}

export function makeSkippedAnalysis(): AiAnalysisReport {
  return makeAnalysis({
    status: 'SKIPPED',
    summary: "L'analyse IA est desactivee.",
    overall_assessment: null,
    error_code: 'AI_DISABLED',
    error_message: "L'analyse IA est desactivee.",
    metadata: makeMetadata({
      provider: 'disabled',
      model: 'none',
      prompt_version: 'none',
      response_format: 'none',
      context_characters: 0,
    }),
    risks: [],
    recommendations: [],
    observations: [],
    hypotheses: [],
    missing_information: [],
  })
}

export function makeEvaluationReport(): ReportResponse {
  return { ...makeReport('evaluate'), deterministic_validation: makeEvaluation() }
}

export function makeAnalysisReport(analysis: AiAnalysisReport = makeAnalysis()): ReportResponse {
  return {
    ...makeReport('analyze'),
    deterministic_validation: makeEvaluation(),
    ai_analysis: analysis,
  }
}
