<script setup lang="ts">
import { CircleCheck, TriangleAlert } from '@lucide/vue'
import { computed, useId } from 'vue'

import StatusBadge from '@/components/common/StatusBadge.vue'
import type { ReportCompleteness } from '@/features/reporting/presentation'
import type { AnalysisStatus } from '@/types/api'

const props = defineProps<{
  completeness: ReportCompleteness
  analysisStatus: AnalysisStatus | null
}>()

const headingId = `report-completeness-${useId()}`

const isComplete = computed(() => props.completeness === 'complete')
const title = computed(() => (isComplete.value ? 'Rapport complet' : 'Rapport partiel'))
const detail = computed(() => {
  if (props.completeness === 'complete') {
    return 'M3 et M4 sont disponibles.'
  }
  if (props.completeness === 'partial-m4') {
    return 'Les résultats M3 sont complets ; l’analyse M4 n’est pas aboutie.'
  }
  if (props.completeness === 'm3-only') {
    return 'Les résultats M3 sont disponibles ; aucun rapport M4.'
  }
  return "L'architecture est chargée ; aucun rapport M3 n'est disponible."
})
</script>

<template>
  <section
    class="rounded-md border p-4 sm:p-5"
    :class="
      isComplete
        ? 'border-success/30 bg-success-surface text-success'
        : 'border-warning/30 bg-warning-surface text-warning'
    "
    :aria-labelledby="headingId"
  >
    <h2 :id="headingId" class="text-base font-semibold text-ink">État du rapport</h2>
    <div class="mt-2 flex items-start gap-2">
      <CircleCheck v-if="isComplete" class="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
      <TriangleAlert v-else class="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
      <div>
        <p role="status" aria-live="polite" class="text-sm font-semibold">
          {{ title }}
        </p>
        <p class="mt-1 text-sm">{{ detail }}</p>
        <p
          v-if="completeness === 'partial-m4'"
          class="mt-1 flex flex-wrap items-center gap-2 text-sm"
        >
          Statut M4 :
          <StatusBadge :status="analysisStatus ?? 'SKIPPED'" />
        </p>
      </div>
    </div>
  </section>
</template>
