import type {
  AiAnalysisReport,
  AnalysisErrorCode,
  AnalysisMetadataReport,
  DeterministicValidationReport,
  QualityGateReport,
  ReportResponse,
  RuleResultReport,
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

export function makeRuleResult(overrides: Partial<RuleResultReport> = {}): RuleResultReport {
  return {
    rule_id: 'SEC-001',
    rule_name: 'Authentification déclarée',
    rule_version: '1.0.0',
    status: 'FAIL',
    severity: 'HIGH',
    message: "L'API expose un endpoint sans authentification déclarée.",
    description: "Toute API exposée doit déclarer un mécanisme d'authentification accepté.",
    recommendation: 'Déclarer un mécanisme OIDC, OAuth2 ou JWT sur chaque API exposée.',
    element_ids: ['3'],
    relationship_ids: [],
    context: {
      api_tags: 'api',
      authentication_property: 'security.authentication',
    },
    findings: [
      {
        subject: 'ELEMENT',
        subject_id: '3',
        message: "L'élément API ne déclare aucune authentification.",
        context: { tag: 'api' },
      },
    ],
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
      blocking_rule_ids: ['SEC-001', 'ARCH-002'],
      reason: 'Blocking violations were found.',
    }),
    summary: {
      rules_evaluated: 7,
      passed: 2,
      failed: 2,
      inconclusive: 1,
      not_applicable: 1,
      errors: 1,
      violations_by_severity: { HIGH: 2, MEDIUM: 1 },
    },
    results: [
      makeRuleResult(),
      makeRuleResult({
        rule_id: 'DB-001',
        rule_name: 'Technologies de base autorisées',
        status: 'PASS',
        severity: 'HIGH',
        message: 'La technologie de base de données est autorisée.',
        description: 'Les bases de données doivent utiliser une technologie autorisée.',
        recommendation: 'Conserver PostgreSQL.',
        element_ids: ['4'],
        context: { database_technology: 'PostgreSQL' },
        findings: [],
      }),
      makeRuleResult({
        rule_id: 'API-001',
        rule_name: 'Protocoles de communication autorisés',
        status: 'INCONCLUSIVE',
        severity: 'MEDIUM',
        message: 'Le protocole de certaines relations ne peut pas être déterminé.',
        description: 'Les relations doivent déclarer un protocole autorisé.',
        recommendation: 'Déclarer le protocole des relations concernées.',
        element_ids: ['3'],
        context: { relationship_scope: 'EXPLICIT' },
        findings: [],
      }),
      makeRuleResult({
        rule_id: 'ARCH-001',
        rule_name: 'Vues C4 obligatoires',
        status: 'FAIL',
        severity: 'MEDIUM',
        message: 'La vue de contexte système est absente.',
        description: 'Les vues systemContext et container doivent être présentes.',
        recommendation: 'Ajouter la vue de contexte système.',
        element_ids: [],
        context: { required_views: 'systemContext,container' },
        findings: [
          {
            subject: 'ARCHITECTURE',
            subject_id: null,
            message: 'La vue systemContext est absente.',
            context: {},
          },
        ],
      }),
      makeRuleResult({
        rule_id: 'TECH-001',
        rule_name: 'Technologie déclarée',
        status: 'NOT_APPLICABLE',
        severity: 'LOW',
        message: 'Aucun container ne requiert de technologie dans ce modèle.',
        description: 'Les containers doivent déclarer une technologie.',
        recommendation: 'Aucune action requise.',
        element_ids: [],
        context: {},
        findings: [],
      }),
      makeRuleResult({
        rule_id: 'DOC-001',
        rule_name: 'Descriptions présentes',
        status: 'PASS',
        severity: 'LOW',
        message: 'Les éléments contrôlés déclarent une description.',
        description: 'Les éléments doivent déclarer une description.',
        recommendation: 'Conserver les descriptions.',
        element_ids: ['2'],
        context: {},
        findings: [
          {
            subject: 'ELEMENT',
            subject_id: '2',
            message: 'Le système déclare une description.',
            context: {},
          },
        ],
      }),
      makeRuleResult({
        rule_id: 'ARCH-002',
        rule_name: 'Dépendances directes interdites',
        status: 'ERROR',
        severity: 'HIGH',
        message: "La règle n'a pas pu être évaluée sur cet élément.",
        description: 'Certaines dépendances directes sont interdites.',
        recommendation: 'Vérifier la configuration de la règle.',
        element_ids: ['4'],
        context: { rule_type: 'forbidden_dependencies' },
        findings: [
          {
            subject: 'ELEMENT',
            subject_id: '4',
            message: "L'évaluation de l'élément a levé une erreur contrôlée.",
            context: {},
          },
        ],
      }),
    ],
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
    metadata: makeMetadata({
      provider: 'mock',
      model: 'mock',
      duration_ms: 42,
      input_tokens: 100,
      output_tokens: 200,
      total_tokens: 300,
      finish_reason: 'stop',
      context_characters: 1_200,
      context_truncated: true,
      omitted_elements: 1,
      omitted_relationships: 2,
      omitted_rules: 0,
    }),
    context_warnings: ['Le contexte a été borné.'],
    grounding_warnings: [
      {
        code: 'UNGROUNDED_REFERENCE',
        message: 'Une référence inconnue a été retirée.',
        reference: 'ghost',
      },
    ],
    risks: [
      {
        id: 'RISK-001',
        title: 'Authentification absente',
        description: 'Une API exposée ne déclare pas de mécanisme accepté.',
        severity: 'HIGH',
        confidence: 0.9,
        recommendation: "Déclarer un mécanisme d'authentification.",
        affected_element_ids: ['3'],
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
      {
        id: 'RISK-002',
        title: 'Base de données non décrite',
        description: 'La base de données ne documente pas son usage.',
        severity: 'MEDIUM',
        confidence: 0.6,
        recommendation: 'Documenter le rôle de la base de données.',
        affected_element_ids: ['4'],
        affected_relationship_ids: [],
        related_rule_ids: ['TECH-001'],
        evidence: [
          {
            source: 'AI_INFERENCE',
            description: 'Déduction à partir du modèle incomplet.',
            element_id: '4',
            relationship_id: null,
            rule_id: null,
          },
        ],
        grounded: false,
      },
      {
        id: 'RISK-003',
        title: 'Planificateur peu documenté',
        description: 'Le composant planificateur manque de contexte.',
        severity: 'HIGH',
        confidence: 0.75,
        recommendation: 'Décrire les responsabilités du planificateur.',
        affected_element_ids: ['5'],
        affected_relationship_ids: [],
        related_rule_ids: ['ARCH-001'],
        evidence: [
          {
            source: 'MODEL_OBSERVATION',
            description: 'Le composant existe dans le modèle.',
            element_id: '5',
            relationship_id: null,
            rule_id: null,
          },
        ],
        grounded: true,
      },
      {
        id: 'RISK-004',
        title: "Point d'entrée public sans contrôle",
        description: 'Un point d’entrée public pourrait exposer le système.',
        severity: 'CRITICAL',
        confidence: 0.8,
        recommendation: 'Mettre en place un contrôle d’accès.',
        affected_element_ids: ['3'],
        affected_relationship_ids: [],
        related_rule_ids: ['SEC-001'],
        evidence: [
          {
            source: 'AI_INFERENCE',
            description: 'Inférence à partir de la règle SEC-001.',
            element_id: '3',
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
        affected_element_ids: ['3'],
        affected_relationship_ids: [],
        evidence: [],
        grounded: true,
      },
      {
        id: 'REC-002',
        title: 'Documenter la base de données',
        description: 'Décrire le rôle et les usages de la base.',
        priority: 'MEDIUM',
        related_risk_ids: ['RISK-002'],
        related_rule_ids: ['TECH-001'],
        affected_element_ids: ['4'],
        affected_relationship_ids: [],
        evidence: [
          {
            source: 'AI_INFERENCE',
            description: 'Recommandation déduite du modèle.',
            element_id: '4',
            relationship_id: null,
            rule_id: null,
          },
        ],
        grounded: false,
      },
      {
        id: 'REC-003',
        title: 'Renforcer le contrôle d’accès',
        description: 'Ajouter un contrôle sur le point d’entrée public.',
        priority: 'CRITICAL',
        related_risk_ids: ['RISK-004'],
        related_rule_ids: ['SEC-001'],
        affected_element_ids: ['3'],
        affected_relationship_ids: [],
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
    observations: [
      {
        id: 'OBS-001',
        text: 'Le moteur M3 a évalué 7 règles.',
        source: 'M3_RULE_RESULT',
        element_ids: [],
        relationship_ids: [],
        rule_ids: ['SEC-001'],
        grounded: true,
      },
      {
        id: 'OBS-002',
        text: 'La base de données pourrait être un point de contention.',
        source: 'AI_INFERENCE',
        element_ids: ['4'],
        relationship_ids: [],
        rule_ids: [],
        grounded: false,
      },
      {
        id: 'OBS-003',
        text: 'Le système déclare une description.',
        source: 'MODEL_OBSERVATION',
        element_ids: ['2'],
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
        element_ids: ['3'],
        relationship_ids: [],
        rule_ids: [],
        grounded: false,
      },
      {
        id: 'HYP-002',
        text: 'Le planificateur pourrait être un point de défaillance.',
        rationale: 'Aucune information de résilience n’est déclarée.',
        element_ids: ['5'],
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
        element_ids: ['4'],
        relationship_ids: [],
        rule_ids: ['TECH-001'],
      },
      {
        id: 'MISS-002',
        description: 'Mécanisme authentification non déclaré.',
        impact: "L'analyse ne peut pas confirmer la protection de l'API.",
        element_ids: ['3'],
        relationship_ids: [],
        rule_ids: ['SEC-001'],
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
    context_warnings: [],
    grounding_warnings: [],
    risks: [],
    recommendations: [],
    observations: [],
    hypotheses: [],
    missing_information: [],
  })
}

export function makeFailedAnalysis(
  errorCode: AnalysisErrorCode = 'AI_PROVIDER_UNAVAILABLE',
): AiAnalysisReport {
  return makeAnalysis({
    status: 'FAILED',
    summary: 'Le provider IA est indisponible.',
    overall_assessment: null,
    error_code: errorCode,
    error_message: 'Le fournisseur IA est injoignable.',
    context_warnings: [],
    grounding_warnings: [],
    risks: [],
    recommendations: [],
    observations: [],
    hypotheses: [],
    missing_information: [],
  })
}

export function makeRefusedAnalysis(): AiAnalysisReport {
  return makeAnalysis({
    status: 'REFUSED',
    summary: 'Le provider a refusé la demande.',
    overall_assessment: null,
    error_code: 'AI_REFUSED',
    error_message: 'Le fournisseur a refusé de produire une analyse.',
    context_warnings: [],
    grounding_warnings: [],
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
