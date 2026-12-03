<script setup lang="ts">
import { computed, onBeforeUnmount } from 'vue'
import { RouterLink } from 'vue-router'

import EmptyState from '@/components/common/EmptyState.vue'
import PageHeader from '@/components/common/PageHeader.vue'
import EvaluationLaunchCard from '@/components/evaluation/EvaluationLaunchCard.vue'
import EvaluationResultsSection from '@/components/evaluation/EvaluationResultsSection.vue'
import EvaluationSummary from '@/components/evaluation/EvaluationSummary.vue'
import { useEvaluationRunner } from '@/composables/useEvaluationRunner'
import { useSessionStore } from '@/stores/session'

const session = useSessionStore()
const { loading, problem, run, cancel } = useEvaluationRunner()

onBeforeUnmount(cancel)

const architecture = computed(() => session.architecture?.architecture ?? null)
const evaluation = computed(() => session.evaluation?.deterministic_validation ?? null)
const blockingRuleIds = computed(() => evaluation.value?.quality_gate.blocking_rule_ids ?? [])
const blockingViolationCount = computed(() => {
  if (evaluation.value === null) {
    return 0
  }
  const blocking = new Set(evaluation.value.quality_gate.blocking_rule_ids)
  return evaluation.value.results.filter((result) => blocking.has(result.rule_id)).length
})
const elementsById = computed(
  () => new Map((architecture.value?.elements ?? []).map((element) => [element.id, element])),
)

function evaluate(): void {
  void run()
}
</script>

<template>
  <div class="space-y-6">
    <PageHeader
      title="Évaluation M3"
      description="Règles déterministes et Quality Gate. Aucun appel IA n'est effectué."
    />

    <nav aria-label="Actions de l'évaluation" class="flex flex-wrap gap-2">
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
    </nav>

    <EmptyState
      v-if="architecture === null"
      title="Aucune architecture chargée"
      description="Chargez un workspace Structurizr DSL avant de lancer l'évaluation M3."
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
      <EvaluationLaunchCard
        :workspace-name="architecture.name"
        :workspace-path="architecture.source_path"
        :loading="loading"
        :problem="problem"
        @evaluate="evaluate"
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
        v-else-if="!loading"
        title="Aucune évaluation réalisée"
        description="Utilisez le bouton Lancer l'évaluation M3 pour exécuter les règles déterministes."
      />
    </template>
  </div>
</template>
