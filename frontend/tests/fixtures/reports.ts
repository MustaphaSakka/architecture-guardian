import type { ReportResponse } from '@/types/api'

/**
 * Minimal but contract-shaped report fixture.
 *
 * It mirrors the REST envelope without inventing business results; each test
 * fills only the sections it needs.
 */
export function makeReport(analysisType: ReportResponse['analysis_type'] = 'load'): ReportResponse {
  return {
    schema_version: '1.0',
    generated_at: '2026-12-03T00:00:00Z',
    application: {
      name: 'architecture-guardian',
      version: '0.1.0',
      environment: 'test',
    },
    analysis_type: analysisType,
    architecture: {
      id: '1',
      name: 'Workspace de test',
      description: 'Fixture de contrat REST',
      source_path: 'workspace.dsl',
      counts: { elements: 1, relationships: 0, views: 0 },
      elements_by_type: { PERSON: 1 },
      views: [],
    },
    structurizr_version: '2026.09.19',
    mapping_diagnostics: [],
    deterministic_validation: null,
    ai_analysis: null,
  }
}
