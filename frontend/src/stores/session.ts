import { computed, ref } from 'vue'

import { defineStore } from 'pinia'

import type { ReportResponse } from '@/types/api'

/**
 * Session-only workflow state.
 *
 * There is intentionally no persistence: the M6 backend does not store reports
 * or analysis history, and the dashboard must not simulate one.
 */
export const useSessionStore = defineStore('session', () => {
  const workspacePath = ref<string | null>(null)
  const architecture = ref<ReportResponse | null>(null)
  const evaluation = ref<ReportResponse | null>(null)
  const analysis = ref<ReportResponse | null>(null)

  const hasArchitecture = computed(() => architecture.value !== null)
  const hasEvaluation = computed(() => evaluation.value !== null)
  const hasAnalysis = computed(() => analysis.value !== null)

  function reset(): void {
    workspacePath.value = null
    architecture.value = null
    evaluation.value = null
    analysis.value = null
  }

  function setArchitecture(path: string, report: ReportResponse): void {
    workspacePath.value = path
    architecture.value = report
    evaluation.value = null
    analysis.value = null
  }

  function setEvaluation(report: ReportResponse): void {
    evaluation.value = report
    analysis.value = null
  }

  function setAnalysis(report: ReportResponse): void {
    analysis.value = report
  }

  /**
   * Store one /analyze response.
   *
   * The response contains the authoritative M3 evaluation produced by the same
   * call and the separate M4 analysis. Both are kept, so an M4 change never
   * removes the latest M3 result.
   */
  function setAnalyzedReport(report: ReportResponse): void {
    evaluation.value = report
    analysis.value = report
  }

  return {
    workspacePath,
    architecture,
    evaluation,
    analysis,
    hasArchitecture,
    hasEvaluation,
    hasAnalysis,
    reset,
    setArchitecture,
    setEvaluation,
    setAnalysis,
    setAnalyzedReport,
  }
})
