import { createPinia, setActivePinia } from 'pinia'
import { beforeEach, describe, expect, it } from 'vitest'

import { useSessionStore } from '@/stores/session'

import { makeAnalysisReport, makeReport } from '../../fixtures/reports'

beforeEach(() => {
  setActivePinia(createPinia())
})

describe('session store', () => {
  it('stores the loaded architecture', () => {
    const store = useSessionStore()

    store.setArchitecture('workspace.dsl', makeReport('load'))

    expect(store.workspacePath).toBe('workspace.dsl')
    expect(store.architecture?.analysis_type).toBe('load')
    expect(store.hasArchitecture).toBe(true)
  })

  it('clears downstream results when a new architecture is loaded', () => {
    const store = useSessionStore()
    store.setArchitecture('workspace.dsl', makeReport('load'))
    store.setAnalyzedReport(makeAnalysisReport(), true)

    store.setArchitecture('examples/other.dsl', makeReport('load'))

    expect(store.workspacePath).toBe('examples/other.dsl')
    expect(store.evaluation).toBeNull()
    expect(store.analysis).toBeNull()
    expect(store.analysisRequestedAi).toBeNull()
  })

  it('clears the analysis when a new evaluation is stored', () => {
    const store = useSessionStore()
    store.setEvaluation(makeReport('evaluate'))
    store.setAnalysis(makeReport('analyze'))

    store.setEvaluation(makeReport('evaluate'))

    expect(store.evaluation?.analysis_type).toBe('evaluate')
    expect(store.analysis).toBeNull()
  })

  it('stores the M3 and M4 sections from one analyze report', () => {
    const store = useSessionStore()
    const report = makeAnalysisReport()

    store.setAnalyzedReport(report, true)

    expect(store.analysis).toStrictEqual(report)
    expect(store.evaluation).toStrictEqual(report)
    expect(store.analysisRequestedAi).toBe(true)
    expect(store.hasEvaluation).toBe(true)
    expect(store.hasAnalysis).toBe(true)
  })

  it('resets every session value', () => {
    const store = useSessionStore()
    store.setArchitecture('workspace.dsl', makeReport('load'))
    store.setAnalyzedReport(makeAnalysisReport(), false)

    store.reset()

    expect(store.workspacePath).toBeNull()
    expect(store.architecture).toBeNull()
    expect(store.evaluation).toBeNull()
    expect(store.analysis).toBeNull()
    expect(store.analysisRequestedAi).toBeNull()
  })
})
