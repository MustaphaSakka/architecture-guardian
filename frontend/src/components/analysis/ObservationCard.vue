<script setup lang="ts">
import AnalysisSourceBadge from '@/components/analysis/AnalysisSourceBadge.vue'
import GroundedBadge from '@/components/analysis/GroundedBadge.vue'
import ReferenceList from '@/components/analysis/ReferenceList.vue'
import type { ElementReport, ObservationReport } from '@/types/api'

defineProps<{
  observation: ObservationReport
  elementsById: Map<string, ElementReport>
}>()
</script>

<template>
  <article class="rounded-md border border-border bg-surface p-3">
    <div class="flex flex-wrap items-center gap-2">
      <span class="font-mono text-xs text-muted">{{ observation.id }}</span>
      <h4 class="text-sm font-semibold text-ink">Observation</h4>
      <AnalysisSourceBadge :source="observation.source" />
      <GroundedBadge :grounded="observation.grounded" />
    </div>

    <p class="mt-2 text-sm text-ink">{{ observation.text }}</p>

    <div class="mt-2">
      <ReferenceList
        :element-ids="observation.element_ids"
        :relationship-ids="observation.relationship_ids"
        :rule-ids="observation.rule_ids"
        :elements-by-id="elementsById"
      />
    </div>
  </article>
</template>
