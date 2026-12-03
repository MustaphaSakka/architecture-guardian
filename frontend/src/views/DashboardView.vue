<script setup lang="ts">
import { computed, onMounted } from 'vue'

import PageHeader from '@/components/common/PageHeader.vue'
import AnalysisSummaryCard from '@/components/dashboard/AnalysisSummaryCard.vue'
import ArchitectureSummaryCard from '@/components/dashboard/ArchitectureSummaryCard.vue'
import BackendStatusCard from '@/components/dashboard/BackendStatusCard.vue'
import DemoQuickStart from '@/components/dashboard/DemoQuickStart.vue'
import EvaluationSummaryCard from '@/components/dashboard/EvaluationSummaryCard.vue'
import JourneySteps from '@/components/dashboard/JourneySteps.vue'
import { useBackendHealth } from '@/composables/useBackendHealth'
import { buildJourney } from '@/features/dashboard/journey'
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()
const { status, health, error, check } = useBackendHealth()

const latestReport = computed(() => session.analysis ?? session.evaluation ?? session.architecture)
const architecture = computed(() => latestReport.value?.architecture ?? null)
const structurizrVersion = computed(() => latestReport.value?.structurizr_version ?? null)
const evaluation = computed(
  () =>
    session.evaluation?.deterministic_validation ??
    session.analysis?.deterministic_validation ??
    null,
)
const analysis = computed(() => session.analysis?.ai_analysis ?? null)

const journey = computed(() =>
  buildJourney({
    hasArchitecture: architecture.value !== null,
    hasEvaluation: evaluation.value !== null,
    analysisStatus: analysis.value?.status ?? null,
  }),
)

function refreshBackend(): void {
  void check()
}

onMounted(() => {
  if (status.value === 'checking') {
    void check()
  }
})
</script>

<template>
  <div class="space-y-6">
    <PageHeader
      title="Tableau de bord"
      description="État de l'application et progression du parcours d'analyse."
    />

    <div class="grid gap-4 lg:grid-cols-3">
      <BackendStatusCard
        :status="status"
        :health="health"
        :error="error"
        @refresh="refreshBackend"
      />
      <JourneySteps class="lg:col-span-2" :steps="journey" />
    </div>

    <DemoQuickStart />

    <ArchitectureSummaryCard
      :architecture="architecture"
      :structurizr-version="structurizrVersion"
    />

    <div class="grid gap-4 xl:grid-cols-2">
      <EvaluationSummaryCard :evaluation="evaluation" />
      <AnalysisSummaryCard :analysis="analysis" />
    </div>
  </div>
</template>
