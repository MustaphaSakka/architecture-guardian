<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import AnalysisResultsSection from '@/components/analysis/AnalysisResultsSection.vue'
import AnalysisStatusNotice from '@/components/analysis/AnalysisStatusNotice.vue'
import AnalysisSummaryCard from '@/components/analysis/AnalysisSummaryCard.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import EvaluationResultsSection from '@/components/evaluation/EvaluationResultsSection.vue'
import EvaluationSummary from '@/components/evaluation/EvaluationSummary.vue'
import ReportCompletenessBanner from '@/components/reporting/ReportCompletenessBanner.vue'
import ReportExecutiveSummary from '@/components/reporting/ReportExecutiveSummary.vue'
import ReportExportCard from '@/components/reporting/ReportExportCard.vue'
import { computeReportCompleteness } from '@/features/reporting/presentation'
import type { ReportKind } from '@/services/reporting/reportExport'
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()

const latestReport = computed(() => session.analysis ?? session.evaluation ?? session.architecture)
const architecture = computed(() => latestReport.value?.architecture ?? null)
const evaluation = computed(
  () =>
    session.evaluation?.deterministic_validation ??
    session.analysis?.deterministic_validation ??
    null,
)
const analysis = computed(() => session.analysis?.ai_analysis ?? null)
const elementsById = computed(
  () => new Map((architecture.value?.elements ?? []).map((element) => [element.id, element])),
)
const reportKind = computed<ReportKind | null>(() => {
  if (session.analysis !== null) {
    return 'analyze'
  }
  if (session.evaluation !== null) {
    return 'evaluate'
  }
  if (session.architecture !== null) {
    return 'load'
  }
  return null
})
const workspacePath = computed(() => session.workspacePath ?? architecture.value?.source_path ?? '')
const blockingRuleIds = computed(() => evaluation.value?.quality_gate.blocking_rule_ids ?? [])
const blockingViolationCount = computed(() => {
  if (evaluation.value === null) {
    return 0
  }
  const blocking = new Set(evaluation.value.quality_gate.blocking_rule_ids)
  return evaluation.value.results.filter((result) => blocking.has(result.rule_id)).length
})
const completeness = computed(() =>
  computeReportCompleteness(architecture.value !== null, evaluation.value, analysis.value),
)
</script>

<template>
  <div class="space-y-6">
    <PageHeader
      title="Rapport"
      description="Restitution consolidée de l'architecture, des contrôles M3 et de l'analyse consultative M4."
    />

    <nav aria-label="Actions du rapport" class="flex flex-wrap gap-2">
      <RouterLink
        to="/"
        class="inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-ink hover:bg-neutral-surface"
      >
        Tableau de bord
      </RouterLink>
      <RouterLink
        to="/architecture"
        class="inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-ink hover:bg-neutral-surface"
      >
        Architecture
      </RouterLink>
      <RouterLink
        to="/evaluation"
        class="inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-ink hover:bg-neutral-surface"
      >
        Évaluation M3
      </RouterLink>
      <RouterLink
        to="/analysis"
        class="inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-ink hover:bg-neutral-surface"
      >
        Analyse M4
      </RouterLink>
    </nav>

    <EmptyState
      v-if="architecture === null"
      title="Aucune architecture chargée"
      description="Chargez un workspace Structurizr DSL pour consulter et exporter un rapport."
    >
      <template #action>
        <RouterLink
          to="/architecture"
          class="inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong"
        >
          Charger une architecture
        </RouterLink>
      </template>
    </EmptyState>

    <template v-else>
      <ReportCompletenessBanner
        v-if="completeness"
        :completeness="completeness"
        :analysis-status="analysis?.status ?? null"
      />

      <ReportExecutiveSummary
        :architecture="architecture"
        :evaluation="evaluation"
        :analysis="analysis"
      />

      <p class="flex gap-2 rounded-md border border-border bg-surface p-3 text-sm text-muted">
        <Info class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        <span>
          M3 est l'autorité de conformité. L'analyse M4 est consultative et ne modifie jamais la
          Quality Gate.
        </span>
      </p>

      <ReportExportCard
        v-if="reportKind !== null && workspacePath !== ''"
        :kind="reportKind"
        :workspace-path="workspacePath"
        :analysis-enable-ai="session.analysisRequestedAi"
        :analysis-mode-known="session.analysisRequestedAi !== null"
      />

      <template v-if="evaluation">
        <EvaluationSummary
          :evaluation="evaluation"
          :blocking-violation-count="blockingViolationCount"
        />
        <EvaluationResultsSection
          :results="evaluation.results"
          :blocking-rule-ids="blockingRuleIds"
          :elements-by-id="elementsById"
        />
      </template>

      <EmptyState
        v-else
        title="Aucun rapport M3 disponible"
        description="L'évaluation déterministe n'a pas encore été exécutée pour cette architecture."
      >
        <template #action>
          <RouterLink
            to="/evaluation"
            class="inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong"
          >
            Aller à l'évaluation M3
          </RouterLink>
        </template>
      </EmptyState>

      <template v-if="analysis">
        <template v-if="analysis.status === 'COMPLETED'">
          <AnalysisSummaryCard :analysis="analysis" />
          <AnalysisResultsSection :analysis="analysis" :elements-by-id="elementsById" />
        </template>
        <AnalysisStatusNotice
          v-else
          :analysis="analysis"
          :requested-ai="session.analysisRequestedAi"
        />
      </template>

      <EmptyState
        v-else
        title="Aucun rapport M4 disponible"
        description="L'analyse qualitative est optionnelle et ne remplace jamais les contrôles M3."
      >
        <template #action>
          <RouterLink
            to="/analysis"
            class="inline-flex rounded-md bg-primary px-4 py-2 text-sm font-semibold text-white hover:bg-primary-strong"
          >
            Aller à l'analyse M4
          </RouterLink>
        </template>
      </EmptyState>
    </template>
  </div>
</template>
