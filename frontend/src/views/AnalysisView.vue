<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed, onBeforeUnmount, ref } from 'vue'
import { RouterLink } from 'vue-router'

import AnalysisLaunchCard from '@/components/analysis/AnalysisLaunchCard.vue'
import AnalysisResultsSection from '@/components/analysis/AnalysisResultsSection.vue'
import AnalysisStatusNotice from '@/components/analysis/AnalysisStatusNotice.vue'
import AnalysisSummaryCard from '@/components/analysis/AnalysisSummaryCard.vue'
import M3ReminderCard from '@/components/analysis/M3ReminderCard.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import { useAnalysisRunner } from '@/composables/useAnalysisRunner'
import { analysisStatusAnnouncement } from '@/features/analysis/presentation'
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()
const { loading, problem, run, cancel } = useAnalysisRunner()
const lastRequestedAi = ref<boolean | null>(null)

onBeforeUnmount(cancel)

const architecture = computed(() => session.architecture?.architecture ?? null)
const evaluation = computed(() => session.evaluation?.deterministic_validation ?? null)
const analysisReport = computed(() => session.analysis?.ai_analysis ?? null)
const elementsById = computed(
  () => new Map((architecture.value?.elements ?? []).map((element) => [element.id, element])),
)
const announcement = computed(() =>
  analysisStatusAnnouncement(analysisReport.value?.status ?? null),
)

async function analyze(enableAi: boolean): Promise<void> {
  const succeeded = await run(enableAi)
  if (succeeded) {
    lastRequestedAi.value = enableAi
  }
}
</script>

<template>
  <div class="space-y-6">
    <PageHeader
      title="Analyse M4"
      description="Analyse qualitative consultative. M3 reste l'autorité de conformité."
    />

    <nav aria-label="Actions de l'analyse" class="flex flex-wrap gap-2">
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
        Explorer l'architecture
      </RouterLink>
      <RouterLink
        to="/evaluation"
        class="inline-flex items-center rounded-md border border-border px-3 py-1.5 text-sm font-semibold text-ink hover:bg-neutral-surface"
      >
        Évaluation M3
      </RouterLink>
    </nav>

    <p class="flex gap-2 rounded-md border border-border bg-surface p-3 text-sm text-muted">
      <Info class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <span>
        L'analyse IA fournit des recommandations consultatives. Elle ne remplace pas les contrôles
        déterministes M3 et ne modifie pas leur résultat.
      </span>
    </p>

    <p class="sr-only" role="status" aria-live="polite">{{ announcement }}</p>

    <EmptyState
      v-if="architecture === null"
      title="Aucune architecture chargée"
      description="Chargez un workspace Structurizr DSL avant de lancer une analyse M4."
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
      <AnalysisLaunchCard
        :workspace-name="architecture.name"
        :workspace-path="architecture.source_path"
        :loading="loading"
        :problem="problem"
        @analyze="analyze"
      />

      <M3ReminderCard :evaluation="evaluation" />

      <template v-if="analysisReport">
        <AnalysisStatusNotice
          v-if="analysisReport.status !== 'COMPLETED'"
          :analysis="analysisReport"
          :requested-ai="lastRequestedAi"
        />

        <template v-else>
          <AnalysisSummaryCard :analysis="analysisReport" />
          <AnalysisResultsSection :analysis="analysisReport" :elements-by-id="elementsById" />
        </template>
      </template>

      <EmptyState
        v-else-if="!loading"
        title="Aucune analyse M4 réalisée"
        description="Utilisez le bouton Lancer l'analyse IA pour lancer une analyse qualitative."
      />
    </template>
  </div>
</template>
