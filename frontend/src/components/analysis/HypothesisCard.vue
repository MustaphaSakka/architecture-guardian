<script setup lang="ts">
import GroundedBadge from '@/components/analysis/GroundedBadge.vue'
import ReferenceList from '@/components/analysis/ReferenceList.vue'
import type { ElementReport, HypothesisReport } from '@/types/api'

defineProps<{
  hypothesis: HypothesisReport
  elementsById: Map<string, ElementReport>
}>()
</script>

<template>
  <article class="rounded-md border border-warning/40 bg-warning-surface/40 p-3">
    <div class="flex flex-wrap items-center gap-2">
      <span class="font-mono text-xs text-muted">{{ hypothesis.id }}</span>
      <h4 class="text-sm font-semibold text-ink">Hypothèse</h4>
      <span
        class="inline-flex items-center rounded-full border border-warning/30 bg-warning-surface px-2.5 py-0.5 text-xs font-semibold text-warning"
      >
        Hypothèse IA — non établie
      </span>
      <GroundedBadge :grounded="hypothesis.grounded" />
    </div>

    <p class="mt-2 text-sm text-ink">{{ hypothesis.text }}</p>
    <p class="mt-1 text-sm text-muted">
      <span class="font-semibold">Justification :</span> {{ hypothesis.rationale }}
    </p>

    <div class="mt-2">
      <ReferenceList
        :element-ids="hypothesis.element_ids"
        :relationship-ids="hypothesis.relationship_ids"
        :rule-ids="hypothesis.rule_ids"
        :elements-by-id="elementsById"
      />
    </div>
  </article>
</template>
