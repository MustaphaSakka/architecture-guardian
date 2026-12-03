<script setup lang="ts">
import ReferenceList from '@/components/analysis/ReferenceList.vue'
import type { ElementReport, MissingInformationReport } from '@/types/api'

defineProps<{
  item: MissingInformationReport
  elementsById: Map<string, ElementReport>
}>()
</script>

<template>
  <article class="rounded-md border border-border bg-surface p-3">
    <div class="flex flex-wrap items-center gap-2">
      <span class="font-mono text-xs text-muted">{{ item.id }}</span>
      <h4 class="text-sm font-semibold text-ink">Information manquante</h4>
    </div>

    <dl class="mt-2 grid gap-2 text-sm">
      <div>
        <dt class="text-muted">Description</dt>
        <dd class="text-ink">{{ item.description }}</dd>
      </div>
      <div>
        <dt class="text-muted">Impact de l'absence</dt>
        <dd class="text-ink">{{ item.impact }}</dd>
      </div>
    </dl>

    <div class="mt-2">
      <ReferenceList
        :element-ids="item.element_ids"
        :relationship-ids="item.relationship_ids"
        :rule-ids="item.rule_ids"
        :elements-by-id="elementsById"
      />
    </div>
  </article>
</template>
