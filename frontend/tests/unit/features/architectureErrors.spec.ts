import { describe, expect, it } from 'vitest'

import { describeLoadError } from '@/features/architecture/errors'
import { ApiError, ApiTimeoutError, NetworkError } from '@/services/api/http'
import type { ProblemDetail } from '@/types/api'

function problem(code: string, detail = 'Backend detail'): ProblemDetail {
  return {
    type: `https://architecture-guardian/errors/${code.toLowerCase()}`,
    title: 'Error',
    status: 422,
    detail,
    instance: '/api/v1/architectures/load',
    code,
    errors: null,
  }
}

describe('describeLoadError', () => {
  it('maps a missing workspace to an actionable message', () => {
    const result = describeLoadError(new ApiError(404, problem('WORKSPACE_NOT_FOUND')))

    expect(result.title).toBe('Workspace introuvable')
    expect(result.detail).toContain('architecture/')
    expect(result.code).toBe('WORKSPACE_NOT_FOUND')
  })

  it('maps an invalid DSL to a validation message', () => {
    const result = describeLoadError(new ApiError(422, problem('DSL_VALIDATION_FAILED')))

    expect(result.title).toBe('DSL invalide')
    expect(result.detail).toContain("n'a pas pu être validé")
  })

  it('maps a forbidden path without exposing backend internals', () => {
    const result = describeLoadError(
      new ApiError(403, problem('WORKSPACE_PATH_NOT_ALLOWED', 'Absolute path rejected.')),
    )

    expect(result.title).toBe('Chemin non autorisé')
    expect(result.detail).toContain('chemin relatif')
    expect(result.detail).not.toContain('Absolute path rejected.')
  })

  it('maps an unavailable Structurizr engine', () => {
    const result = describeLoadError(new ApiError(503, problem('JAVA_NOT_FOUND')))

    expect(result.title).toBe('Moteur Structurizr indisponible')
  })

  it('falls back to the safe backend detail for an unmapped code', () => {
    const result = describeLoadError(
      new ApiError(500, problem('SOMETHING_NEW', 'An internal error occurred.')),
    )

    expect(result.title).toBe('Le chargement a échoué')
    expect(result.detail).toBe('An internal error occurred.')
    expect(result.code).toBe('SOMETHING_NEW')
  })

  it('maps a rule catalog failure for an evaluation', () => {
    const result = describeLoadError(
      new ApiError(500, problem('RULE_CATALOG_INVALID')),
      "L'évaluation a échoué",
    )

    expect(result.title).toBe('Catalogue de règles invalide')
    expect(result.code).toBe('RULE_CATALOG_INVALID')
  })

  it('uses the provided fallback title for an unmapped evaluation code', () => {
    const result = describeLoadError(
      new ApiError(500, problem('SOMETHING_NEW', 'An internal error occurred.')),
      "L'évaluation a échoué",
    )

    expect(result.title).toBe("L'évaluation a échoué")
    expect(result.code).toBe('SOMETHING_NEW')
  })

  it('maps network and timeout failures to backend unavailability', () => {
    expect(describeLoadError(new NetworkError()).title).toBe('Backend indisponible')
    expect(describeLoadError(new ApiTimeoutError()).title).toBe('Backend indisponible')
  })

  it('maps an unexpected error to a generic message', () => {
    const result = describeLoadError(new Error('internal detail'))

    expect(result.title).toBe('Erreur inattendue')
    expect(result.detail).not.toContain('internal detail')
  })
})
