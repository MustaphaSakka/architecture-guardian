<script setup lang="ts">
import { useId } from 'vue'
import { RouterLink } from 'vue-router'

import MetricCard from '@/components/common/MetricCard.vue'
import StatusBadge from '@/components/common/StatusBadge.vue'
import { assessmentLabel } from '@/features/analysis/presentation'
import type {
  AiAnalysisReport,
  ArchitectureReport,
  DeterministicValidationReport,
} from '@/types/api'

defineProps<{
  architecture: ArchitectureReport
  evaluation: DeterministicValidationReport | null
  analysis: AiAnalysisReport | null
}>()

const headingId = `report-summary-${useId()}`
</script>

<template>
  <section
    class="rounded-md border border-border bg-surface p-4 sm:p-5"
    :aria-labelledby="headingId"
  >
    <div class="flex flex-wrap items-start justify-between gap-2">
      <h2 :id="headingId" class="text-base font-semibold text-ink">Synthèse exécutive</h2>
      <span class="text-xs text-muted">{{ architecture.source_path }}</span>
    </div>

    <p class="mt-2 text-lg font-semibold text-ink">{{ architecture.name }}</p>
    <p v-if="architecture.description" class="mt-1 text-sm text-muted">
      {{ architecture.description }}
    </p>

    <dl class="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-3">
      <MetricCard label="Éléments" :value="architecture.counts.elements" />
      <MetricCard label="Relations" :value="architecture.counts.relationships" />
      <MetricCard label="Vues" :value="architecture.counts.views" />
    </dl>

    <dl class="mt-3 grid gap-2 text-sm sm:grid-cols-2">
      <div class="flex flex-wrap items-center gap-2">
        <dt class="text-muted">Statut global M3</dt>
        <dd>
          <StatusBadge v-if="evaluation" :status="evaluation.global_status" />
          <span v-else class="text-muted">Aucun rapport M3</span>
        </dd>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <dt class="text-muted">Quality Gate M3</dt>
        <dd>
          <StatusBadge v-if="evaluation" :status="evaluation.quality_gate.status" />
          <span v-else class="text-muted">Non disponible</span>
        </dd>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <dt class="text-muted">Analyse M4</dt>
        <dd>
          <template v-if="analysis">
            <StatusBadge :status="analysis.status" />
            <span v-if="analysis.status === 'COMPLETED'" class="ml-2 text-muted">
              {{ assessmentLabel(analysis.overall_assessment) }}
            </span>
          </template>
          <span v-else class="text-muted">Aucun rapport M4</span>
        </dd>
      </div>
    </dl>

    <div class="mt-3 flex flex-wrap gap-3 text-sm">
      <RouterLink to="/architecture" class="font-semibold text-primary hover:underline">
        Voir l'architecture
      </RouterLink>
      <RouterLink to="/evaluation" class="font-semibold text-primary hover:underline">
        Voir l'évaluation M3
      </RouterLink>
      <RouterLink to="/analysis" class="font-semibold text-primary hover:underline">
        Voir l'analyse M4
      </RouterLink>
    </div>
  </section>
</template>
