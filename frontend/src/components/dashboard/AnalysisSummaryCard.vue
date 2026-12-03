<script setup lang="ts">
import { Info } from '@lucide/vue'
import { computed, useId } from 'vue'
import { RouterLink } from 'vue-router'

import EmptyState from '@/components/common/EmptyState.vue'
import MetricCard from '@/components/common/MetricCard.vue'
import StatusBadge from '@/components/common/StatusBadge.vue'
import { assessmentLabel } from '@/features/dashboard/labels'
import type { AiAnalysisReport } from '@/types/api'

const props = defineProps<{
  analysis: AiAnalysisReport | null
}>()

const headingId = useId()

const completed = computed(() => props.analysis?.status === 'COMPLETED')
const assessment = computed(() => assessmentLabel(props.analysis?.overall_assessment ?? null))
</script>

<template>
  <div class="space-y-4">
    <EmptyState
      v-if="!analysis"
      title="Aucune analyse M4"
      description="Lancez une analyse qualitative depuis la page Analyse M4."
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

    <section
      v-else
      class="rounded-md border border-border bg-surface p-4 sm:p-5"
      :aria-labelledby="headingId"
    >
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h2 :id="headingId" class="text-base font-semibold text-ink">
          Dernière analyse M4 (consultative)
        </h2>
        <StatusBadge :status="analysis.status" />
      </div>

      <template v-if="completed">
        <p class="mt-3 text-sm text-muted">
          Évaluation globale :
          <span class="font-semibold text-ink">{{ assessment }}</span>
        </p>

        <dl class="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3">
          <MetricCard label="Risques" :value="analysis.risks.length" />
          <MetricCard label="Recommandations" :value="analysis.recommendations.length" />
          <MetricCard label="Observations" :value="analysis.observations.length" />
          <MetricCard label="Hypothèses" :value="analysis.hypotheses.length" />
          <MetricCard
            label="Informations manquantes"
            :value="analysis.missing_information.length"
          />
        </dl>
      </template>

      <div
        v-else
        class="mt-3 rounded-md border border-warning/30 bg-warning-surface p-3 text-warning"
      >
        <h3 class="text-sm font-semibold">Analyse non aboutie</h3>
        <p class="mt-1 text-sm">
          {{ analysis.error_message ?? 'Aucun résultat qualitatif produit.' }}
        </p>
        <p v-if="analysis.error_code" class="mt-2 font-mono text-xs">
          Code : {{ analysis.error_code }}
        </p>
      </div>

      <RouterLink
        to="/analysis"
        class="mt-4 inline-flex text-sm font-semibold text-primary hover:underline"
      >
        Voir le détail de l'analyse M4
      </RouterLink>
    </section>

    <p class="flex gap-2 rounded-md border border-border bg-surface p-3 text-sm text-muted">
      <Info class="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <span>
        M4 est une analyse qualitative consultative. M3 reste l'autorité pour la conformité et la
        Quality Gate.
      </span>
    </p>
  </div>
</template>
